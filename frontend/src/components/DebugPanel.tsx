import React from 'react';
import { X, Clock, CheckCircle, XCircle, Activity, Code2 } from 'lucide-react';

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

interface DebugPanelProps {
  isOpen: boolean;
  debugInfo: NodeDebugInfo | null;
  onClose: () => void;
}

const formatJSON = (obj: any) => {
  return JSON.stringify(obj, null, 2);
};

const formatDuration = (ms: number) => {
  if (ms < 1) return `${ms.toFixed(2)}ms`;
  if (ms < 1000) return `${ms.toFixed(0)}ms`;
  return `${(ms / 1000).toFixed(2)}s`;
};

export function DebugPanel({ isOpen, debugInfo, onClose }: DebugPanelProps) {
  if (!isOpen || !debugInfo) return null;

  const isSuccess = debugInfo.execution_status === 'success';
  const isError = debugInfo.execution_status === 'error';

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-black/50 backdrop-blur-sm">
      <div className="absolute right-0 top-0 h-full w-2/3 max-w-4xl bg-background shadow-2xl">
        <div className="flex h-full flex-col">
          {/* Header */}
          <div className="border-b border-border bg-background-elevated px-6 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${
                  isSuccess ? 'bg-success-100 dark:bg-success-900/30' :
                  isError ? 'bg-error-100 dark:bg-error-900/30' :
                  'bg-gray-100 dark:bg-gray-800'
                }`}>
                  {isSuccess ? (
                    <CheckCircle className="h-5 w-5 text-success-600 dark:text-success-400" />
                  ) : isError ? (
                    <XCircle className="h-5 w-5 text-error-600 dark:text-error-400" />
                  ) : (
                    <Activity className="h-5 w-5 text-gray-600 dark:text-gray-400" />
                  )}
                </div>
                <div>
                  <h2 className="text-xl font-semibold text-foreground">
                    {debugInfo.node_name}
                  </h2>
                  <p className="text-sm text-foreground-secondary">
                    {debugInfo.node_type} • {debugInfo.node_id}
                  </p>
                </div>
              </div>
              <button
                onClick={onClose}
                className="rounded-lg p-2 text-gray-400 hover:bg-gray-100 hover:text-gray-600 dark:hover:bg-gray-800 dark:hover:text-gray-300"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="flex-1 overflow-y-auto p-6">
            <div className="space-y-6">
              {/* Execution Summary */}
              <div className="rounded-lg border border-border bg-background-secondary p-4">
                <h3 className="mb-3 flex items-center space-x-2 text-lg font-medium text-foreground">
                  <Clock className="h-4 w-4" />
                  <span>Execution Summary</span>
                </h3>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-foreground-secondary">Status:</span>
                    <span className={`ml-2 inline-flex items-center space-x-1 rounded-full px-2 py-1 text-xs font-medium ${
                      isSuccess ? 'bg-success-100 text-success-700 dark:bg-success-900/30 dark:text-success-400' :
                      isError ? 'bg-error-100 text-error-700 dark:bg-error-900/30 dark:text-error-400' :
                      'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400'
                    }`}>
                      {debugInfo.execution_status}
                    </span>
                  </div>
                  <div>
                    <span className="text-foreground-secondary">Duration:</span>
                    <span className="ml-2 font-mono text-foreground">
                      {formatDuration(debugInfo.duration_ms)}
                    </span>
                  </div>
                  <div>
                    <span className="text-foreground-secondary">Start Time:</span>
                    <span className="ml-2 font-mono text-foreground">
                      {debugInfo.start_time ? new Date(debugInfo.start_time).toLocaleTimeString() : 'N/A'}
                    </span>
                  </div>
                  <div>
                    <span className="text-foreground-secondary">End Time:</span>
                    <span className="ml-2 font-mono text-foreground">
                      {debugInfo.end_time ? new Date(debugInfo.end_time).toLocaleTimeString() : 'N/A'}
                    </span>
                  </div>
                </div>
                {debugInfo.error && (
                  <div className="mt-4">
                    <span className="text-foreground-secondary">Error:</span>
                    <div className="mt-2 rounded-md bg-error-50 p-3 dark:bg-error-900/20">
                      <code className="text-sm text-error-700 dark:text-error-300">
                        {debugInfo.error}
                      </code>
                    </div>
                  </div>
                )}
              </div>

              {/* Inputs */}
              <div className="rounded-lg border border-border bg-background-secondary p-4">
                <h3 className="mb-3 flex items-center space-x-2 text-lg font-medium text-foreground">
                  <span>📥</span>
                  <span>Node Inputs</span>
                </h3>
                {Object.keys(debugInfo.inputs).length > 0 ? (
                  <div className="space-y-3">
                    {Object.entries(debugInfo.inputs).map(([key, value]) => (
                      <div key={key} className="border-l-4 border-l-blue-500 pl-4">
                        <div className="mb-1 text-sm font-medium text-foreground">
                          {key}
                        </div>
                        <div className="rounded-md bg-background p-3">
                          <pre className="text-xs text-foreground-secondary overflow-x-auto">
                            {formatJSON(value)}
                          </pre>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-foreground-secondary italic">
                    No inputs received by this node
                  </p>
                )}
              </div>

              {/* Outputs */}
              <div className="rounded-lg border border-border bg-background-secondary p-4">
                <h3 className="mb-3 flex items-center space-x-2 text-lg font-medium text-foreground">
                  <span>📤</span>
                  <span>Node Outputs</span>
                </h3>
                {Object.keys(debugInfo.outputs).length > 0 ? (
                  <div className="space-y-3">
                    {Object.entries(debugInfo.outputs).map(([key, value]) => (
                      <div key={key} className="border-l-4 border-l-green-500 pl-4">
                        <div className="mb-1 text-sm font-medium text-foreground">
                          {key}
                        </div>
                        <div className="rounded-md bg-background p-3">
                          <pre className="text-xs text-foreground-secondary overflow-x-auto">
                            {formatJSON(value)}
                          </pre>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-foreground-secondary italic">
                    No outputs produced by this node
                  </p>
                )}
              </div>

              {/* Raw Output */}
              {debugInfo.raw_output && (
                <div className="rounded-lg border border-border bg-background-secondary p-4">
                  <h3 className="mb-3 flex items-center space-x-2 text-lg font-medium text-foreground">
                    <Code2 className="h-4 w-4" />
                    <span>Raw Output</span>
                  </h3>
                  <div className="rounded-md bg-background p-3">
                    <pre className="text-xs text-foreground-secondary overflow-x-auto">
                      {formatJSON(debugInfo.raw_output)}
                    </pre>
                  </div>
                </div>
              )}

              {/* Metadata */}
              {Object.keys(debugInfo.metadata).length > 0 && (
                <div className="rounded-lg border border-border bg-background-secondary p-4">
                  <h3 className="mb-3 text-lg font-medium text-foreground">
                    Metadata
                  </h3>
                  <div className="rounded-md bg-background p-3">
                    <pre className="text-xs text-foreground-secondary overflow-x-auto">
                      {formatJSON(debugInfo.metadata)}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}