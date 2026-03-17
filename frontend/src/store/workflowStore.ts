import { create } from 'zustand';
import { NodeDefinition, WorkflowNode, WorkflowEdge } from '../types';
import { nodeApi, workflowApi } from '../services/api';
import { ValidationResult, ValidationError, convertDynamicValidationResponse } from '../utils/workflowValidator';

interface WorkflowStore {
  // Node definitions from backend
  nodeDefinitions: Record<string, NodeDefinition>;
  nodeCategories: Record<string, NodeDefinition[]>;
  
  // Validation management
  validationTimeout: number | null;
  debouncedValidateWorkflow: (forceDetailed?: boolean) => void;
  
  // Current workflow
  workflowId: string | null;
  workflowName: string;
  workflowDescription: string;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  variables: Record<string, any>;
  
  // UI state
  selectedNode: string | null;
  isLoading: boolean;
  error: string | null;
  
  // Validation state
  validationResult: ValidationResult | null;
  validationErrors: ValidationError[];
  validationWarnings: ValidationError[];
  nodeErrors: Record<string, ValidationError[]>;
  edgeErrors: Record<string, ValidationError[]>;
  
  // Computed properties
  currentWorkflowId: string | null;
  
  // Actions
  loadNodeDefinitions: () => Promise<void>;
  refreshNodeDefinitionsSilently: () => Promise<void>;
  addNode: (node: WorkflowNode) => void;
  updateNode: (nodeId: string, updates: Partial<WorkflowNode>) => void;
  deleteNode: (nodeId: string) => void;
  addEdge: (edge: WorkflowEdge) => void;
  deleteEdge: (edgeId: string) => void;
  setSelectedNode: (nodeId: string | null) => void;
  updateNodeConfig: (nodeId: string, config: Record<string, any>) => void;
  setWorkflowInfo: (name: string, description: string) => void;
  setWorkflowId: (id: string | null) => void;
  clearWorkflow: () => void;
  loadWorkflow: (workflow: any) => void;
  
  // Validation actions - updated to async unified validation
  validateWorkflow: (useBackend?: boolean) => Promise<void>;
  validateNode: (nodeId: string) => Promise<ValidationError[]>;
  validateEdge: (edgeId: string) => Promise<ValidationError[]>;
}

export const useWorkflowStore = create<WorkflowStore>((set, get) => ({
  // Initial state
  nodeDefinitions: {},
  nodeCategories: {},
  validationTimeout: null,
  workflowId: null,
  workflowName: 'New Workflow',
  workflowDescription: '',
  nodes: [],
  edges: [],
  variables: {},
  selectedNode: null,
  isLoading: false,
  error: null,
  validationResult: null,
  validationErrors: [],
  validationWarnings: [],
  nodeErrors: {},
  edgeErrors: {},
  currentWorkflowId: null,
  
  // Load node definitions from backend
  loadNodeDefinitions: async () => {
    set({ isLoading: true, error: null });
    try {
      const response = await nodeApi.getAllNodes();
      const definitions: Record<string, NodeDefinition> = {};
      
      // Flatten categories into definitions map
      Object.entries(response.categories).forEach(([category, nodes]) => {
        (nodes as NodeDefinition[]).forEach(node => {
          // Dynamically enhance integration nodes with integration_config_name field
          if (node.category === 'integration') {
            // Ensure the schema has properties
            if (!node.config.schema.properties) {
              node.config.schema.properties = {};
            }
            
            // Add integration_config_name field if it doesn't exist
            if (!node.config.schema.properties.integration_config_name) {
              node.config.schema.properties.integration_config_name = {
                type: "string",
                title: "Configuration",
                description: "Select a saved configuration or use manual setup",
                enum: [],
                enumTitles: [],
                default: "__auto__"
              };
            }
          }
          
          definitions[node.id] = node;
        });
      });
      
      set({ 
        nodeDefinitions: definitions,
        nodeCategories: response.categories,
        isLoading: false 
      });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to load nodes',
        isLoading: false 
      });
    }
  },

  // ADDED: Silent refresh that updates dropdown options without UI disruption
  refreshNodeDefinitionsSilently: async () => {
    console.log('🔄 [STORE] Starting silent node definitions refresh...');
    try {
      const response = await nodeApi.getAllNodes();
      const currentDefinitions = get().nodeDefinitions;
      const updatedDefinitions: Record<string, NodeDefinition> = { ...currentDefinitions };
      
      // Only update node definitions that have LLM-related dropdown fields
      Object.entries(response.categories).forEach(([category, nodes]) => {
        (nodes as NodeDefinition[]).forEach(node => {
          // Only update nodes that have LLM configuration fields
          const hasLLMFields = node.config?.schema?.properties && (
            'llm_provider' in node.config.schema.properties ||
            'llm_configuration' in node.config.schema.properties ||
            'llm_provider_type' in node.config.schema.properties
          );
          
          if (hasLLMFields) {
            console.log(`🔄 [STORE] Silently updating ${node.id} node definition (has LLM fields)`);
            updatedDefinitions[node.id] = node;
          }
        });
      });
      
      // Update only the nodeDefinitions without triggering loading states
      set({ nodeDefinitions: updatedDefinitions });
      console.log('🔄 [STORE] Silent node definitions refresh complete');
      
    } catch (error) {
      console.error('🔄 [STORE] Silent refresh failed:', error);
      // Fallback to full refresh if silent update fails
      get().loadNodeDefinitions();
    }
  },
  
  // Node management
  addNode: (node) => {
    set((state) => {
      // Ensure node ID is unique by adding suffix if needed
      let uniqueId = node.id;
      let counter = 1;
      
      while (state.nodes.some(existingNode => existingNode.id === uniqueId)) {
        uniqueId = `${node.id}_${counter}`;
        counter++;
      }
      
      const nodeWithUniqueId = { ...node, id: uniqueId };
      
      return {
        nodes: [...state.nodes, nodeWithUniqueId]
      };
    });
    
    // Trigger validation after adding node (debounced to prevent loops)
    get().debouncedValidateWorkflow(); // Use debounced validation
  },
  
  updateNode: (nodeId, updates) => {
    console.log('📝 [STORE] updateNode called:', nodeId, updates, 'from:', new Error().stack?.split('\n')[2]?.trim());
    set((state) => ({
      nodes: state.nodes.map(node => 
        node.id === nodeId ? { ...node, ...updates } : node
      )
    }));
    
    // Trigger validation after updating node (debounced to prevent loops)
    console.log('📝 [STORE] updateNode triggering validation');
    get().debouncedValidateWorkflow(); // Use debounced validation
  },

  
  deleteNode: (nodeId) => {
    set((state) => {
      // Clean up validation errors for the deleted node
      const { [nodeId]: deletedNodeErrors, ...remainingNodeErrors } = state.nodeErrors;
      
      // Also clean up edge errors for edges connected to this node
      const edgeErrorsToRemove = Object.keys(state.edgeErrors).filter(edgeId => {
        const edge = state.edges.find(e => e.id === edgeId);
        return edge && (edge.source === nodeId || edge.target === nodeId);
      });
      
      const cleanedEdgeErrors = { ...state.edgeErrors };
      edgeErrorsToRemove.forEach(edgeId => {
        delete cleanedEdgeErrors[edgeId];
      });
      
      return {
        nodes: state.nodes.filter(node => node.id !== nodeId),
        edges: state.edges.filter(edge => 
          edge.source !== nodeId && edge.target !== nodeId
        ),
        selectedNode: state.selectedNode === nodeId ? null : state.selectedNode,
        nodeErrors: remainingNodeErrors,
        edgeErrors: cleanedEdgeErrors,
        validationErrors: state.validationErrors.filter(error => error.nodeId !== nodeId),
        validationWarnings: state.validationWarnings.filter(warning => warning.nodeId !== nodeId)
      };
    });
    
    // Trigger validation after deleting node (debounced to prevent loops)
    get().debouncedValidateWorkflow(); // Use debounced validation
  },
  
  // Edge management
  addEdge: (edge) => {
    set((state) => ({ 
      edges: [...state.edges, edge] 
    }));
    
    // Trigger validation after adding edge (debounced to prevent loops)
    get().debouncedValidateWorkflow(); // Use debounced validation
  },
  
  deleteEdge: (edgeId) => {
    set((state) => ({
      edges: state.edges.filter(edge => edge.id !== edgeId)
    }));
    
    // Trigger validation after deleting edge (debounced to prevent loops)
    get().debouncedValidateWorkflow(); // Use debounced validation
  },
  
  // Selection (without validation to prevent loops when clicking nodes)
  setSelectedNode: (nodeId) => {
    console.log('🎯 [STORE] setSelectedNode called:', nodeId, 'from:', new Error().stack?.split('\n')[2]?.trim());
    set({ selectedNode: nodeId });
  },
  
  // FIXED: Node configuration with proper change detection
  updateNodeConfig: (nodeId, config) => {
    const state = get();
    const existingNode = state.nodes.find(n => n.id === nodeId);
    
    if (!existingNode) {
      console.log('⚠️ [STORE] updateNodeConfig: node not found:', nodeId);
      return;
    }
    
    // Deep equality check to prevent unnecessary updates
    const existingConfig = existingNode.data.config || {};
    if (JSON.stringify(existingConfig) === JSON.stringify(config)) {
      console.log('⚙️ [STORE] Config unchanged for', nodeId, '- skipping update');
      return;
    }
    
    console.log('⚙️ [STORE] Config actually changed for', nodeId, '- updating');
    set((state) => ({
      nodes: state.nodes.map(node => 
        node.id === nodeId 
          ? { ...node, data: { ...node.data, config } }
          : node
      )
    }));
    
    // Only validate for user config changes, not discovery/system updates
    const isSystemUpdate = config.discovered_integrations || config.available_tools;
    if (!isSystemUpdate) {
      console.log('⚙️ [STORE] User config change - triggering validation');
      get().debouncedValidateWorkflow(false);
    } else {
      console.log('⚙️ [STORE] System update - skipping validation');
    }
  },
  
  // Workflow info
  setWorkflowInfo: (name, description) => set({ 
    workflowName: name, 
    workflowDescription: description 
  }),
  
  setWorkflowId: (id) => set({
    workflowId: id,
    currentWorkflowId: id,
  }),
  
  // Clear workflow
  clearWorkflow: () => set({
    workflowId: null,
    currentWorkflowId: null,
    workflowName: 'New Workflow',
    workflowDescription: '',
    nodes: [],
    edges: [],
    variables: {},
    selectedNode: null,
  }),
  
  // Load workflow
  loadWorkflow: (workflow) => {
    const { nodeDefinitions } = get();
    
    const nodes = workflow.nodes.map((node: any) => {
      const nodeDefinition = nodeDefinitions[node.type];
      return {
        id: node.id,
        type: node.type,
        position: node.position,
        data: {
          label: node.data?.label || nodeDefinition?.name || node.type,
          config: node.data?.config || {},
        },
      };
    });
    
    const edges = workflow.edges.map((edge: any, index: number) => ({
      id: `edge-${edge.source}-${edge.target}-${edge.sourceHandle || 'default'}-${edge.targetHandle || 'default'}-${index}`,
      source: edge.source,
      target: edge.target,
      sourceHandle: edge.sourceHandle,
      targetHandle: edge.targetHandle,
    }));
    
    set({
      workflowId: workflow.id,
      currentWorkflowId: workflow.id,
      workflowName: workflow.name,
      workflowDescription: workflow.description,
      nodes,
      edges,
      variables: workflow.variables || {},
      selectedNode: null,
    });

    // Validate the loaded workflow using comprehensive analysis (debounced to prevent loops)
    get().debouncedValidateWorkflow(); // Use debounced validation
  },

  // Debounced validation to prevent infinite loops
  debouncedValidateWorkflow: (forceDetailed = false) => {
    const state = get();
    console.log('⏱️ [STORE] debouncedValidateWorkflow called, forceDetailed:', forceDetailed, 'from:', new Error().stack?.split('\n')[2]?.trim());
    
    // Clear existing timeout
    if (state.validationTimeout) {
      console.log('⏱️ [STORE] Clearing existing validation timeout');
      clearTimeout(state.validationTimeout);
    }
    
    // Set new timeout for validation
    const timeoutId = setTimeout(async () => {
      console.log('⏱️ [STORE] Executing debounced validation');
      await get().validateWorkflow(forceDetailed);
      console.log('⏱️ [STORE] Validation complete, clearing timeout');
      set({ validationTimeout: null });
    }, 300); // 300ms debounce
    
    console.log('⏱️ [STORE] Setting validation timeout:', timeoutId);
    set({ validationTimeout: timeoutId as any }); // Cast to fix TypeScript timeout type
  },

  // Validation actions
  validateWorkflow: async (forceDetailed = false) => {
    const state = get();
    const { nodes, edges, currentWorkflowId, selectedNode } = state;
    
    try {
      // Always use unified backend validation - single source of truth
      const validationContext = {
        validation_trigger: forceDetailed ? 'manual' : 'auto',
        workflow_id: currentWorkflowId,
        is_saved: currentWorkflowId !== null,
        show_all_details: forceDetailed,
        node_count: nodes.length,
        edge_count: edges.length,
        user_focus: selectedNode  // Use captured value instead of get() call
      };
      
      // Always use current frontend state for validation (not saved file)
      // This ensures that real-time config changes are validated immediately
      const backendResult = await workflowApi.validateWorkflowDirect(nodes, edges, validationContext);
      
      // Process unified validation response - use complete backend result
      const result = convertDynamicValidationResponse(backendResult);
      
      // Add confidence summary
      if (backendResult.confidence_summary) {
        result.confidence_summary = backendResult.confidence_summary;
      }
      
      // Debug logging to track validation updates
      console.log('🔍 Validation result:', {
        isValid: result.isValid,
        errorCount: result.errors.length,
        warningCount: result.warnings.length,
        nodeErrorKeys: Object.keys(result.nodeErrors),
        nodeErrorCounts: Object.entries(result.nodeErrors).map(([nodeId, errors]) => 
          `${nodeId}: ${errors.length} errors`
        )
      });
      
      set({
        validationResult: result,
        validationErrors: result.errors,
        validationWarnings: result.warnings,
        nodeErrors: result.nodeErrors,
        edgeErrors: result.edgeErrors,
      });
      
    } catch (error) {
      console.warn('Unified validation failed:', error);
      
      // Minimal fallback
      const fallbackResult = {
        isValid: nodes.length > 0,
        errors: nodes.length === 0 ? [{
          id: 'empty-workflow',
          type: 'workflow' as const,
          severity: 'info' as const,
          message: '🚀 Start by dragging nodes from the palette',
          title: 'Ready to Build',
          explanation: 'Your canvas is ready for creating workflows!'
        }] : [],
        warnings: [],
        nodeErrors: {},
        edgeErrors: {},
        confidence_summary: {
          primary_message: nodes.length > 0 ? '🔧 Validation system loading...' : '🚀 Ready to start!',
          status_badge: nodes.length > 0 ? '⚙️ Building' : '🆕 Empty'
        }
      };
      
      set({
        validationResult: fallbackResult,
        validationErrors: fallbackResult.errors,
        validationWarnings: fallbackResult.warnings,
        nodeErrors: fallbackResult.nodeErrors,
        edgeErrors: fallbackResult.edgeErrors,
      });
    }
  },

  validateNode: async (nodeId: string) => {
    const { nodes } = get();
    const node = nodes.find(n => n.id === nodeId);
    if (!node) return [];
    
    try {
      // Use unified backend validation for single node
      const response = await fetch('/api/nodes/validate-config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          node_id: nodeId,
          node_type: node.type,
          config: node.data?.config || {}
        })
      });
      
      if (response.ok) {
        const result = await response.json();
        const errors = result.structured_errors || [];
        
        // Update node errors in state
        set((state) => ({
          nodeErrors: {
            ...state.nodeErrors,
            [nodeId]: errors
          }
        }));
        
        return errors;
      }
    } catch (error) {
      console.warn('Node validation failed:', error);
    }
    
    return [];
  },

  validateEdge: async (edgeId: string) => {
    // Edge validation is now handled by workflow validation
    // Individual edge validation is redundant with unified system
    return [];
  },
}));