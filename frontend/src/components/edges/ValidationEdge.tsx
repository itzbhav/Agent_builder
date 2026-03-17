import React, { useState } from 'react';
import { createPortal } from 'react-dom';
import { EdgeProps, getSmoothStepPath, BaseEdge, EdgeLabelRenderer, Position } from 'reactflow';
import { AlertTriangle, AlertCircle } from 'lucide-react';
import { useWorkflowStore } from '../../store/workflowStore';
import clsx from 'clsx';

export default function ValidationEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  style = {},
  markerEnd,
  selected,
}: EdgeProps) {
  const { edgeErrors } = useWorkflowStore();
  const [showErrorPopup, setShowErrorPopup] = useState(false);
  const [popupPosition, setPopupPosition] = useState({ x: 0, y: 0 });
  const [popupSize, setPopupSize] = useState({ width: 320, height: 180 });
  const [isResizing, setIsResizing] = useState(false);
  
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition: sourcePosition as Position,
    targetX,
    targetY,
    targetPosition: targetPosition as Position,
  });

  const errors = edgeErrors[id] || [];
  const hasErrors = errors.filter(e => e.severity === 'error').length > 0;
  const hasWarnings = errors.filter(e => e.severity === 'warning').length > 0;

  // Determine edge styling based on validation state
  let edgeStyle: React.CSSProperties = {
    strokeWidth: 2,
    ...style,
  };

  if (hasErrors) {
    edgeStyle = {
      ...edgeStyle,
      stroke: '#EF4444', // error-500
      strokeWidth: 3,
      strokeDasharray: '8 4',
      animation: 'dash 1s linear infinite',
    };
  } else if (hasWarnings) {
    edgeStyle = {
      ...edgeStyle,
      stroke: '#F59E0B', // warning-500
      strokeWidth: 2.5,
      strokeDasharray: '6 2',
    };
  } else if (selected) {
    edgeStyle = {
      ...edgeStyle,
      stroke: '#8B5CF6', // brand-500
      strokeWidth: 3,
    };
  } else {
    edgeStyle = {
      ...edgeStyle,
      stroke: '#9CA3AF', // gray-400
    };
  }

  return (
    <>
      <BaseEdge
        path={edgePath}
        markerEnd={markerEnd}
        style={edgeStyle}
      />
      
      {/* Enhanced clickable validation indicator */}
      {(hasErrors || hasWarnings) && (
        <EdgeLabelRenderer>
          <button
            onClick={(e) => {
              e.stopPropagation();
              console.log('🐛 Edge error indicator clicked!', id);
              console.log('🐛 Edge errors:', errors);
              // Get absolute position for edge popups
              const rect = e.currentTarget.getBoundingClientRect();
              const position = { x: rect.right + 10, y: rect.top - 10 };
              console.log('🐛 Edge popup position:', position);
              setPopupPosition(position);
              setShowErrorPopup(true);
              console.log('🐛 Edge showErrorPopup set to true');
            }}
            style={{
              position: 'absolute',
              transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`,
              pointerEvents: 'all',
            }}
            className={clsx(
              "flex items-center justify-center w-7 h-7 rounded-full shadow-lg transition-all hover:scale-110 cursor-pointer",
              "border-2 border-white",
              hasErrors ? 'bg-error-500 hover:bg-error-600' : 'bg-warning-500 hover:bg-warning-600'
            )}
            title={`Connection issue - Click for details`}
          >
            {hasErrors ? (
              <AlertCircle className="w-4 h-4 text-white" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-white" />
            )}
            
            {/* Error count badge */}
            {errors.length > 1 && (
              <div className="absolute -top-1 -right-1 w-4 h-4 bg-gray-800 text-white rounded-full flex items-center justify-center">
                <span className="text-xs font-bold">{errors.length}</span>
              </div>
            )}
          </button>
          
          {/* Portal-rendered popup - identical to node popups */}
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
                errors.find(e => e.severity === 'error')
                  ? 'border-error-500 dark:border-error-400' 
                  : 'border-warning-500 dark:border-warning-400'
              )}
              onClick={(e) => e.stopPropagation()}
            >
              {/* Fixed Header */}
              <div className="flex items-center justify-between p-4 border-b border-border flex-shrink-0">
                <h3 className={clsx(
                  "font-semibold text-base leading-tight",
                  errors.find(e => e.severity === 'error')
                    ? 'text-error-700 dark:text-error-400'
                    : 'text-warning-700 dark:text-warning-400'
                )}>
                  {errors[0].title || errors[0].message}
                </h3>
                <button
                  onClick={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    console.log('🐛 Edge close button clicked!');
                    setShowErrorPopup(false);
                  }}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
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
                  {errors[0].explanation || errors[0].details || 'Connection issue details'}
                </p>
                {errors[0].suggestions && errors[0].suggestions.length > 0 && (
                  <div className="text-sm text-foreground-muted">
                    💡 {errors[0].suggestions[0]}
                  </div>
                )}
              </div>
              
              {/* Custom resize handle - identical to node popups */}
              <div 
                className="absolute bottom-0 right-0 w-4 h-4 cursor-nw-resize opacity-50 hover:opacity-100 transition-opacity"
                title="Drag to resize"
                onMouseDown={(e) => {
                  e.preventDefault();
                  setIsResizing(true);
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
                    setIsResizing(false);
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
        </EdgeLabelRenderer>
      )}
    </>
  );
}