import React, { useState, useEffect } from 'react';
import { ReactFlowProvider } from 'reactflow';
import { X, Bug } from 'lucide-react';
import { DebugPanel } from './DebugPanel';
import { WorkflowCanvasInner } from './WorkflowCanvasInner';
import toast from 'react-hot-toast';

interface ExecutionTrace {
  node_id: string;
  node_type: string;
  node_name: string;
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  duration_ms: number;
  timestamp: string;
  error: string | null;
  metadata: Record<string, any>;
}

interface ExecutionSummary {
  workflow_id: string;
  execution_id: string;
  status: string;
  duration_seconds: number;
  node_count: number;
  successful_nodes: number;
  failed_nodes: number;
  debug_traces: ExecutionTrace[];
}

interface NodeDebugInfo {
  node_id: string;
  node_type: string;
  node_name: string;
  execution_status: string;
  start_time: string | null;
  end_time: string | null;
  duration_ms: number;
  execution_count: number;
  error: string | null;
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  metadata: Record<string, any>;
  raw_output?: any;
}

interface DebugWorkflowCanvasProps {
  executionId?: string;
  isDebugMode?: boolean;
  onNodeClick?: (nodeId: string) => void;
  onClose?: () => void;
}

export function DebugWorkflowCanvas({ 
  executionId, 
  isDebugMode = false,
  onNodeClick,
  onClose
}: DebugWorkflowCanvasProps) {
  const [debugExecution, setDebugExecution] = useState<ExecutionSummary | null>(null);
  const [selectedNodeDebug, setSelectedNodeDebug] = useState<NodeDebugInfo | null>(null);
  const [showDebugPanel, setShowDebugPanel] = useState(false);
  const [nodeStatuses, setNodeStatuses] = useState<Record<string, 'success' | 'error' | 'pending'>>({});

  // Load debug execution data
  useEffect(() => {
    if (executionId && isDebugMode) {
      loadExecutionDebugInfo();
    }
  }, [executionId, isDebugMode]);

  const loadExecutionDebugInfo = async () => {
    if (!executionId) return;

    try {
      const response = await fetch(`http://localhost:8000/debug/execution/${executionId}`);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data: ExecutionSummary = await response.json();
      setDebugExecution(data);

      // Build node status map
      const statuses: Record<string, 'success' | 'error' | 'pending'> = {};
      data.debug_traces.forEach(trace => {
        statuses[trace.node_id] = trace.error ? 'error' : 'success';
      });
      setNodeStatuses(statuses);

    } catch (error) {
      console.error('Failed to load debug execution:', error);
      toast.error('Failed to load debug information');
    }
  };

  const handleNodeClick = async (nodeId: string) => {
    if (onNodeClick) {
      onNodeClick(nodeId);
    }

    if (!isDebugMode || !executionId) return;

    try {
      const response = await fetch(`http://localhost:8000/debug/execution/${executionId}/node/${nodeId}`);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const debugInfo: NodeDebugInfo = await response.json();
      setSelectedNodeDebug(debugInfo);
      setShowDebugPanel(true);

    } catch (error) {
      console.error('Failed to load node debug info:', error);
      toast.error('Failed to load node debug information');
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm">
      <div className="h-full flex flex-col bg-background-elevated">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-border bg-background-secondary">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-purple-600 flex items-center justify-center">
              <Bug size={16} className="text-white" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-foreground">Debug Workflow Canvas</h2>
              <p className="text-sm text-foreground-secondary">
                {debugExecution ? `Execution ${debugExecution.execution_id.slice(0, 8)}...` : 'Loading...'}
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            {/* Debug Stats */}
            {debugExecution && (
              <div className="flex items-center space-x-4 text-sm mr-4">
                <div className="flex items-center space-x-1">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>{debugExecution.successful_nodes} success</span>
                </div>
                <div className="flex items-center space-x-1">
                  <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                  <span>{debugExecution.failed_nodes} failed</span>
                </div>
                <div className="flex items-center space-x-1">
                  <span>{debugExecution.duration_seconds.toFixed(2)}s</span>
                </div>
              </div>
            )}
            {onClose && (
              <button
                onClick={onClose}
                className="p-2 hover:bg-background-tertiary rounded-lg transition-colors"
              >
                <X size={20} />
              </button>
            )}
          </div>
        </div>

        {/* Canvas Area */}
        <div className="flex-1 relative">
          <ReactFlowProvider>
            {/* Help Text Overlay */}
            <div className="absolute top-4 left-4 z-10 rounded-lg bg-background-elevated border border-border p-3 shadow-lg">
              <div className="text-sm font-medium text-foreground mb-1">
                🔍 Debug Mode Active
              </div>
              <div className="text-xs text-foreground-secondary">
                Click on nodes to see detailed execution data
              </div>
            </div>

            {/* Enhanced Canvas */}
            <WorkflowCanvasInner
              isDebugMode={isDebugMode}
              nodeStatuses={nodeStatuses}
              onNodeClick={handleNodeClick}
            />

            {/* Debug Panel */}
            <DebugPanel
              isOpen={showDebugPanel}
              debugInfo={selectedNodeDebug}
              onClose={() => setShowDebugPanel(false)}
            />
          </ReactFlowProvider>
        </div>
      </div>
    </div>
  );
}