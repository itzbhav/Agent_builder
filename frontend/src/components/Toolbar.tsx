import React, { useState, useEffect, useCallback } from 'react';
import { useWorkflowStore } from '../store/workflowStore';
import { workflowApi, agentApi } from '../services/api';
import { useKeyboardShortcuts, createShortcut, getModifierKey } from '../hooks/useKeyboardShortcuts';
import { useKeyboardShortcutsContext } from '../contexts/KeyboardShortcutsContext';
import { announceToScreenReader } from '../utils/focusManagement';
import { ValidationSummary, ValidationPanel } from './ValidationNotifications';
import toast from 'react-hot-toast';
import { 
  FiSave, 
  FiDownload, 
  FiPlay, 
  FiPackage, 
  FiTrash2,
  FiFile,
  FiCheck,
  FiFolder,
  FiAlertTriangle
} from 'react-icons/fi';
import { AgentConfig } from '../types';
import WorkflowBrowser from './WorkflowBrowser';
import { useTheme } from '../contexts/ThemeContext';
import clsx from 'clsx';

const Toolbar: React.FC = () => {
  const { 
    workflowId,
    workflowName, 
    workflowDescription, 
    nodes, 
    edges,
    validationErrors,
    validationWarnings,
    setWorkflowInfo,
    clearWorkflow,
    validateWorkflow
  } = useWorkflowStore();
  
  const [isSaving, setIsSaving] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [showAgentModal, setShowAgentModal] = useState(false);
  const [showWorkflowBrowser, setShowWorkflowBrowser] = useState(false);
  const [showValidationPanel, setShowValidationPanel] = useState(false);
  const { isDark } = useTheme();
  
  const handleSave = useCallback(async () => {
    setIsSaving(true);
    try {
      const workflow = {
        name: workflowName,
        description: workflowDescription,
        nodes: nodes.map(node => ({
          id: node.id,
          type: node.type,
          position: node.position,
          data: node.data,
        })),
        edges: edges.map(edge => ({
          id: edge.id,
          source: edge.source,
          target: edge.target,
          sourceHandle: edge.sourceHandle,
          targetHandle: edge.targetHandle,
        })),
      };
      
      const result = workflowId 
        ? await workflowApi.updateWorkflow(workflowId, workflow)
        : await workflowApi.createWorkflow(workflow);
      
      if (!workflowId && result.id) {
        useWorkflowStore.setState({ 
          workflowId: result.id,
          currentWorkflowId: result.id 
        });
      }
      
      toast.success('Workflow saved successfully');
    } catch (error) {
      toast.error('Failed to save workflow');
      console.error(error);
    } finally {
      setIsSaving(false);
    }
  }, [workflowName, workflowDescription, nodes, edges, workflowId]);
  
  const handleValidate = useCallback(async () => {
    if (!workflowId) {
      toast.error('Save the workflow first');
      return;
    }
    
    setIsValidating(true);
    try {
      // Use detailed validation with all information
      await validateWorkflow(true); // forceDetailed = true
      
      // Check the results from the store
      const { validationResult } = useWorkflowStore.getState();
      if (validationResult?.isValid) {
        toast.success('Workflow is valid!');
      } else {
        const errorCount = validationResult?.errors?.length || 0;
        const warningCount = validationResult?.warnings?.length || 0;
        if (errorCount > 0) {
          toast.error(`${errorCount} error${errorCount !== 1 ? 's' : ''} found - check the validation panel`);
        } else if (warningCount > 0) {
          toast.success(`Workflow is valid! ${warningCount} suggestion${warningCount !== 1 ? 's' : ''} available.`);
        }
      }
    } catch (error) {
      toast.error('Failed to validate workflow');
      console.error('Validation error:', error);
    } finally {
      setIsValidating(false);
    }
  }, [workflowId, validateWorkflow]);
  
  const handleTest = useCallback(async () => {
    if (!workflowId) {
      toast.error('Save the workflow first');
      return;
    }
    
    try {
      const result = await workflowApi.executeWorkflow(workflowId);
      if (result.success) {
        toast.success('Test execution completed');
        console.log('Execution result:', result);
      } else {
        toast.error('Test execution failed');
      }
    } catch (error) {
      toast.error('Failed to test workflow');
    }
  }, [workflowId]);
  
  const handleNewWorkflow = useCallback(() => {
    if (window.confirm('Create a new workflow? Unsaved changes will be lost.')) {
      clearWorkflow();
      toast.success('New workflow created');
    }
  }, [clearWorkflow]);
  
  // Register keyboard shortcuts (simplified to prevent loops)
  const { registerShortcut } = useKeyboardShortcutsContext();
  
  useEffect(() => {
    if (!registerShortcut) return; // Guard against undefined
    
    const modKey = getModifierKey();
    
    // Use simple inline functions to avoid handler dependency issues
    const shortcuts = [
      createShortcut('s', () => handleSave(), 'Save workflow', 'workflow', { [modKey]: true }),
      createShortcut('n', () => handleNewWorkflow(), 'New workflow', 'workflow', { [modKey]: true }),
      createShortcut('o', () => setShowWorkflowBrowser(true), 'Open workflow browser', 'workflow', { [modKey]: true }),
      createShortcut('Enter', () => handleValidate(), 'Validate workflow', 'workflow', { [modKey]: true }),
      createShortcut('F5', () => handleTest(), 'Test/Run workflow', 'workflow'),
    ];
    
    // Register shortcuts one by one with error handling
    shortcuts.forEach(shortcut => {
      try {
        registerShortcut(shortcut);
      } catch (error) {
        console.warn('Failed to register shortcut:', shortcut.key, error);
      }
    });
    
  }, []); // Empty dependency array to register only once
  
  return (
    <>
      <div className={clsx(
        "border-b px-4 py-3 transition-colors",
        isDark ? "bg-gray-800 border-gray-700" : "bg-white border-gray-200"
      )}>
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <input
              type="text"
              value={workflowName}
              onChange={(e) => setWorkflowInfo(e.target.value, workflowDescription)}
              className={clsx(
                "text-lg font-semibold bg-transparent border-none rounded px-2 py-1",
                "focus:outline-none focus:ring-2 focus:ring-brand-500",
                isDark ? "text-gray-100 placeholder-gray-500" : "text-gray-900 placeholder-gray-400"
              )}
              placeholder="Workflow Name"
              aria-label="Workflow name"
            />
            
            <div className="flex items-center space-x-2" role="toolbar" aria-label="Workflow actions">
              <button
                onClick={handleNewWorkflow}
                className={clsx(
                  "p-2 rounded-lg transition-colors",
                  "hover:bg-gray-100 dark:hover:bg-gray-700",
                  isDark ? "text-gray-400 hover:text-gray-200" : "text-gray-600 hover:text-gray-900"
                )}
                title="New Workflow (Ctrl+N)"
                aria-label="Create new workflow"
              >
                <FiFile size={18} />
              </button>
              
              <button
                type="button"
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  setShowWorkflowBrowser(true);
                }}
                className={clsx(
                  "p-2 rounded-lg transition-colors",
                  "hover:bg-gray-100 dark:hover:bg-gray-700",
                  isDark ? "text-gray-400 hover:text-gray-200" : "text-gray-600 hover:text-gray-900"
                )}
                title="Browse Workflows (Ctrl+O)"
                aria-label="Open workflow browser"
              >
                <FiFolder size={18} />
              </button>
              
              <button
                onClick={handleSave}
                disabled={isSaving}
                className={clsx(
                  "p-2 rounded-lg transition-colors disabled:opacity-50",
                  "hover:bg-gray-100 dark:hover:bg-gray-700",
                  isDark ? "text-gray-400 hover:text-gray-200" : "text-gray-600 hover:text-gray-900"
                )}
                title="Save Workflow (Ctrl+S)"
                aria-label="Save workflow"
                aria-busy={isSaving}
              >
                {isSaving ? (
                  <div className={clsx(
                    "animate-spin rounded-full h-4 w-4 border-b-2",
                    isDark ? "border-gray-200" : "border-gray-900"
                  )}></div>
                ) : (
                  <FiSave size={18} />
                )}
              </button>
              
              <button
                onClick={handleValidate}
                disabled={!workflowId || isValidating}
                className={clsx(
                  "p-2 rounded-lg transition-colors disabled:opacity-50",
                  "hover:bg-gray-100 dark:hover:bg-gray-700",
                  isDark ? "text-gray-400 hover:text-gray-200" : "text-gray-600 hover:text-gray-900"
                )}
                title="Validate Workflow (Ctrl+Enter)"
                aria-label="Validate workflow"
                aria-busy={isValidating}
                aria-disabled={!workflowId}
              >
                {isValidating ? (
                  <div className={clsx(
                    "animate-spin rounded-full h-4 w-4 border-b-2",
                    isDark ? "border-gray-200" : "border-gray-900"
                  )}></div>
                ) : (
                  <FiCheck size={18} />
                )}
              </button>
              
              <button
                onClick={handleTest}
                disabled={!workflowId}
                className={clsx(
                  "p-2 rounded-lg transition-colors disabled:opacity-50",
                  "hover:bg-gray-100 dark:hover:bg-gray-700",
                  isDark ? "text-gray-400 hover:text-gray-200" : "text-gray-600 hover:text-gray-900"
                )}
                title="Test Workflow (F5)"
                aria-label="Test workflow"
                aria-disabled={!workflowId}
              >
                <FiPlay size={18} />
              </button>
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            {/* Validation Summary */}
            <ValidationSummary
              errorCount={validationErrors.length}
              warningCount={validationWarnings.length}
              onClick={() => setShowValidationPanel(true)}
            />
            
            <button
              onClick={() => setShowAgentModal(true)}
              disabled={!workflowId || isGenerating}
              className={clsx(
                "flex items-center space-x-2 px-4 py-2 rounded-lg font-medium",
                "transition-all hover:scale-105 focus:scale-105 disabled:opacity-50",
                "bg-brand-600 text-white hover:bg-brand-700"
              )}
              aria-label="Generate agent from workflow"
              aria-disabled={!workflowId || isGenerating}
            >
              <FiPackage size={18} />
              <span>Generate Agent</span>
            </button>
          </div>
        </div>
        
        <input
          type="text"
          value={workflowDescription}
          onChange={(e) => setWorkflowInfo(workflowName, e.target.value)}
          className={clsx(
            "mt-2 w-full text-sm bg-transparent border-none rounded px-2 py-1",
            "focus:outline-none focus:ring-2 focus:ring-brand-500",
            isDark ? "text-gray-400 placeholder-gray-600" : "text-gray-600 placeholder-gray-400"
          )}
          placeholder="Workflow description..."
          aria-label="Workflow description"
        />
      </div>
      
      {/* Agent Generation Modal */}
      {showAgentModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-96">
            <h3 className="text-lg font-semibold mb-4">Generate Agent</h3>
            
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setIsGenerating(true);
                
                const formData = new FormData(e.currentTarget);
                const config: AgentConfig = {
                  agent_name: formData.get('agent_name') as string,
                  version: formData.get('version') as string,
                  description: formData.get('description') as string,
                };
                
                try {
                  const result = await agentApi.generateAgent(workflowId!, config);
                  if (result.success) {
                    toast.success('Agent generated successfully!');
                    
                    // Download the agent
                    const downloadUrl = agentApi.downloadAgent(workflowId!);
                    window.open(downloadUrl, '_blank');
                    
                    setShowAgentModal(false);
                  }
                } catch (error) {
                  toast.error('Failed to generate agent');
                } finally {
                  setIsGenerating(false);
                }
              }}
            >
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Agent Name
                  </label>
                  <input
                    name="agent_name"
                    type="text"
                    required
                    defaultValue={workflowName}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Version
                  </label>
                  <input
                    name="version"
                    type="text"
                    required
                    defaultValue="1.0.0"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Description
                  </label>
                  <textarea
                    name="description"
                    rows={3}
                    defaultValue={workflowDescription}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
              
              <div className="flex justify-end space-x-2 mt-6">
                <button
                  type="button"
                  onClick={() => setShowAgentModal(false)}
                  className="px-4 py-2 text-gray-700 bg-gray-200 rounded hover:bg-gray-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isGenerating}
                  className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
                >
                  {isGenerating ? 'Generating...' : 'Generate'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      
      {/* Workflow Browser Modal */}
      <WorkflowBrowser 
        isOpen={showWorkflowBrowser}
        onClose={() => setShowWorkflowBrowser(false)}
      />
      
      {/* Validation Panel */}
      <ValidationPanel
        errors={validationErrors}
        warnings={validationWarnings}
        isOpen={showValidationPanel}
        onClose={() => setShowValidationPanel(false)}
      />
    </>
  );
};

export default Toolbar;