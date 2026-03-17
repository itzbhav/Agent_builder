import React, { useState } from 'react';
import { AlertCircle, AlertTriangle, HelpCircle, X } from 'lucide-react';
import { ValidationError } from '../utils/workflowValidator';
import { dynamicErrorGuidanceProvider, DynamicErrorContext } from '../utils/dynamicErrorGuidance';
import { useWorkflowStore } from '../store/workflowStore';

interface ValidationFieldHelperProps {
  fieldName: string;
  fieldErrors: ValidationError[];
  fieldSchema?: any;
  nodeType?: string;
  currentValue?: any;
  className?: string;
}

export const ValidationFieldHelper: React.FC<ValidationFieldHelperProps> = ({
  fieldName,
  fieldErrors,
  fieldSchema,
  nodeType,
  currentValue,
  className = ''
}) => {
  const [showDetailedHelp, setShowDetailedHelp] = useState(false);
  const { nodes, nodeDefinitions } = useWorkflowStore();
  
  const hasErrors = fieldErrors.filter(e => e.severity === 'error').length > 0;
  const hasWarnings = fieldErrors.filter(e => e.severity === 'warning').length > 0;
  
  if (fieldErrors.length === 0) {
    return null;
  }

  const mainError = fieldErrors[0];
  
  // Get node definition for dynamic context
  const node = mainError.nodeId ? nodes.find(n => n.id === mainError.nodeId) : undefined;
  const nodeDefinition = node ? nodeDefinitions[node.type] : undefined;
  
  const context: DynamicErrorContext = {
    nodeDefinition,
    fieldSchema,
    currentValue,
    nodeId: mainError.nodeId,
    allNodeDefinitions: nodeDefinitions
  };

  const guidance = dynamicErrorGuidanceProvider.generateGuidance(mainError, context);

  return (
    <div className={`mt-1 ${className}`}>
      {/* Inline Error Message */}
      <div className={`flex items-start gap-2 text-xs p-2 rounded ${
        hasErrors 
          ? 'bg-error-50 text-error-700 border border-error-200' 
          : 'bg-warning-50 text-warning-700 border border-warning-200'
      }`}>
        {hasErrors ? (
          <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
        ) : (
          <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
        )}
        
        <div className="flex-1 min-w-0">
          <p className="font-medium">{mainError.message}</p>
          {mainError.details && (
            <p className="mt-1 opacity-90">{mainError.details}</p>
          )}
          
          {/* Quick Help */}
          <div className="mt-2 flex items-center gap-2">
            <button
              onClick={() => setShowDetailedHelp(true)}
              className="flex items-center gap-1 text-xs underline hover:no-underline transition-all"
            >
              <HelpCircle className="w-3 h-3" />
              How to fix this
            </button>
            
            {guidance.examples && guidance.examples.length > 0 && (
              <div className="text-xs opacity-75">
                Example: <code className="bg-white/50 px-1 rounded">{guidance.examples[0]}</code>
              </div>
            )}
          </div>
        </div>
      </div>
      
      {/* Detailed Help Modal */}
      {showDetailedHelp && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl border max-w-md w-full max-h-[80vh] overflow-auto">
            <div className="flex items-center justify-between p-4 border-b">
              <h3 className="font-medium flex items-center gap-2">
                <HelpCircle className="w-4 h-4" />
                Fix "{fieldName}" Field
              </h3>
              <button
                onClick={() => setShowDetailedHelp(false)}
                className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            
            <div className="p-4 space-y-3">
              <div className={`p-3 rounded ${
                hasErrors ? 'bg-error-50 text-error-800' : 'bg-warning-50 text-warning-800'
              }`}>
                <p className="font-medium text-sm">{guidance.title}</p>
                <p className="text-xs mt-1">{guidance.explanation}</p>
              </div>
              
              <div>
                <h4 className="font-medium text-sm mb-2">Steps to fix:</h4>
                <ol className="text-xs space-y-1 list-decimal list-inside text-gray-600 dark:text-gray-400">
                  {guidance.steps.map((step, index) => (
                    <li key={index}>{step.replace(/^\d+\.\s*/, '')}</li>
                  ))}
                </ol>
              </div>
              
              {guidance.examples && guidance.examples.length > 0 && (
                <div>
                  <h4 className="font-medium text-sm mb-2">Valid examples:</h4>
                  <div className="space-y-1">
                    {guidance.examples.map((example, index) => (
                      <code key={index} className="block text-xs bg-gray-100 dark:bg-gray-700 p-2 rounded">
                        {example}
                      </code>
                    ))}
                  </div>
                </div>
              )}
              
              {fieldSchema?.description && (
                <div className="text-xs text-gray-500 bg-gray-50 dark:bg-gray-800 p-2 rounded">
                  <strong>Field description:</strong> {fieldSchema.description}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};