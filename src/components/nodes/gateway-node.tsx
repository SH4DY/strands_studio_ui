import { Handle, Position, type NodeProps, useReactFlow } from '@xyflow/react';
import { Shield, Settings, X } from 'lucide-react';

interface GatewayNodeData {
  label?: string;
  gatewayArn?: string;
  allowedTools?: string[];
  description?: string;
}

export function GatewayNode({ data, selected, id }: NodeProps) {
  const { deleteElements } = useReactFlow();
  const nodeData = data as GatewayNodeData || {};
  const {
    label = 'Gateway',
    allowedTools = [],
    description = 'AgentCore Gateway for tool access control',
  } = nodeData;

  const handleDelete = (event: React.MouseEvent) => {
    event.stopPropagation();
    deleteElements({ nodes: [{ id }] });
  };

  return (
    <div className={`
      bg-white rounded-lg border-2 shadow-sm min-w-[200px]
      ${selected ? 'border-teal-500 shadow-lg' : 'border-gray-200 hover:border-teal-300'}
    `}>
      {/* Node Header */}
      <div className="bg-gradient-to-r from-teal-50 to-cyan-50 px-4 py-2 border-b border-teal-200 rounded-t-lg flex items-center">
        <Shield className="w-4 h-4 text-teal-600 mr-2" />
        <span className="text-sm font-semibold text-teal-800">{label}</span>
        <div className="ml-auto flex items-center space-x-1">
          <Settings className="w-3 h-3 text-gray-400" />
          {selected && (
            <button
              onClick={handleDelete}
              className="w-4 h-4 flex items-center justify-center text-gray-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
              title="Delete node"
            >
              <X className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>

      {/* Node Content */}
      <div className="p-4">
        <div className="space-y-2 text-xs text-gray-600">
          <div>
            <span className="font-medium">Tools:</span> {allowedTools.length > 0 ? `${allowedTools.length} selected` : 'None'}
          </div>
          {description && (
            <div className="text-xs text-gray-500 mt-2 line-clamp-2">
              {description}
            </div>
          )}
        </div>
      </div>

      {/* Output Handle (right side) - Gateway provides tools to agents */}
      <div className="absolute right-0 top-1/2 translate-x-full -translate-y-1/2 flex items-center">
        <Handle
          type="source"
          position={Position.Right}
          id="gateway-output"
          className="!bg-teal-500 !w-3 !h-3 !relative !transform-none"
          style={{ position: 'relative', right: 0, top: 0 }}
        />
        <span className="text-[10px] font-medium text-teal-600 bg-white px-1 rounded ml-0.5">Gateway</span>
      </div>
    </div>
  );
}
