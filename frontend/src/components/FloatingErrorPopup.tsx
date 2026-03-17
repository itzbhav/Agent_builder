import React, { useEffect, useRef, useState } from 'react';
import { ValidationError } from '../utils/workflowValidator';
import { AlertCircle, AlertTriangle, Info, X, CheckCircle } from 'lucide-react';
import { dynamicErrorGuidanceProvider, DynamicErrorContext } from '../utils/dynamicErrorGuidance';
import { useWorkflowStore } from '../store/workflowStore';

interface FloatingErrorPopupProps {
  errors: ValidationError[];
  nodeId?: string;
  edgeId?: string;
  position: { x: number; y: number };
  onClose: () => void;
  onFixAction?: (errorId: string) => void;
}

interface PopupSize {
  width: number;
  height: number;
}

export const FloatingErrorPopup: React.FC<FloatingErrorPopupProps> = ({
  errors,
  nodeId,
  edgeId,
  position,
  onClose,
  onFixAction
}) => {
  const popupRef = useRef<HTMLDivElement>(null);
  const { nodeDefinitions, nodes } = useWorkflowStore();
  
  // Calculate dynamic size based on content
  const calculateDynamicSize = (): PopupSize => {
    const primaryError = errors[0];
    const guidance = dynamicErrorGuidanceProvider.generateGuidance(primaryError, {});
    
    // Base dimensions
    let width = 300; // min width
    let height = 120; // min height
    
    // Adjust width based on content length
    const titleLength = (guidance.title || primaryError.message || '').length;
    const explanationLength = (guidance.explanation || '').length;
    const stepsCount = guidance.steps?.length || 0;
    
    if (titleLength > 50 || explanationLength > 100) {
      width = 400;
    }
    if (titleLength > 80 || explanationLength > 200 || stepsCount > 3) {
      width = 480;
    }
    
    // Adjust height based on content
    height += Math.min(stepsCount * 20, 100); // Add space for steps
    if (guidance.examples && guidance.examples.length > 0) {
      height += 40; // Space for examples
    }
    if (errors.length > 1) {
      height += 30; // Space for multiple errors indicator
    }
    
    return { width, height };
  };
  
  const [popupSize, setPopupSize] = useState<PopupSize>(() => calculateDynamicSize());
  const [isResizing, setIsResizing] = useState(false);
  
  // Temporarily disable outside click for testing
  useEffect(() => {
    console.log('🐛 Outside click handler disabled for testing');
    // const handleClickOutside = (event: MouseEvent) => {
    //   if (popupRef.current && !popupRef.current.contains(event.target as Node)) {
    //     console.log('🐛 Outside click detected, closing popup');
    //     onClose();
    //   }
    // };
    
    // // Add delay before enabling outside click detection
    // const timeoutId = setTimeout(() => {
    //   document.addEventListener('mousedown', handleClickOutside);
    // }, 2000); // Longer delay for testing
    
    return () => {
      // clearTimeout(timeoutId);
      // document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [onClose]);
  
  // No auto-close timer - only manual close
  // Users should control when to close the popup
  
  if (errors.length === 0) {
    console.log('🐛 FloatingErrorPopup: No errors to display');
    return null;
  }
  
  console.log('🐛 FloatingErrorPopup: Rendering with', errors.length, 'errors');
  console.log('🐛 Position:', position);
  console.log('🐛 NodeId:', nodeId, 'EdgeId:', edgeId);
  
  const primaryError = errors[0];
  const hasMultipleErrors = errors.length > 1;
  
  // Get dynamic context for rich guidance
  const node = nodeId ? nodes.find(n => n.id === nodeId) : undefined;
  const nodeDefinition = node ? nodeDefinitions[node.type] : undefined;
  const fieldSchema = primaryError.field && nodeDefinition?.config?.schema?.properties
    ? nodeDefinition.config.schema.properties[primaryError.field]
    : undefined;
  const currentValue = primaryError.field && node?.data?.config
    ? node.data.config[primaryError.field]
    : undefined;
  
  const context: DynamicErrorContext = {
    nodeDefinition,
    fieldSchema,
    currentValue,
    nodeId: primaryError.nodeId,
    allNodeDefinitions: nodeDefinitions
  };
  
  const guidance = dynamicErrorGuidanceProvider.generateGuidance(primaryError, context);
  
  const getIcon = (severity: string) => {
    switch (severity) {
      case 'error':
        return <AlertCircle className="w-4 h-4 text-error-600 flex-shrink-0" />;
      case 'warning':
        return <AlertTriangle className="w-4 h-4 text-warning-600 flex-shrink-0" />;
      case 'info':
        return <Info className="w-4 h-4 text-info-600 flex-shrink-0" />;
      default:
        return <CheckCircle className="w-4 h-4 text-success-600 flex-shrink-0" />;
    }
  };
  
  const getBorderColor = (severity: string) => {
    switch (severity) {
      case 'error': return 'border-error-200 bg-error-50';
      case 'warning': return 'border-warning-200 bg-warning-50';
      case 'info': return 'border-info-200 bg-info-50';
      default: return 'border-gray-200 bg-gray-50';
    }
  };
  
  // Use the exact position provided, don't adjust for viewport bounds
  const finalPosition = {
    left: position.x,
    top: position.y
  };
  
  console.log('🐛 FloatingErrorPopup using exact position:', finalPosition);
  
  return (
    <div
      ref={popupRef}
      className={`rounded-xl shadow-xl border-2 bg-background-elevated ${getBorderColor(primaryError.severity)} ${isResizing ? 'select-none' : ''}`}
      style={{
        // Adaptive positioning: relative when used inside absolute containers, fixed for edges
        position: position.x === 0 && position.y === 0 ? 'relative' : 'fixed',
        left: position.x === 0 && position.y === 0 ? 'auto' : finalPosition.left,
        top: position.x === 0 && position.y === 0 ? 'auto' : finalPosition.top,
        width: `${popupSize.width}px`,
        minWidth: '280px',
        maxWidth: '600px',
        minHeight: '120px',
        resize: 'both',
        overflow: 'auto',
        zIndex: 9999
      }}
      onClick={(e) => e.stopPropagation()}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-border">
        <div className="flex items-center gap-2">
          {getIcon(primaryError.severity)}
          <div>
            <h3 className="font-semibold text-base text-foreground leading-tight">
              {guidance.title || primaryError.message}
            </h3>
            {hasMultipleErrors && (
              <p className="text-sm text-foreground-muted mt-1">
                +{errors.length - 1} more issue{errors.length > 2 ? 's' : ''}
              </p>
            )}
          </div>
        </div>
        <button
          onClick={onClose}
          className="p-1 hover:bg-background-secondary rounded transition-colors"
        >
          <X className="w-3 h-3 text-foreground-secondary" />
        </button>
      </div>
      
      {/* Content */}
      <div className="p-3">
        {/* Explanation */}
        {guidance.explanation && (
          <p className="text-sm text-foreground-secondary mb-4 leading-relaxed">
            {guidance.explanation}
          </p>
        )}
        
        {/* Quick Actions */}
        <div className="flex gap-2 mb-3">
          {primaryError.auto_fix_available && onFixAction && (
            <button
              onClick={() => onFixAction(primaryError.id)}
              className="px-3 py-1.5 bg-brand-600 text-white rounded text-xs font-medium hover:bg-brand-700 transition-colors"
            >
              🔧 Quick Fix
            </button>
          )}
          {nodeId && (
            <button
              onClick={() => {
                useWorkflowStore.getState().setSelectedNode(nodeId);
                onClose();
              }}
              className="px-3 py-1.5 bg-background-secondary text-foreground rounded text-xs font-medium hover:bg-background-tertiary transition-colors"
            >
              📋 Select Node
            </button>
          )}
        </div>
        
        {/* Steps/Examples (if available) */}
        {guidance.steps && guidance.steps.length > 0 && (
          <div className="mb-4">
            <p className="text-sm font-medium text-foreground mb-2">📋 How to fix:</p>
            <ul className="text-sm text-foreground-secondary space-y-2">
              {guidance.steps.slice(0, 4).map((step, index) => (
                <li key={index} className="flex items-start gap-2">
                  <span className="text-brand-600 font-semibold min-w-[20px]">{index + 1}.</span>
                  <span className="leading-relaxed">{step}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        
        {/* Examples */}
        {guidance.examples && guidance.examples.length > 0 && (
          <div className="mb-3">
            <p className="text-sm font-medium text-foreground mb-2">💡 Example:</p>
            <code className="text-sm bg-background-secondary px-3 py-2 rounded-lg block text-foreground leading-relaxed">
              {guidance.examples[0]}
            </code>
          </div>
        )}
      </div>
      
      {/* Multiple errors indicator */}
      {hasMultipleErrors && (
        <div className="border-t border-border px-3 py-2">
          <button
            className="text-xs text-brand-600 hover:text-brand-700 font-medium"
            onClick={() => {
              // TODO: Show all errors in detailed modal
              console.log('Show all errors:', errors);
            }}
          >
            View all {errors.length} issues →
          </button>
        </div>
      )}
      
      {/* Resize Handle */}
      <div className="absolute bottom-0 right-0 w-4 h-4 cursor-nw-resize opacity-50 hover:opacity-100 transition-opacity">
        <svg className="w-4 h-4 text-foreground-muted" fill="currentColor" viewBox="0 0 24 24">
          <path d="M22 22H20V20H22V22ZM22 18H20V16H22V18ZM18 22H16V20H18V22ZM18 18H16V16H18V18ZM14 22H12V20H14V22ZM22 14H20V12H22V14Z"/>
        </svg>
      </div>
    </div>
  );
};