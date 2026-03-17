import React, { memo } from 'react';
import { Handle, Position, NodeProps } from 'reactflow';
import { CheckCircle, XCircle, Clock, Activity } from 'lucide-react';
import clsx from 'clsx';

interface DebugNodeData {
  type: string;
  config: Record<string, any>;
  label: string;
  isDebugMode?: boolean;
  debugStatus?: 'success' | 'error' | 'pending';
  onDebugClick?: () => void;
}

export const DebugCustomNode = memo(({ id, data, selected }: NodeProps<DebugNodeData>) => {
  const {
    label,
    type,
    isDebugMode = false,
    debugStatus = 'pending',
    onDebugClick
  } = data;

  const getStatusIcon = () => {
    switch (debugStatus) {
      case 'success':
        return <CheckCircle className="h-4 w-4 text-success-600" />;
      case 'error':
        return <XCircle className="h-4 w-4 text-error-600" />;
      case 'pending':
        return <Clock className="h-4 w-4 text-gray-400" />;
      default:
        return <Activity className="h-4 w-4 text-gray-400" />;
    }
  };

  const getStatusColor = () => {
    if (!isDebugMode) return 'border-border';
    
    switch (debugStatus) {
      case 'success':
        return 'border-success-300 shadow-success-200/50';
      case 'error':
        return 'border-error-300 shadow-error-200/50';
      case 'pending':
        return 'border-gray-300 shadow-gray-200/50';
      default:
        return 'border-border';
    }
  };

  const getBackgroundColor = () => {
    if (!isDebugMode) return 'bg-background';
    
    switch (debugStatus) {
      case 'success':
        return 'bg-success-50 dark:bg-success-900/10';
      case 'error':
        return 'bg-error-50 dark:bg-error-900/10';
      case 'pending':
        return 'bg-gray-50 dark:bg-gray-900/10';
      default:
        return 'bg-background';
    }
  };

  const handleClick = (e: React.MouseEvent) => {
    if (isDebugMode && onDebugClick) {
      e.preventDefault();
      onDebugClick();
    }
  };

  return (
    <div
      className={clsx(
        'group relative min-w-[200px] rounded-lg border-2 p-4 shadow-sm transition-all duration-200',
        getBackgroundColor(),
        getStatusColor(),
        selected && 'ring-2 ring-brand-500/50',
        isDebugMode && 'cursor-pointer hover:shadow-md',
        !isDebugMode && 'cursor-default'
      )}
      onClick={handleClick}
    >
      {/* Debug Status Indicator */}
      {isDebugMode && (
        <div className="absolute -top-2 -right-2 flex h-6 w-6 items-center justify-center rounded-full bg-background border border-border shadow-sm">
          {getStatusIcon()}
        </div>
      )}

      {/* Debug Mode Click Hint */}
      {isDebugMode && (
        <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity bg-black/10 rounded-lg backdrop-blur-[1px]">
          <div className="bg-background/90 text-foreground text-xs px-2 py-1 rounded border shadow-sm">
            Click for debug info
          </div>
        </div>
      )}

      {/* Node Content */}
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <div className="font-medium text-foreground text-sm leading-tight">
            {label || (type ? type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()) : 'Unknown Node')}
          </div>
          <div className="mt-1 text-xs text-foreground-secondary">
            {type || 'unknown'}
          </div>
        </div>
        
        {/* Node Type Icon */}
        <div className="ml-3 flex h-8 w-8 items-center justify-center rounded bg-brand-100 dark:bg-brand-900/20">
          <span className="text-xs font-medium text-brand-700 dark:text-brand-300">
            {type ? type.charAt(0).toUpperCase() : 'N'}
          </span>
        </div>
      </div>

      {/* Debug Status Bar */}
      {isDebugMode && (
        <div className="mt-3 flex items-center justify-between border-t border-border/50 pt-2">
          <div className="flex items-center space-x-2 text-xs">
            {getStatusIcon()}
            <span className={clsx(
              'font-medium',
              debugStatus === 'success' && 'text-success-700 dark:text-success-400',
              debugStatus === 'error' && 'text-error-700 dark:text-error-400',
              debugStatus === 'pending' && 'text-gray-600 dark:text-gray-400'
            )}>
              {debugStatus.charAt(0).toUpperCase() + debugStatus.slice(1)}
            </span>
          </div>
          <div className="text-xs text-foreground-secondary">
            ID: {id.slice(0, 8)}...
          </div>
        </div>
      )}

      {/* Connection Handles */}
      <Handle
        type="target"
        position={Position.Left}
        className={clsx(
          'h-3 w-3 border-2 border-white bg-brand-500',
          !isDebugMode && 'hover:bg-brand-600'
        )}
        isConnectable={!isDebugMode}
      />
      <Handle
        type="source"
        position={Position.Right}
        className={clsx(
          'h-3 w-3 border-2 border-white bg-brand-500',
          !isDebugMode && 'hover:bg-brand-600'
        )}
        isConnectable={!isDebugMode}
      />
    </div>
  );
});