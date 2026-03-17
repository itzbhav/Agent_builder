import React, { memo, useState } from 'react';
import { createPortal } from 'react-dom';
import { Handle, Position, NodeProps } from 'reactflow';
import { AlertCircle, AlertTriangle } from 'lucide-react';
import { NodeDefinition } from '../../types';
import { useWorkflowStore } from '../../store/workflowStore';
// Removed ValidationUXManager - now using unified backend validation
import { useTheme } from '../../contexts/ThemeContext';
import { RichTooltip } from '../Tooltip';
import clsx from 'clsx';

interface CustomNodeData {
  label: string;
  config: Record<string, any>;
  // Additional properties for debug/extended functionality
  type?: string;
  isDebugMode?: boolean;
  debugStatus?: 'success' | 'error' | 'pending';
  onDebugClick?: () => void;
}

const CustomNode: React.FC<NodeProps<CustomNodeData>> = memo(({ id, data, selected }) => {
  const { nodeDefinitions, nodeErrors } = useWorkflowStore();
  const { isDark } = useTheme();
  const [hoveredPort, setHoveredPort] = useState<string | null>(null);
  const [showErrorPopup, setShowErrorPopup] = useState(false);
  const [popupPosition, setPopupPosition] = useState({ x: 0, y: 0 });
  const [popupSize, setPopupSize] = useState({ width: 320, height: 180 });
  const node = useWorkflowStore((state) => 
    state.nodes.find(n => n.id === id)
  );
  
  if (!node) return null;
  
  const definition = nodeDefinitions[node.type];
  if (!definition) return null;

  // Get validation errors for this node from unified backend validation
  const errors = nodeErrors[id] || [];
  const hasErrors = errors.filter(e => e.severity === 'error').length > 0;
  const hasWarnings = errors.filter(e => e.severity === 'warning').length > 0;
  
  // Debug logging for nodes that should have errors
  if (id === 'update_content_handler' || id.includes('content_handler')) {
    console.log(`🔍 CustomNode ${id}:`, {
      errorsFromStore: errors.length,
      hasErrors,
      hasWarnings,
      nodeErrorsKeys: Object.keys(nodeErrors),
      errors: errors.map(e => ({ severity: e.severity, message: e.message }))
    });
  }
  
  // Simplified validation display - errors come from unified backend system
  
  const getCategoryColors = (category: string) => {
    const colors: Record<string, { bg: string, border: string, text: string }> = {
      trigger: {
        bg: isDark ? 'bg-green-900/20' : 'bg-green-50',
        border: isDark ? 'border-green-500/50' : 'border-green-200',
        text: isDark ? 'text-green-400' : 'text-green-700'
      },
      action: {
        bg: isDark ? 'bg-blue-900/20' : 'bg-blue-50',
        border: isDark ? 'border-blue-500/50' : 'border-blue-200',
        text: isDark ? 'text-blue-400' : 'text-blue-700'
      },
      logic: {
        bg: isDark ? 'bg-purple-900/20' : 'bg-purple-50',
        border: isDark ? 'border-purple-500/50' : 'border-purple-200',
        text: isDark ? 'text-purple-400' : 'text-purple-700'
      },
      transform: {
        bg: isDark ? 'bg-amber-900/20' : 'bg-amber-50',
        border: isDark ? 'border-amber-500/50' : 'border-amber-200',
        text: isDark ? 'text-amber-400' : 'text-amber-700'
      },
      integration: {
        bg: isDark ? 'bg-red-900/20' : 'bg-red-50',
        border: isDark ? 'border-red-500/50' : 'border-red-200',
        text: isDark ? 'text-red-400' : 'text-red-700'
      },
      output: {
        bg: isDark ? 'bg-gray-800/50' : 'bg-gray-50',
        border: isDark ? 'border-gray-600' : 'border-gray-200',
        text: isDark ? 'text-gray-400' : 'text-gray-700'
      },
      agent_core: {
        bg: isDark ? 'bg-violet-900/20' : 'bg-violet-50',
        border: isDark ? 'border-violet-500/50' : 'border-violet-200',
        text: isDark ? 'text-violet-400' : 'text-violet-700'
      },
    };
    return colors[category] || {
      bg: isDark ? 'bg-gray-800' : 'bg-gray-100',
      border: isDark ? 'border-gray-600' : 'border-gray-300',
      text: isDark ? 'text-gray-400' : 'text-gray-600'
    };
  };
  
  const categoryColors = getCategoryColors(definition.category);
  
  return (
    <div
      className={clsx(
        'relative group px-4 py-3 rounded-lg border-2 min-w-[200px] transition-all duration-200',
        'shadow-sm hover:shadow-lg transform hover:-translate-y-0.5',
        // Simplified validation styling from unified backend
        hasErrors ? [
          `border-error-500 ${isDark ? 'bg-error-900/20' : 'bg-error-50'}`,
        ] : hasWarnings ? [
          `border-warning-500 ${isDark ? 'bg-warning-900/20' : 'bg-warning-50'}`,
        ] : [
          // Default styling
          categoryColors.bg,
          categoryColors.border
        ],
        selected && [
          'ring-2',
          hasErrors ? (isDark ? 'ring-error-400/50' : 'ring-error-500') :
          hasWarnings ? (isDark ? 'ring-warning-400/50' : 'ring-warning-500') :
          (isDark ? 'ring-brand-400/50' : 'ring-brand-500'),
          hasErrors ? 'border-error-500' :
          hasWarnings ? 'border-warning-500' :
          'border-brand-500'
        ]
      )}
    >
      {/* Connection point indicators */}
      <div className="absolute left-1 top-0 bottom-0 flex flex-col justify-center space-y-2 opacity-0 group-hover:opacity-100 transition-opacity">
        {definition.inputs.map((input) => (
          <div
            key={`input-indicator-${input.id}`}
            className={clsx(
              'w-1.5 h-1.5 rounded-full',
              isDark ? 'bg-gray-400' : 'bg-gray-500'
            )}
          />
        ))}
      </div>
      
      <div className="absolute right-1 top-0 bottom-0 flex flex-col justify-center space-y-2 opacity-0 group-hover:opacity-100 transition-opacity">
        {definition.outputs.map((output) => (
          <div
            key={`output-indicator-${output.id}`}
            className={clsx(
              'w-1.5 h-1.5 rounded-full',
              isDark ? 'bg-gray-400' : 'bg-gray-500'
            )}
          />
        ))}
      </div>
      
      {/* Inputs */}
      {definition.inputs.map((input, index) => (
        <div key={input.id}>
          <RichTooltip
            title={input.name}
            description={input.description || `${input.type} input`}
            details={[
              { label: 'Type', value: input.type },
              { label: 'Required', value: input.required ? 'Yes' : 'No' },
              { label: 'Multiple', value: input.multiple ? 'Yes' : 'No' }
            ]}
            delay={300}
            position="left"
          >
            <Handle
              type="target"
              position={Position.Left}
              id={input.id}
              style={{ 
                top: `${50 + (index * 24)}%`,
                transform: 'translateY(-50%)',
                left: '-2px'
              }}
              className={clsx(
                'w-4 h-4 rounded-full border-2 transition-all duration-200',
                'hover:scale-125',
                isDark 
                  ? 'bg-gray-700 border-gray-500 hover:bg-brand-600 hover:border-brand-400' 
                  : 'bg-white border-gray-300 hover:bg-brand-100 hover:border-brand-500',
                input.required && 'ring-2 ring-amber-500/30'
              )}
              onMouseEnter={() => setHoveredPort(input.id)}
              onMouseLeave={() => setHoveredPort(null)}
            />
          </RichTooltip>
          
          {/* Port label */}
          {hoveredPort === input.id && (
            <div
              className={clsx(
                'absolute -left-2 text-xs font-medium pointer-events-none z-10',
                'bg-background-elevated border border-border rounded px-2 py-1 shadow-lg',
                'animate-fade-in transform -translate-x-full',
                isDark ? 'text-gray-300' : 'text-gray-700'
              )}
              style={{
                top: `${50 + (index * 24)}%`,
                transform: 'translateY(-50%) translateX(-100%)',
              }}
            >
              {input.name}
            </div>
          )}
        </div>
      ))}
      
      {/* Node content */}
      <div className="flex items-center space-x-3">
        <span className="text-2xl flex-shrink-0">{definition.icon}</span>
        <div className="flex-1 min-w-0">
          <div className={clsx(
            'text-sm font-semibold truncate',
            isDark ? 'text-gray-100' : 'text-gray-900'
          )}>
            {data.label || definition.name}
          </div>
          <div className={clsx(
            'text-xs font-medium mt-0.5',
            categoryColors.text
          )}>
            {definition.category.replace('_', ' ')}
          </div>
        </div>
      </div>
      
      {/* Enhanced clickable error indicator */}
      {(hasErrors || hasWarnings) && (
        <button
          onClick={(e) => {
            e.stopPropagation();
            // Calculate position for portal rendering
            const rect = e.currentTarget.getBoundingClientRect();
            setPopupPosition({ x: rect.right + 10, y: rect.top });
            setShowErrorPopup(true);
          }}
          className={clsx(
            "absolute flex items-center justify-center transition-all hover:scale-110",
            "rounded-full border-2 border-white shadow-lg cursor-pointer",
            'top-2 right-2 w-6 h-6',
            hasErrors ? 'bg-error-500 hover:bg-error-600' : 'bg-warning-500 hover:bg-warning-600'
          )}
          title={`Click to see ${errors.length} issue${errors.length > 1 ? 's' : ''}`}
        >
          {hasErrors ? (
            <AlertCircle className="text-white w-4 h-4" />
          ) : (
            <AlertTriangle className="text-white w-4 h-4" />
          )}
          
          {/* Error count badge for multiple errors */}
          {errors.length > 1 && (
            <div className="absolute -top-1 -right-1 w-4 h-4 bg-gray-800 text-white rounded-full flex items-center justify-center">
              <span className="text-xs font-bold">{errors.length}</span>
            </div>
          )}
        </button>
      )}
      
      {/* Portal-rendered popup to appear above all nodes */}
      {showErrorPopup && errors.length > 0 && createPortal(
        <div
          style={{
            position: 'fixed',
            left: popupPosition.x,
            top: popupPosition.y,
            zIndex: 10000,
            width: `${popupSize.width}px`,
            height: `${popupSize.height}px`,
            minWidth: '280px',
            maxWidth: '500px',
            minHeight: '150px',
            maxHeight: '400px'
          }}
          className={clsx(
            "bg-background-elevated border-2 rounded-xl shadow-xl animate-scale-in flex flex-col",
            hasErrors 
              ? 'border-error-500 dark:border-error-400' 
              : 'border-warning-500 dark:border-warning-400'
          )}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Fixed Header */}
          <div className="flex items-center justify-between p-4 border-b border-border flex-shrink-0">
            <h3 className={clsx(
              "font-semibold text-base leading-tight",
              hasErrors
                ? 'text-error-700 dark:text-error-400'
                : 'text-warning-700 dark:text-warning-400'
            )}>
              {errors[0].title || errors[0].message}
            </h3>
            <button
              onClick={(e) => {
                e.stopPropagation();
                console.log('🐛 Close button clicked');
                setShowErrorPopup(false);
              }}
              className="ml-2 text-foreground-secondary hover:text-foreground transition-colors hover:bg-background-secondary rounded p-1 cursor-pointer"
              type="button"
            >
              ×
            </button>
          </div>
          
          {/* Scrollable Content */}
          <div className="flex-1 overflow-y-auto p-4">
            <p className="text-sm mb-3 text-foreground-secondary leading-relaxed">
              {errors[0].explanation || errors[0].details || 'Click for more details'}
            </p>
            {errors[0].suggestions && errors[0].suggestions.length > 0 && (
              <div className="text-sm text-foreground-muted">
                💡 {errors[0].suggestions[0]}
              </div>
            )}
          </div>
          
          {/* Custom resize handle */}
          <div 
            className="absolute bottom-0 right-0 w-4 h-4 cursor-nw-resize opacity-50 hover:opacity-100 transition-opacity"
            title="Drag to resize"
            onMouseDown={(e) => {
              e.preventDefault();
              let isResizing = true;
              const startX = e.clientX;
              const startY = e.clientY;
              const startWidth = popupSize.width;
              const startHeight = popupSize.height;
              
              const handleMouseMove = (moveEvent: MouseEvent) => {
                const newWidth = Math.min(Math.max(startWidth + (moveEvent.clientX - startX), 280), 500);
                const newHeight = Math.min(Math.max(startHeight + (moveEvent.clientY - startY), 150), 400);
                setPopupSize({ width: newWidth, height: newHeight });
              };
              
              const handleMouseUp = () => {
                isResizing = false;
                document.removeEventListener('mousemove', handleMouseMove);
                document.removeEventListener('mouseup', handleMouseUp);
              };
              
              document.addEventListener('mousemove', handleMouseMove);
              document.addEventListener('mouseup', handleMouseUp);
            }}
          >
            <svg className="w-4 h-4 text-foreground-muted" fill="currentColor" viewBox="0 0 12 12">
              <path d="M12 12H10V10H12V12ZM12 8H10V6H12V8ZM8 12H6V10H8V12ZM8 8H6V6H8V8Z"/>
            </svg>
          </div>
        </div>,
        document.body
      )}
      
      {/* Outputs */}
      {definition.outputs.map((output, index) => (
        <div key={output.id}>
          <RichTooltip
            title={output.name}
            description={output.description || `${output.type} output`}
            details={[
              { label: 'Type', value: output.type },
              { label: 'Multiple', value: output.multiple ? 'Yes' : 'No' }
            ]}
            delay={300}
            position="right"
          >
            <Handle
              type="source"
              position={Position.Right}
              id={output.id}
              style={{ 
                top: `${50 + (index * 24)}%`,
                transform: 'translateY(-50%)',
                right: '-2px'
              }}
              className={clsx(
                'w-4 h-4 rounded-full border-2 transition-all duration-200',
                'hover:scale-125',
                isDark 
                  ? 'bg-gray-700 border-gray-500 hover:bg-brand-600 hover:border-brand-400' 
                  : 'bg-white border-gray-300 hover:bg-brand-100 hover:border-brand-500'
              )}
              onMouseEnter={() => setHoveredPort(output.id)}
              onMouseLeave={() => setHoveredPort(null)}
            />
          </RichTooltip>
          
          {/* Port label */}
          {hoveredPort === output.id && (
            <div
              className={clsx(
                'absolute -right-2 text-xs font-medium pointer-events-none z-10',
                'bg-background-elevated border border-border rounded px-2 py-1 shadow-lg',
                'animate-fade-in',
                isDark ? 'text-gray-300' : 'text-gray-700'
              )}
              style={{
                top: `${50 + (index * 24)}%`,
                transform: 'translateY(-50%) translateX(100%)',
              }}
            >
              {output.name}
            </div>
          )}
        </div>
      ))}
    </div>
  );
});

CustomNode.displayName = 'CustomNode';

export default CustomNode;