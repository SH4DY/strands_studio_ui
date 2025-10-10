"""
CloudWatch Logs service for fetching AgentCore runtime logs
"""
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class CloudWatchLogsService:
    """Service for fetching CloudWatch logs from AgentCore runtime"""
    
    def __init__(self):
        """Initialize the CloudWatch logs service"""
        self.clients = {}  # Cache for boto3 clients by region
        
    def _get_client(self, region: str):
        """Get or create a boto3 CloudWatch logs client for the specified region"""
        if region not in self.clients:
            try:
                self.clients[region] = boto3.client('logs', region_name=region)
                logger.info(f"Created CloudWatch logs client for region: {region}")
            except Exception as e:
                logger.error(f"Failed to create CloudWatch logs client for region {region}: {e}")
                raise
        return self.clients[region]


    def _get_agentcore_log_group_name(self, agent_runtime_arn: str) -> str:
        """
        Get the CloudWatch log group name for an AgentCore runtime
        
        Args:
            agent_runtime_arn: The AgentCore runtime ARN
            
        Returns:
            The CloudWatch log group name
        """
        # Extract agent name from ARN
        # ARN format: arn:aws:bedrock-agentcore:region:account:runtime/agent-name
        agent_name = agent_runtime_arn.split('/')[-1]
        
        # AgentCore log group naming pattern
        return f"/aws/bedrock-agentcore/runtimes/{agent_name}-DEFAULT"
    
    async def get_recent_logs(
        self, 
        agent_runtime_arn: str, 
        region: str,
        session_id: Optional[str] = None,
        minutes_back: int = 5,
        max_events: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get recent logs from AgentCore runtime
        
        Args:
            agent_runtime_arn: The AgentCore runtime ARN
            region: AWS region
            session_id: Optional session ID to filter logs
            minutes_back: How many minutes back to search for logs
            max_events: Maximum number of log events to return
            
        Returns:
            List of log events with parsed debug information
        """
        try:
            client = self._get_client(region)
            log_group_name = self._get_agentcore_log_group_name(agent_runtime_arn)
            
            logger.info(f"Fetching logs from log group: {log_group_name}")
            
            # Calculate time range using timezone-aware datetime
            end_time = datetime.now(datetime.UTC if hasattr(datetime, 'UTC') else timezone.utc)
            start_time = end_time - timedelta(minutes=minutes_back)
            
            # Convert to milliseconds since epoch (CloudWatch expects milliseconds)
            start_time_ms = int(start_time.timestamp() * 1000)
            end_time_ms = int(end_time.timestamp() * 1000)
            
            logger.debug(f"Time range: {start_time.isoformat()} to {end_time.isoformat()}")
            logger.debug(f"Timestamp range (ms): {start_time_ms} to {end_time_ms}")
            
            # Build filter pattern for session ID if provided
            filter_pattern = ""
            if session_id:
                filter_pattern = f'"{session_id}"'
            
            # Get log events
            response = client.filter_log_events(
                logGroupName=log_group_name,
                startTime=start_time_ms,
                endTime=end_time_ms,
                filterPattern=filter_pattern,
                limit=max_events
            )
            
            # Parse log events and extract attributes
            parsed_events = []
            for event in response.get('events', []):
                parsed_event = self._parse_log_event(event)
                if parsed_event:
                    parsed_events.append(parsed_event)
            
            logger.info(f"Retrieved {len(parsed_events)} structured log events from AgentCore")
            return parsed_events
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', str(e))
            
            if error_code == 'ResourceNotFoundException':
                logger.warning(f"Log group not found: {log_group_name}")
                return []
            else:
                logger.error(f"AWS ClientError fetching logs: {error_code} - {error_message}")
                raise
                
        except Exception as e:
            logger.error(f"Error fetching CloudWatch logs: {e}", exc_info=True)
            raise
    
    def _parse_log_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse a CloudWatch log event and extract specific attributes
        
        Args:
            event: Raw CloudWatch log event
            
        Returns:
            Dictionary with extracted attributes or None if parsing fails
        """
        try:
            message = event.get('message', '')
            timestamp = event.get('timestamp', 0)
            
            # Try to parse JSON log messages
            log_data = None
            try:
                if message.strip().startswith('{'):
                    log_data = json.loads(message)
            except json.JSONDecodeError:
                logger.debug(f"Failed to parse JSON from message: {message[:100]}...")
                return None
            
            if not log_data:
                return None
            
            # Extract the required attributes
            extracted_attrs = self._extract_log_attributes(log_data)
            
            if extracted_attrs:
                return extracted_attrs
            
            return None
            
        except Exception as e:
            logger.debug(f"Error parsing log event: {e}")
            return None
    
    def _extract_log_attributes(self, log_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract specific attributes from AgentCore log data
        
        Args:
            log_data: Parsed JSON log data
            
        Returns:
            Dictionary with extracted attributes or None if required fields missing
        """
        try:
            extracted = {}
            
            # Extract cloud.resource_id
            resource_attrs = log_data.get('resource', {}).get('attributes', {})
            if 'cloud.resource_id' in resource_attrs:
                extracted['cloud.resource_id'] = resource_attrs['cloud.resource_id']
            
            # Extract aws.log.group.names
            if 'aws.log.group.names' in resource_attrs:
                extracted['aws.log.group.names'] = resource_attrs['aws.log.group.names']
            
            # Extract cloud.platform
            if 'cloud.platform' in resource_attrs:
                extracted['cloud.platform'] = resource_attrs['cloud.platform']
            
            # Extract timeUnixNano
            if 'timeUnixNano' in log_data:
                extracted['timeUnixNano'] = log_data['timeUnixNano']
            
            # Extract body and specific nested attributes
            if 'body' in log_data:
                body = log_data['body']
                extracted['body'] = body
                
                # Extract specific nested attributes from body
                self._extract_nested_body_attributes(body, extracted)
            
            # Also extract session.id if available in attributes
            log_attrs = log_data.get('attributes', {})
            if 'session.id' in log_attrs:
                extracted['session.id'] = log_attrs['session.id']
            
            # Return extracted attributes if we have at least some key fields
            if extracted:
                return extracted
            
            return None
            
        except Exception as e:
            logger.debug(f"Error extracting log attributes: {e}")
            return None

    def _extract_nested_body_attributes(self, body: Any, extracted: Dict[str, Any]) -> None:
        """
        Extract specific nested attributes from the body using known patterns
        
        Args:
            body: The body content (can be dict, list, or any type)
            extracted: Dictionary to add extracted attributes to
        """
        if not isinstance(body, dict):
            return
            
        try:
            # Pattern 1: body -> output -> messages -> content -> message (tool calls in JSON string)
            if 'output' in body and isinstance(body['output'], dict):
                output = body['output']
                if 'messages' in output and isinstance(output['messages'], list):
                    for message in output['messages']:
                        if isinstance(message, dict) and 'content' in message:
                            content = message['content']
                            if isinstance(content, dict) and 'message' in content:
                                # Try to parse the message as JSON to extract tool calls
                                try:
                                    import json
                                    message_str = content['message']
                                    if isinstance(message_str, str):
                                        parsed_message = json.loads(message_str)
                                        if isinstance(parsed_message, list):
                                            # Look for toolUse objects in the parsed message
                                            tool_calls = []
                                            for item in parsed_message:
                                                if isinstance(item, dict) and 'toolUse' in item:
                                                    tool_calls.append(item['toolUse'])
                                            if tool_calls:
                                                extracted['tool_calls'] = tool_calls
                                except (json.JSONDecodeError, TypeError):
                                    # If parsing fails, store the raw message
                                    if 'toolUse' in content['message']:
                                        extracted['tool_calls'] = content['message']
            
            # Pattern 2: body -> output
            if 'output' in body:
                extracted['output'] = body['output']
            
            # Pattern 3: body -> input
            if 'input' in body:
                extracted['input'] = body['input']
            
            # Pattern 4: body -> output -> messages -> content -> tool.result or content (tool results in JSON string)
            if 'output' in body and isinstance(body['output'], dict):
                output = body['output']
                if 'messages' in output and isinstance(output['messages'], list):
                    for message in output['messages']:
                        if isinstance(message, dict) and 'content' in message:
                            content = message['content']
                            
                            # Check for tool.result field in content
                            if isinstance(content, dict) and 'tool.result' in content:
                                try:
                                    import json
                                    result_str = content['tool.result']
                                    if isinstance(result_str, str):
                                        parsed_result = json.loads(result_str)
                                        if isinstance(parsed_result, list):
                                            # Look for toolResult objects in the parsed result
                                            tool_results = []
                                            for item in parsed_result:
                                                if isinstance(item, dict) and 'toolResult' in item:
                                                    tool_results.append(item['toolResult'])
                                            if tool_results:
                                                extracted['tool.result'] = tool_results
                                except (json.JSONDecodeError, TypeError):
                                    # If parsing fails, store the raw result
                                    if 'toolResult' in content['tool.result']:
                                        extracted['tool.result'] = content['tool.result']
                            
                            # Check for direct content as tool result JSON string
                            elif isinstance(content, str) and 'toolResult' in content:
                                try:
                                    import json
                                    parsed_content = json.loads(content)
                                    if isinstance(parsed_content, list):
                                        # Look for toolResult objects in the parsed content
                                        tool_results = []
                                        for item in parsed_content:
                                            if isinstance(item, dict) and 'toolResult' in item:
                                                tool_results.append(item['toolResult'])
                                        if tool_results:
                                            extracted['tool.result'] = tool_results
                                except (json.JSONDecodeError, TypeError):
                                    # If parsing fails, store the raw content
                                    extracted['tool.result'] = content
                    
        except Exception as e:
            logger.debug(f"Error extracting nested body attributes: {e}")

    def get_log_summary(self, parsed_event: Dict[str, Any]) -> str:
        """
        Generate a human-readable summary of a parsed log event
        
        Args:
            parsed_event: Parsed log event with extracted attributes
            
        Returns:
            Human-readable summary string
        """
        attrs = parsed_event.get('attributes', {})
        
        summary_parts = []
        
        # Add session info if available
        if 'session.id' in attrs:
            summary_parts.append(f"Session: {attrs['session.id'][:8]}...")
        
        # Add platform info
        if 'cloud.platform' in attrs:
            summary_parts.append(f"Platform: {attrs['cloud.platform']}")
        
        # Add body content summary if available
        body = attrs.get('body', {})
        if isinstance(body, dict):
            if 'output' in body:
                summary_parts.append("Agent Output")
            elif 'input' in body:
                summary_parts.append("Agent Input")
            else:
                summary_parts.append("Agent Event")
        
        return " | ".join(summary_parts) if summary_parts else "AgentCore Log"

    async def get_logs_for_session(
        self,
        agent_runtime_arn: str,
        region: str,
        session_id: str,
        minutes_back: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get logs specifically for a session ID
        
        Args:
            agent_runtime_arn: The AgentCore runtime ARN
            region: AWS region
            session_id: Session ID to filter logs
            minutes_back: How many minutes back to search
            
        Returns:
            List of log events for the session
        """
        return await self.get_recent_logs(
            agent_runtime_arn=agent_runtime_arn,
            region=region,
            session_id=session_id,
            minutes_back=minutes_back,
            max_events=200  # More events for session-specific logs
        )