import React, { useState } from 'react';
import { X, AlertCircle, CheckCircle2, ExternalLink, Copy, Book, Lightbulb } from 'lucide-react';
import { ValidationError } from '../utils/workflowValidator';
import { dynamicErrorGuidanceProvider, DynamicErrorContext } from '../utils/dynamicErrorGuidance';
import { useWorkflowStore } from '../store/workflowStore';
import toast from 'react-hot-toast';

interface ErrorGuidanceModalProps {
  error: ValidationError;
  isOpen: boolean;
  onClose: () => void;
  onFixApplied?: () => void;
}

export const ErrorGuidanceModal: React.FC<ErrorGuidanceModalProps> = ({
  error,
  isOpen,
  onClose,
  onFixApplied
}) => {
  const [copiedStep, setCopiedStep] = useState<number | null>(null);
  const { nodeDefinitions, setSelectedNode } = useWorkflowStore();
  
  if (!isOpen) return null;

  // Get dynamic context for guidance generation
  const node = error.nodeId ? useWorkflowStore.getState().nodes.find(n => n.id === error.nodeId) : undefined;
  const nodeDefinition = node ? nodeDefinitions[node.type] : undefined;
  
  // Extract field schema from node definition
  const fieldSchema = error.field && nodeDefinition?.config?.schema?.properties
    ? nodeDefinition.config.schema.properties[error.field]
    : undefined;
  
  // Get current value from node config
  const currentValue = error.field && node?.data?.config
    ? node.data.config[error.field]
    : undefined;
  
  const context: DynamicErrorContext = {
    nodeDefinition,
    fieldSchema,
    currentValue,
    nodeId: error.nodeId,
    allNodeDefinitions: nodeDefinitions
  };

  const guidance = dynamicErrorGuidanceProvider.generateGuidance(error, context);

  const handleCopyStep = async (step: string, index: number) => {
    try {
      await navigator.clipboard.writeText(step);
      setCopiedStep(index);
      setTimeout(() => setCopiedStep(null), 2000);
      toast.success('Step copied to clipboard');
    } catch (err) {
      toast.error('Failed to copy step');
    }
  };

  const handleGoToNode = () => {
    if (error.nodeId) {
      setSelectedNode(error.nodeId);
      onClose();
      toast.success('Node selected - check the Properties panel');
    }
  };

  const getSeverityColor = () => {
    switch (error.severity) {
      case 'error': return 'text-error-600 bg-error-50 border-error-200';
      case 'warning': return 'text-warning-600 bg-warning-50 border-warning-200';
      default: return 'text-info-600 bg-info-50 border-info-200';
    }
  };

  const getSeverityIcon = () => {
    return <AlertCircle className="w-5 h-5" />;
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-2xl border max-w-2xl w-full max-h-[90vh] overflow-auto animate-scale-in">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg border ${getSeverityColor()}`}>
              {getSeverityIcon()}
            </div>
            <div>
              <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100">
                How to Fix This Issue
              </h2>
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                {error.severity === 'error' ? 'Critical error' : 'Warning'} • {error.type} issue
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Problem Description */}
          <div className="space-y-3">
            <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 flex items-center gap-2">
              <AlertCircle className="w-5 h-5 text-orange-600" />
              What's Wrong?
            </h3>
            <div className={`p-4 rounded-lg border ${getSeverityColor()}`}>
              <h4 className="font-medium mb-2">{guidance.title}</h4>
              <p className="text-sm">{guidance.explanation}</p>
            </div>
          </div>

          {/* Solution Steps */}
          <div className="space-y-3">
            <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 flex items-center gap-2">
              <Lightbulb className="w-5 h-5 text-blue-600" />
              How to Fix It
            </h3>
            <div className="space-y-3">
              {guidance.steps.map((step, index) => (
                <div 
                  key={index} 
                  className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg group hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                >
                  <div className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-medium mt-0.5">
                    {step.startsWith('1.') || step.startsWith('2.') || step.startsWith('3.') || step.startsWith('4.') 
                      ? step.charAt(0) 
                      : index + 1}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-line">
                      {step.replace(/^\d+\.\s*/, '')}
                    </p>
                  </div>
                  <button
                    onClick={() => handleCopyStep(step, index)}
                    className="flex-shrink-0 p-1 opacity-0 group-hover:opacity-100 hover:bg-gray-200 dark:hover:bg-gray-600 rounded transition-all"
                    title="Copy step"
                  >
                    {copiedStep === index ? (
                      <CheckCircle2 className="w-4 h-4 text-green-600" />
                    ) : (
                      <Copy className="w-4 h-4 text-gray-500" />
                    )}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Examples */}
          {guidance.examples && guidance.examples.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 flex items-center gap-2">
                <Book className="w-5 h-5 text-green-600" />
                Examples
              </h3>
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                <ul className="space-y-2">
                  {guidance.examples.map((example, index) => (
                    <li key={index} className="text-sm text-gray-700 dark:text-gray-300 flex items-center gap-2">
                      <div className="w-1.5 h-1.5 bg-green-600 rounded-full flex-shrink-0"></div>
                      <code className="bg-white dark:bg-gray-700 px-2 py-1 rounded text-xs font-mono">
                        {example}
                      </code>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* Quick Actions */}
          <div className="flex flex-wrap gap-3 pt-4 border-t">
            {error.nodeId && (
              <button
                onClick={handleGoToNode}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                <ExternalLink className="w-4 h-4" />
                Go to Node
              </button>
            )}
            
            {error.auto_fix_available && (
              <button
                onClick={() => {
                  console.log('Auto-fix requested for:', error.id);
                  onFixApplied?.();
                  toast.success('Quick fix applied');
                }}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
              >
                <CheckCircle2 className="w-4 h-4" />
                Quick Fix Available
              </button>
            )}
            
            <button
              onClick={() => {
                // TODO: Open documentation
                toast('Documentation coming soon', {
                  icon: '📚',
                  duration: 3000
                });
              }}
              className="flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
            >
              <Book className="w-4 h-4" />
              Learn More
            </button>
          </div>

          {/* Help Text */}
          {guidance.learnMore && (
            <div className="text-xs text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-800 rounded-lg p-3">
              💡 <strong>Tip:</strong> {guidance.learnMore}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};