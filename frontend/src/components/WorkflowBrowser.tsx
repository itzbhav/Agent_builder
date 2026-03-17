import React, { useState, useEffect } from 'react';
import { useWorkflowStore } from '../store/workflowStore';
import { workflowApi } from '../services/api';
import { Workflow } from '../types';
import toast from 'react-hot-toast';
import { 
  FiX, 
  FiFolder, 
  FiTrash2, 
  FiCalendar, 
  FiUser,
  FiSearch,
  FiRefreshCw
} from 'react-icons/fi';
import { ConfirmationModal } from './ConfirmationModal';

interface WorkflowBrowserProps {
  isOpen: boolean;
  onClose: () => void;
}

const WorkflowBrowser: React.FC<WorkflowBrowserProps> = ({ isOpen, onClose }) => {
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [filteredWorkflows, setFilteredWorkflows] = useState<Workflow[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [confirmDelete, setConfirmDelete] = useState<{ workflow: Workflow; show: boolean }>({ workflow: {} as Workflow, show: false });
  
  const { loadWorkflow: loadWorkflowToStore } = useWorkflowStore();
  
  useEffect(() => {
    if (isOpen) {
      loadWorkflows();
    }
  }, [isOpen]);
  
  useEffect(() => {
    if (searchTerm) {
      const filtered = workflows.filter(workflow => 
        workflow.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        workflow.description.toLowerCase().includes(searchTerm.toLowerCase())
      );
      setFilteredWorkflows(filtered);
    } else {
      setFilteredWorkflows(workflows);
    }
  }, [workflows, searchTerm]);
  
  const loadWorkflows = async () => {
    setIsLoading(true);
    try {
      const data = await workflowApi.listWorkflows();
      setWorkflows(data.workflows || []);
    } catch (error) {
      toast.error('Failed to load workflows');
      console.error(error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const loadWorkflow = async (workflow: Workflow) => {
    try {
      // Fetch the full workflow details from the API
      const fullWorkflow = await workflowApi.getWorkflow(workflow.id);
      loadWorkflowToStore(fullWorkflow);
      toast.success(`Loaded workflow: ${workflow.name}`);
      onClose();
    } catch (error) {
      toast.error('Failed to load workflow');
      console.error('Error loading workflow:', error);
    }
  };
  
  const deleteWorkflow = async (workflow: Workflow, e: React.MouseEvent) => {
    e.stopPropagation();
    setConfirmDelete({ workflow, show: true });
  };

  const handleConfirmDelete = async () => {
    try {
      await workflowApi.deleteWorkflow(confirmDelete.workflow.id);
      toast.success('Workflow deleted');
      loadWorkflows();
    } catch (error) {
      toast.error('Failed to delete workflow');
      console.error(error);
    } finally {
      setConfirmDelete({ workflow: {} as Workflow, show: false });
    }
  };

  const handleCancelDelete = () => {
    setConfirmDelete({ workflow: {} as Workflow, show: false });
  };
  
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };
  
  if (!isOpen) {
    return null;
  }
  
  return (
    <div 
      className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in"
      onClick={(e) => {
        if (e.target === e.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-4/5 max-w-4xl h-4/5 max-h-[600px] flex flex-col animate-scale-in">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-border bg-background-elevated">
          <div className="flex items-center space-x-2">
            <FiFolder size={20} className="text-brand-500" />
            <h2 className="text-lg font-semibold text-foreground">Workflow Browser</h2>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={loadWorkflows}
              disabled={isLoading}
              className="p-2 text-foreground-secondary hover:text-foreground hover:bg-background-secondary rounded-md disabled:opacity-50 transition-colors"
              title="Refresh"
            >
              <FiRefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
            </button>
            <button
              onClick={onClose}
              className="p-2 text-foreground-secondary hover:text-foreground hover:bg-background-secondary rounded-md transition-colors"
            >
              <FiX size={20} />
            </button>
          </div>
        </div>
        
        {/* Search Bar */}
        <div className="p-4 border-b border-border bg-background">
          <div className="relative">
            <FiSearch className="absolute left-3 top-1/2 transform -translate-y-1/2 text-foreground-muted" size={16} />
            <input
              type="text"
              placeholder="Search workflows..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground placeholder:text-foreground-muted"
            />
          </div>
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 bg-background">
          {isLoading ? (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin rounded-full h-8 w-8 border-2 border-brand-200 border-t-brand-600"></div>
            </div>
          ) : filteredWorkflows.length === 0 ? (
            <div className="text-center text-foreground-secondary py-8">
              <FiFolder size={48} className="mx-auto mb-4 text-foreground-muted" />
              <p className="text-lg mb-2 text-foreground">
                {workflows.length === 0 ? 'No workflows found' : 'No matching workflows'}
              </p>
              <p className="text-sm">
                {workflows.length === 0 
                  ? 'Create your first workflow to get started'
                  : 'Try adjusting your search terms'
                }
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredWorkflows.map((workflow) => (
                <div
                  key={workflow.id}
                  className="bg-background-elevated border border-border rounded-lg p-4 hover:border-brand-300 hover:shadow-lg transition-all cursor-pointer group hover:-translate-y-0.5"
                  onClick={() => loadWorkflow(workflow)}
                >
                  <div className="flex items-start justify-between mb-2">
                    <h3 className="font-semibold text-foreground truncate flex-1 mr-2">
                      {workflow.name}
                    </h3>
                    <button
                      onClick={(e) => deleteWorkflow(workflow, e)}
                      className="opacity-0 group-hover:opacity-100 text-foreground-muted hover:text-error-600 dark:hover:text-error-400 transition-all p-1 rounded"
                      title="Delete workflow"
                    >
                      <FiTrash2 size={14} />
                    </button>
                  </div>
                  
                  <p className="text-sm text-foreground-secondary mb-3 line-clamp-2">
                    {workflow.description || 'No description'}
                  </p>
                  
                  <div className="flex items-center justify-between text-xs text-foreground-muted">
                    <div className="flex items-center space-x-1">
                      <FiCalendar size={12} />
                      <span>{formatDate(workflow.updated_at || workflow.created_at || '')}</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <span>{workflow.nodes?.length || 0} nodes</span>
                      <span>•</span>
                      <span>{workflow.edges?.length || 0} edges</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      
      {/* Confirmation Modal */}
      <ConfirmationModal
        isOpen={confirmDelete.show}
        title="Delete Workflow"
        message={`Are you sure you want to delete "${confirmDelete.workflow.name}"? This action cannot be undone.`}
        confirmLabel="Delete"
        cancelLabel="Cancel"
        confirmVariant="danger"
        onConfirm={handleConfirmDelete}
        onCancel={handleCancelDelete}
      />
    </div>
  );
};

export default WorkflowBrowser;