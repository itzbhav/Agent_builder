export interface NodePort {
  id: string;
  name: string;
  type: string;
  required?: boolean;
  multiple?: boolean;
  description?: string;
}

export interface NodeConfig {
  schema: Record<string, any>;
  defaults?: Record<string, any>;
  examples?: Array<Record<string, any>>;
}

export interface NodeDefinition {
  id: string;
  name: string;
  category: string;
  description: string;
  icon: string;
  inputs: NodePort[];
  outputs: NodePort[];
  config: NodeConfig;
  // Legacy compatibility - some code might still reference this
  config_schema?: {
    properties: Record<string, any>;
  };
}

export interface WorkflowNode {
  id: string;
  type: string;
  position: { x: number; y: number };
  data: {
    label: string;
    config: Record<string, any>;
  };
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string;
  targetHandle?: string;
  label?: string;
}

export interface Workflow {
  id: string;
  name: string;
  description: string;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  variables?: Record<string, any>;
  config?: Record<string, any>;
  created_at?: string;
  updated_at?: string;
}

export interface AgentConfig {
  agent_id?: string;
  agent_name: string;
  version?: string;
  description?: string;
  intent_extraction?: 'pattern' | 'llm';
  enable_discovery?: boolean;
  enable_health?: boolean;
}