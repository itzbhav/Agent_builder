import axios from 'axios';
import { NodeDefinition, Workflow, AgentConfig } from '../types';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const nodeApi = {
  getAllNodes: async () => {
    const response = await api.get('/nodes');
    return response.data;
  },
  
  getNodeDefinition: async (nodeType: string): Promise<NodeDefinition> => {
    const response = await api.get(`/nodes/${nodeType}`);
    return response.data;
  },
  
  validateNodeConfig: async (nodeId: string, nodeType: string, config: Record<string, any>) => {
    const response = await api.post('/nodes/validate-config', {
      node_id: nodeId,
      node_type: nodeType,
      config
    });
    return response.data;
  },
};

export const workflowApi = {
  listWorkflows: async () => {
    const response = await api.get('/workflows');
    return response.data;
  },
  
  getWorkflow: async (id: string): Promise<Workflow> => {
    const response = await api.get(`/workflows/${id}`);
    return response.data;
  },
  
  createWorkflow: async (workflow: Omit<Workflow, 'id' | 'created_at' | 'updated_at'>) => {
    const response = await api.post('/workflows', workflow);
    return response.data;
  },
  
  updateWorkflow: async (id: string, workflow: Partial<Workflow>) => {
    const response = await api.put(`/workflows/${id}`, workflow);
    return response.data;
  },
  
  deleteWorkflow: async (id: string) => {
    const response = await api.delete(`/workflows/${id}`);
    return response.data;
  },
  
  validateWorkflow: async (id: string) => {
    const response = await api.post(`/workflows/${id}/validate`);
    return response.data;
  },
  
  executeWorkflow: async (id: string, triggerData?: any) => {
    const response = await api.post(`/workflows/${id}/execute`, {
      workflow_id: id,
      trigger_data: triggerData,
      test_mode: true,
    });
    return response.data;
  },
  
  validateWorkflowDirect: async (nodes: any[], edges: any[], context?: any) => {
    const response = await api.post('/workflows/validate-direct', {
      nodes,
      edges,
      context: context || {}
    });
    return response.data;
  },
};

export const connectionApi = {
  checkCompatibility: async (
    sourceType: string, 
    targetType: string, 
    sourceHandle?: string, 
    targetHandle?: string, 
    sourceNodeName?: string, 
    targetNodeName?: string,
    sourceConfig?: Record<string, any>,
    targetConfig?: Record<string, any>
  ) => {
    const response = await api.post('/connections/check-compatibility', {
      source_type: sourceType,
      target_type: targetType,
      source_handle: sourceHandle || 'default',
      target_handle: targetHandle || 'default',
      source_name: sourceNodeName || '',
      target_name: targetNodeName || '',
      source_config: sourceConfig || {},
      target_config: targetConfig || {}
    });
    return response.data;
  },
};

export const agentApi = {
  generateAgent: async (workflowId: string, config: AgentConfig) => {
    const response = await api.post('/agents/generate', {
      workflow_id: workflowId,
      agent_config: config,
    });
    return response.data;
  },
  
  downloadAgent: (workflowId: string) => {
    return `${API_BASE}/agents/${workflowId}/download`;
  },
};