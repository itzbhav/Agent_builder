import React, { useEffect, useState } from 'react';
import { AlertTriangle, AlertCircle, Info, CheckCircle, X, Settings, HelpCircle } from 'lucide-react';
import { ValidationError } from '../utils/workflowValidator';
import { ValidationUXManager, DEFAULT_VALIDATION_PREFERENCES, ValidationPreferences } from '../utils/validationUX';
import { ErrorGuidanceModal } from './ErrorGuidanceModal';
import { useWorkflowStore } from '../store/workflowStore';

interface ValidationNotificationsProps {
  errors: ValidationError[];
  warnings: ValidationError[];
  onDismiss?: (errorId: string) => void;
  onNodeSelect?: (nodeId: string) => void;
}

interface NotificationItem extends ValidationError {
  timestamp: number;
  dismissed: boolean;
}

export const ValidationNotifications: React.FC<ValidationNotificationsProps> = ({
  errors,
  warnings,
  onDismiss,
  onNodeSelect
}) => {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [dismissedIds, setDismissedIds] = useState<Set<string>>(new Set());
  const [preferences, setPreferences] = useState<ValidationPreferences>(DEFAULT_VALIDATION_PREFERENCES);
  const [showSettings, setShowSettings] = useState(false);
  const [selectedErrorForGuidance, setSelectedErrorForGuidance] = useState<ValidationError | null>(null);
  const { setSelectedNode, selectedNode } = useWorkflowStore();
  const [uxManager] = useState(() => new ValidationUXManager(preferences));

  // Update UX manager when preferences change
  useEffect(() => {
    uxManager.updatePreferences(preferences);
  }, [preferences, uxManager]);

  // Update notifications when errors/warnings change (with UX filtering)
  useEffect(() => {
    const allValidationItems = [...errors, ...warnings];
    
    // Apply UX filtering and context awareness
    const contextualErrors = uxManager.getContextualErrors(
      allValidationItems, 
      selectedNode || undefined,
      false // TODO: detect if workflow is complete
    );
    
    const filteredErrors = uxManager.filterErrorsByPreferences(contextualErrors);
    const groupedErrors = uxManager.groupSimilarErrors(filteredErrors);
    
    // Only show if UX manager allows it
    if (!uxManager.shouldShowValidation(allValidationItems)) {
      setNotifications([]);
      return;
    }
    
    const newNotifications: NotificationItem[] = [];
    const maxNotifications = uxManager.getMaxNotifications();

    groupedErrors.slice(0, maxNotifications).forEach(item => {
      if (!dismissedIds.has(item.id)) {
        newNotifications.push({
          ...item,
          timestamp: Date.now(),
          dismissed: false
        });
      }
    });

    setNotifications(newNotifications);
  }, [errors, warnings, dismissedIds, selectedNode, uxManager]);

  const handleDismiss = (errorId: string) => {
    setDismissedIds(prev => new Set([...Array.from(prev), errorId]));
    onDismiss?.(errorId);
  };

  const handleNodeClick = (nodeId?: string) => {
    if (nodeId) {
      setSelectedNode(nodeId);
      onNodeSelect?.(nodeId);
    }
  };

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

  const getNotificationStyles = (severity: string) => {
    switch (severity) {
      case 'error':
        return 'bg-error-50 border-error-200 text-error-800';
      case 'warning':
        return 'bg-warning-50 border-warning-200 text-warning-800';
      case 'info':
        return 'bg-info-50 border-info-200 text-info-800';
      default:
        return 'bg-success-50 border-success-200 text-success-800';
    }
  };

  const ValidationSettings = () => (
    <div className="fixed top-20 right-6 z-50 max-w-sm bg-white dark:bg-gray-800 rounded-lg shadow-xl border p-4">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-medium text-sm">Validation Settings</h3>
        <button onClick={() => setShowSettings(false)} className="text-gray-400 hover:text-gray-600">
          <X className="w-4 h-4" />
        </button>
      </div>
      
      <div className="space-y-4 text-xs">
        <div>
          <label className="block font-medium mb-2">Validation Mode</label>
          <select 
            value={preferences.mode}
            onChange={(e) => setPreferences({...preferences, mode: e.target.value as any})}
            className="w-full p-2 border rounded text-xs"
          >
            <option value="minimal">Minimal - Only critical errors</option>
            <option value="balanced">Balanced - Smart filtering (recommended)</option>
            <option value="strict">Strict - Show all issues</option>
          </select>
        </div>
        
        <div>
          <label className="block font-medium mb-2">Show Notifications</label>
          <select 
            value={preferences.showNotifications}
            onChange={(e) => setPreferences({...preferences, showNotifications: e.target.value as any})}
            className="w-full p-2 border rounded text-xs"
          >
            <option value="critical-only">Critical errors only</option>
            <option value="errors-only">Errors only</option>
            <option value="all">All issues</option>
            <option value="none">None (summary only)</option>
          </select>
        </div>
        
        <div className="flex items-center justify-between">
          <label className="font-medium">Show warnings</label>
          <input 
            type="checkbox" 
            checked={preferences.showWarnings}
            onChange={(e) => setPreferences({...preferences, showWarnings: e.target.checked})}
          />
        </div>
      </div>
    </div>
  );

  if (notifications.length === 0 && !showSettings) {
    return null;
  }

  return (
    <>
      {showSettings && <ValidationSettings />}
      
      <div className="fixed top-20 right-6 z-50 max-w-md space-y-2">
        {/* Settings Button */}
        <div className="flex justify-end mb-2">
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
            title="Validation Settings"
          >
            <Settings className="w-4 h-4" />
          </button>
        </div>

        {notifications.map((notification) => (
          <div
            key={notification.id}
            className={`
              rounded-lg border shadow-lg p-3 animate-slide-in-right
              ${getNotificationStyles(notification.severity)}
            `}
          >
            <div className="flex items-start gap-3">
              {getIcon(notification.severity)}
              
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">
                      {notification.message}
                    </p>
                    
                    {notification.details && (
                      <p className="text-xs mt-1 opacity-80">
                        {notification.details}
                      </p>
                    )}
                    
                    <div className="flex gap-2 mt-2">
                      {notification.nodeId && (
                        <button
                          onClick={() => handleNodeClick(notification.nodeId)}
                          className="text-xs font-medium text-blue-600 hover:text-blue-700 underline transition-colors"
                        >
                          Go to node
                        </button>
                      )}
                      <button
                        onClick={() => setSelectedErrorForGuidance(notification)}
                        className="flex items-center gap-1 text-xs font-medium text-purple-600 hover:text-purple-700 underline transition-colors"
                      >
                        <HelpCircle className="w-3 h-3" />
                        How to fix
                      </button>
                    </div>
                  </div>
                  
                  <button
                    onClick={() => handleDismiss(notification.id)}
                    className="p-1 hover:bg-black/10 rounded transition-colors flex-shrink-0"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      {/* Error Guidance Modal */}
      {selectedErrorForGuidance && (
        <ErrorGuidanceModal
          error={selectedErrorForGuidance}
          isOpen={true}
          onClose={() => setSelectedErrorForGuidance(null)}
          onFixApplied={() => {
            setSelectedErrorForGuidance(null);
            setDismissedIds(prev => new Set([...Array.from(prev), selectedErrorForGuidance.id]));
          }}
        />
      )}
    </>
  );
};

// Compact validation summary for the toolbar
export const ValidationSummary: React.FC<{
  errorCount: number;
  warningCount: number;
  onClick?: () => void;
}> = ({ errorCount, warningCount, onClick }) => {
  if (errorCount === 0 && warningCount === 0) {
    return (
      <div className="flex items-center gap-2 text-success-600">
        <CheckCircle className="w-4 h-4" />
        <span className="text-sm font-medium">Valid</span>
      </div>
    );
  }

  return (
    <button
      onClick={onClick}
      className="flex items-center gap-2 px-3 py-1.5 rounded-lg border transition-colors hover:bg-background-secondary"
    >
      {errorCount > 0 && (
        <div className="flex items-center gap-1 text-error-600">
          <AlertCircle className="w-4 h-4" />
          <span className="text-sm font-medium">{errorCount}</span>
        </div>
      )}
      
      {warningCount > 0 && (
        <div className="flex items-center gap-1 text-warning-600">
          <AlertTriangle className="w-4 h-4" />
          <span className="text-sm font-medium">{warningCount}</span>
        </div>
      )}
    </button>
  );
};

// Validation panel for detailed view
export const ValidationPanel: React.FC<{
  errors: ValidationError[];
  warnings: ValidationError[];
  isOpen: boolean;
  onClose: () => void;
  onNodeSelect?: (nodeId: string) => void;
}> = ({ errors, warnings, isOpen, onClose, onNodeSelect }) => {
  const { setSelectedNode } = useWorkflowStore();
  const [selectedErrorForGuidance, setSelectedErrorForGuidance] = useState<ValidationError | null>(null);

  const handleNodeClick = (nodeId?: string) => {
    if (nodeId) {
      setSelectedNode(nodeId);
      onNodeSelect?.(nodeId);
    }
  };

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6">
      <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-2xl max-h-[80vh] flex flex-col">
        <div className="flex items-center justify-between p-6 border-b border-border">
          <h2 className="text-xl font-semibold text-foreground">Workflow Validation</h2>
          <button
            onClick={onClose}
            className="p-2 hover:bg-background-secondary rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        
        <div className="flex-1 overflow-auto p-6 space-y-6">
          {errors.length > 0 && (
            <div>
              <h3 className="text-lg font-medium text-error-600 mb-3 flex items-center gap-2">
                <AlertCircle className="w-5 h-5" />
                Errors ({errors.length})
              </h3>
              <div className="space-y-2">
                {errors.map((error) => (
                  <div
                    key={error.id}
                    className="bg-error-50 border border-error-200 rounded-lg p-3"
                  >
                    <p className="text-sm font-medium text-error-800">{error.message}</p>
                    {error.details && (
                      <p className="text-xs text-error-700 mt-1">{error.details}</p>
                    )}
                    <div className="flex gap-2 mt-2">
                      {error.nodeId && (
                        <button
                          onClick={() => handleNodeClick(error.nodeId)}
                          className="text-xs font-medium text-blue-600 hover:text-blue-700 underline"
                        >
                          Go to node
                        </button>
                      )}
                      <button
                        onClick={() => setSelectedErrorForGuidance(error)}
                        className="flex items-center gap-1 text-xs font-medium text-purple-600 hover:text-purple-700 underline"
                      >
                        <HelpCircle className="w-3 h-3" />
                        How to fix
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {warnings.length > 0 && (
            <div>
              <h3 className="text-lg font-medium text-warning-600 mb-3 flex items-center gap-2">
                <AlertTriangle className="w-5 h-5" />
                Warnings ({warnings.length})
              </h3>
              <div className="space-y-2">
                {warnings.map((warning) => (
                  <div
                    key={warning.id}
                    className="bg-warning-50 border border-warning-200 rounded-lg p-3"
                  >
                    <p className="text-sm font-medium text-warning-800">{warning.message}</p>
                    {warning.details && (
                      <p className="text-xs text-warning-700 mt-1">{warning.details}</p>
                    )}
                    <div className="flex gap-2 mt-2">
                      {warning.nodeId && (
                        <button
                          onClick={() => handleNodeClick(warning.nodeId)}
                          className="text-xs font-medium text-blue-600 hover:text-blue-700 underline"
                        >
                          Go to node
                        </button>
                      )}
                      <button
                        onClick={() => setSelectedErrorForGuidance(warning)}
                        className="flex items-center gap-1 text-xs font-medium text-purple-600 hover:text-purple-700 underline"
                      >
                        <HelpCircle className="w-3 h-3" />
                        How to fix
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          
          {errors.length === 0 && warnings.length === 0 && (
            <div className="text-center py-8">
              <CheckCircle className="w-12 h-12 text-success-600 mx-auto mb-3" />
              <h3 className="text-lg font-medium text-success-600 mb-2">All Good!</h3>
              <p className="text-sm text-foreground-muted">
                Your workflow has no validation errors or warnings.
              </p>
            </div>
          )}
        </div>
        
        {/* Error Guidance Modal for ValidationPanel */}
        {selectedErrorForGuidance && (
          <ErrorGuidanceModal
            error={selectedErrorForGuidance}
            isOpen={true}
            onClose={() => setSelectedErrorForGuidance(null)}
            onFixApplied={() => setSelectedErrorForGuidance(null)}
          />
        )}
      </div>
    </div>
  );
};