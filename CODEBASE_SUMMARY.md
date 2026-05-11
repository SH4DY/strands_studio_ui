# Strands Visual Agent Flow Builder - Codebase Summary

## Project Overview
This project is a comprehensive **visual agent flow builder** that enables users to design, configure, and execute AI agent workflows through a drag-and-drop interface. It bridges the gap between visual design and production-ready Python code using the **Strands Agent SDK**.

## Architectural Architecture

### Frontend (React 19 + Vite)
- **Visual Canvas**: Powered by `XYFlow/React` for node-based workflow editing.
- **State Management**: React-centric state with deep integration into XYFlow hooks.
- **UI Components**: Built with `Tailwind CSS v4` and `shadcn/ui`, providing a modern and responsive "New York" style interface.
- **Code Generation**: 
  - `src/lib/code-generator.ts`: Main engine for converting visual flows into executable Python code.
  - `src/lib/graph-code-generator.ts`: Specialized generator for DAG-based multi-agent orchestration.
- **Validation**: `src/lib/connection-validator.ts` and `src/lib/graph-validator.ts` ensure flow integrity and prevent cycles.

### Backend (FastAPI)
- **API Engine**: `backend/main.py` provides REST and WebSocket endpoints for execution, storage, and project management.
- **Streaming**: Real-time feedback via Server-Sent Events (SSE) and WebSockets.
- **Storage System**: File-based artifact storage system that tracks every execution, including generated code, results, and flow configurations.
- **Conversation Service**: Manages stateful multi-turn interactions with agents.

### Deployment & Cloud Integration
- **AWS Integration**: Support for deploying agents to multiple AWS services:
  - **AWS Bedrock AgentCore**: Managed serverless execution.
  - **AWS Lambda**: Event-driven agent functions.
  - **AWS ECS Fargate**: Containerized scalable agent services.
- **Infrastructure as Code**: Uses CloudFormation templates for ECS and Lambda provisioning.

## Key Technical Features

### Multi-Agent Orchestration
The system supports three primary agent architectures:
1. **Standard Agents**: Simple task-oriented units.
2. **Orchestrator Agents**: Higher-level agents that manage sub-tasks and sub-agents.
3. **Swarm**: Decentralized agent networks for complex, emergent behaviors.

### Graph Mode
A specialized execution mode that enables true DAG orchestration using the `GraphBuilder` pattern. It automatically determines execution order based on dependencies, allowing for parallelization and complex data flows.

### Tooling & Extensibility
- **Built-in Tools**: Calculator, shell execution, file reading, etc.
- **Custom Tools**: Users can define their own Python functions using a `@tool` decorator.
- **MCP (Model Context Protocol)**: First-class support for MCP servers, allowing agents to use standardized external tools and contexts.

## Directory Structure Highlights
- `/src/components/nodes/`: Implementation of various node types (Agent, Tool, Input, Output, etc.).
- `/src/lib/`: Core logic for code generation, validation, and API communication.
- `/backend/app/`: Pydantic models, FastAPI routers, and business logic services.
- `/backend/deployment/`: Templates and services for AWS deployment (AgentCore, ECS, Lambda).
- `/assets/`: Architectural diagrams and UI screenshots.

## Development Workflows
- **Build**: `npm run build`
- **Dev**: `npm run dev:full` (Concurrent frontend and backend)
- **Deployment Scripts**: `./start_all.sh` and `./stop_all.sh` for production-like local management.
