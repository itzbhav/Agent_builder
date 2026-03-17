import { NodeDefinition, WorkflowNode, WorkflowEdge } from '../types';

export interface ValidationError {
  id: string;
  type: 'node' | 'edge' | 'config' | 'structure' | 'workflow';
  severity: 'error' | 'warning' | 'info' | 'suggestion';
  message: string;
  details?: string;
  nodeId?: string;
  edgeId?: string;
  field?: string;
  // Enhanced fields from dynamic validator
  title?: string;
  explanation?: string;
  suggestions?: string[];
  examples?: string[];
  learn_more?: string;
  auto_fix_available?: boolean;
  related_nodes?: string[];
}

export interface ValidationResult {
  isValid: boolean;
  errors: ValidationError[];
  warnings: ValidationError[];
  nodeErrors: Record<string, ValidationError[]>;
  edgeErrors: Record<string, ValidationError[]>;
  confidence_summary?: {
    primary_message: string;
    secondary_guidance?: string[];
    status_badge: string;
    confidence_score?: number;
    encouragement_level?: string;
    show_details_suggestion?: boolean;
    celebration_worthy?: boolean;
  };
}

// Helper function to convert dynamic validator response to frontend format
export function convertDynamicValidationResponse(backendResponse: any): ValidationResult {
  // Handle multiple backend response formats: structured_errors, validation_details.issues, or direct issues
  const issuesArray = backendResponse.structured_errors || 
                     backendResponse.validation_details?.issues || 
                     backendResponse.issues || [];
  const allIssues: ValidationError[] = issuesArray.map((issue: any) => ({
    id: issue.id,
    type: issue.type,
    severity: issue.severity,
    message: issue.message,
    details: issue.explanation,
    nodeId: issue.node_id,
    edgeId: issue.edge_id,
    field: issue.field,
    title: issue.title,
    explanation: issue.explanation,
    suggestions: issue.suggestions,
    examples: issue.examples,
    learn_more: issue.learn_more,
    auto_fix_available: issue.auto_fix_available,
    related_nodes: issue.related_nodes,
  }));
  
  const errors = allIssues.filter(issue => issue.severity === 'error');
  const warnings = allIssues.filter(issue => issue.severity === 'warning' || issue.severity === 'suggestion');
  
  const nodeErrors: Record<string, ValidationError[]> = {};
  const edgeErrors: Record<string, ValidationError[]> = {};
  
  // Group errors by node/edge
  allIssues.forEach(issue => {
    if (issue.nodeId) {
      if (!nodeErrors[issue.nodeId]) nodeErrors[issue.nodeId] = [];
      nodeErrors[issue.nodeId].push(issue);
    }
    if (issue.edgeId) {
      if (!edgeErrors[issue.edgeId]) edgeErrors[issue.edgeId] = [];
      edgeErrors[issue.edgeId].push(issue);
    }
  });

  return {
    isValid: backendResponse.is_valid || backendResponse.validation_details?.is_valid || false,
    errors,
    warnings,
    nodeErrors,
    edgeErrors
  };
}

export class WorkflowValidator {
  private nodeDefinitions: Record<string, NodeDefinition>;
  
  constructor(nodeDefinitions: Record<string, NodeDefinition>) {
    this.nodeDefinitions = nodeDefinitions;
  }

  validateWorkflow(nodes: WorkflowNode[], edges: WorkflowEdge[]): ValidationResult {
    const errors: ValidationError[] = [];
    const warnings: ValidationError[] = [];
    const nodeErrors: Record<string, ValidationError[]> = {};
    const edgeErrors: Record<string, ValidationError[]> = {};

    // Validate each node
    nodes.forEach(node => {
      const nodeValidationErrors = this.validateNode(node);
      if (nodeValidationErrors.length > 0) {
        nodeErrors[node.id] = nodeValidationErrors;
        errors.push(...nodeValidationErrors.filter(e => e.severity === 'error'));
        warnings.push(...nodeValidationErrors.filter(e => e.severity === 'warning'));
      }
    });

    // Validate each edge
    edges.forEach(edge => {
      const edgeValidationErrors = this.validateEdge(edge, nodes);
      if (edgeValidationErrors.length > 0) {
        edgeErrors[edge.id] = edgeValidationErrors;
        errors.push(...edgeValidationErrors.filter(e => e.severity === 'error'));
        warnings.push(...edgeValidationErrors.filter(e => e.severity === 'warning'));
      }
    });

    // Validate workflow structure
    const structureErrors = this.validateWorkflowStructure(nodes, edges);
    errors.push(...structureErrors.filter(e => e.severity === 'error'));
    warnings.push(...structureErrors.filter(e => e.severity === 'warning'));

    return {
      isValid: errors.length === 0,
      errors,
      warnings,
      nodeErrors,
      edgeErrors
    };
  }

  validateNode(node: WorkflowNode): ValidationError[] {
    const errors: ValidationError[] = [];
    const nodeDefinition = this.nodeDefinitions[node.type];

    if (!nodeDefinition) {
      errors.push({
        id: `node-${node.id}-missing-definition`,
        type: 'node',
        severity: 'error',
        message: `Unknown node type: ${node.type}`,
        nodeId: node.id
      });
      return errors;
    }

    // Validate required configuration fields
    const config = node.data?.config || {};
    const configSchema = nodeDefinition.config?.schema;

    if (configSchema?.properties) {
      Object.entries(configSchema.properties).forEach(([fieldName, fieldSchema]: [string, any]) => {
        const value = config[fieldName];
        const fieldErrors = this.validateField(fieldName, value, fieldSchema, node.id);
        errors.push(...fieldErrors);
      });
    }

    // Validate integration node credentials
    if (nodeDefinition.category === 'integration') {
      const credentialErrors = this.validateIntegrationCredentials(node, nodeDefinition);
      errors.push(...credentialErrors);
    }

    // Validate trigger nodes (should be at workflow start)
    if (nodeDefinition.category === 'trigger') {
      const triggerErrors = this.validateTriggerNode(node);
      errors.push(...triggerErrors);
    }

    // Validate output nodes (should be at workflow end)
    if (nodeDefinition.category === 'output') {
      const outputErrors = this.validateOutputNode(node);
      errors.push(...outputErrors);
    }

    return errors;
  }

  validateField(fieldName: string, value: any, fieldSchema: any, nodeId: string): ValidationError[] {
    const errors: ValidationError[] = [];

    // Check required fields
    if (fieldSchema.required && (value === undefined || value === null || value === '')) {
      errors.push({
        id: `field-${nodeId}-${fieldName}-required`,
        type: 'config',
        severity: 'error',
        message: `${fieldSchema.title || fieldName} is required`,
        details: fieldSchema.description,
        nodeId,
        field: fieldName
      });
    }

    // Type validation
    if (value !== undefined && value !== null && value !== '') {
      const typeError = this.validateFieldType(fieldName, value, fieldSchema, nodeId);
      if (typeError) {
        errors.push(typeError);
      }
    }

    // Format validation
    if (value && fieldSchema.format) {
      const formatError = this.validateFieldFormat(fieldName, value, fieldSchema, nodeId);
      if (formatError) {
        errors.push(formatError);
      }
    }

    // Range validation
    if (typeof value === 'number' && fieldSchema.type === 'number') {
      if (fieldSchema.minimum !== undefined && value < fieldSchema.minimum) {
        errors.push({
          id: `field-${nodeId}-${fieldName}-min`,
          type: 'config',
          severity: 'error',
          message: `${fieldSchema.title || fieldName} must be at least ${fieldSchema.minimum}`,
          nodeId,
          field: fieldName
        });
      }
      if (fieldSchema.maximum !== undefined && value > fieldSchema.maximum) {
        errors.push({
          id: `field-${nodeId}-${fieldName}-max`,
          type: 'config',
          severity: 'error',
          message: `${fieldSchema.title || fieldName} must be at most ${fieldSchema.maximum}`,
          nodeId,
          field: fieldName
        });
      }
    }

    return errors;
  }

  validateFieldType(fieldName: string, value: any, fieldSchema: any, nodeId: string): ValidationError | null {
    const expectedType = fieldSchema.type;
    const actualType = typeof value;

    switch (expectedType) {
      case 'string':
        if (actualType !== 'string') {
          return {
            id: `field-${nodeId}-${fieldName}-type`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be a string`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'number':
      case 'integer':
        if (actualType !== 'number' || (expectedType === 'integer' && !Number.isInteger(value))) {
          return {
            id: `field-${nodeId}-${fieldName}-type`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be a ${expectedType}`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'boolean':
        if (actualType !== 'boolean') {
          return {
            id: `field-${nodeId}-${fieldName}-type`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be a boolean`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'array':
        if (!Array.isArray(value)) {
          return {
            id: `field-${nodeId}-${fieldName}-type`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be an array`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'object':
        if (actualType !== 'object' || Array.isArray(value)) {
          return {
            id: `field-${nodeId}-${fieldName}-type`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be an object`,
            nodeId,
            field: fieldName
          };
        }
        break;
    }

    return null;
  }

  validateFieldFormat(fieldName: string, value: any, fieldSchema: any, nodeId: string): ValidationError | null {
    const format = fieldSchema.format;
    const stringValue = String(value);

    switch (format) {
      case 'email':
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(stringValue)) {
          return {
            id: `field-${nodeId}-${fieldName}-email`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be a valid email address`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'uri':
      case 'url':
        try {
          new URL(stringValue);
        } catch {
          return {
            id: `field-${nodeId}-${fieldName}-url`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be a valid URL`,
            nodeId,
            field: fieldName
          };
        }
        break;
      case 'json':
        try {
          JSON.parse(stringValue);
        } catch {
          return {
            id: `field-${nodeId}-${fieldName}-json`,
            type: 'config',
            severity: 'error',
            message: `${fieldSchema.title || fieldName} must be valid JSON`,
            nodeId,
            field: fieldName
          };
        }
        break;
    }

    return null;
  }

  validateIntegrationCredentials(node: WorkflowNode, nodeDefinition: NodeDefinition): ValidationError[] {
    const errors: ValidationError[] = [];
    const config = node.data?.config || {};
    // Match backend credential fields exactly
    const credentialFields = ['api_token', 'api_key', 'api_secret', 'access_token', 'bot_token', 'api_credentials'];
    
    const integrationConfigName = config.integration_config_name;
    const hasManualCredentials = credentialFields.some(field => config[field]);
    
    // Check if credentials are properly configured (match backend logic)
    const hasValidCentralizedConfig = integrationConfigName && 
      !['', '__manual__', '__auto__'].includes(integrationConfigName);
    
    const hasCredentials = hasManualCredentials || hasValidCentralizedConfig;
    
    if (!hasCredentials) {
      errors.push({
        id: `node-${node.id}-no-credentials`,
        type: 'config',
        severity: 'error',
        message: `${nodeDefinition.name} Not Connected`,
        details: `You need to provide ${nodeDefinition.name} credentials`,
        nodeId: node.id
      });
    }

    return errors;
  }

  validateTriggerNode(node: WorkflowNode): ValidationError[] {
    const errors: ValidationError[] = [];
    // Trigger nodes should generally be at the start of workflows
    // This is more of a warning than an error
    return errors;
  }

  validateOutputNode(node: WorkflowNode): ValidationError[] {
    const errors: ValidationError[] = [];
    // Output nodes should generally be at the end of workflows
    // This is more of a warning than an error
    return errors;
  }

  validateEdge(edge: WorkflowEdge, nodes: WorkflowNode[]): ValidationError[] {
    const errors: ValidationError[] = [];
    
    const sourceNode = nodes.find(n => n.id === edge.source);
    const targetNode = nodes.find(n => n.id === edge.target);

    if (!sourceNode) {
      errors.push({
        id: `edge-${edge.id}-missing-source`,
        type: 'edge',
        severity: 'error',
        message: 'Connection source node not found',
        edgeId: edge.id
      });
    }

    if (!targetNode) {
      errors.push({
        id: `edge-${edge.id}-missing-target`,
        type: 'edge',
        severity: 'error',
        message: 'Connection target node not found',
        edgeId: edge.id
      });
    }

    if (sourceNode && targetNode) {
      const sourceDefinition = this.nodeDefinitions[sourceNode.type];
      const targetDefinition = this.nodeDefinitions[targetNode.type];

      // Validate output/input handle compatibility
      if (sourceDefinition && targetDefinition) {
        const outputHandle = edge.sourceHandle || 'default';
        const inputHandle = edge.targetHandle || 'default';

        const sourceOutput = sourceDefinition.outputs?.find(o => o.name === outputHandle);
        const targetInput = targetDefinition.inputs?.find(i => i.name === inputHandle);

        if (!sourceOutput) {
          errors.push({
            id: `edge-${edge.id}-invalid-output`,
            type: 'edge',
            severity: 'error',
            message: `Invalid output handle: ${outputHandle}`,
            edgeId: edge.id
          });
        }

        if (!targetInput) {
          errors.push({
            id: `edge-${edge.id}-invalid-input`,
            type: 'edge',
            severity: 'error',
            message: `Invalid input handle: ${inputHandle}`,
            edgeId: edge.id
          });
        }

        // Type compatibility validation
        if (sourceOutput && targetInput) {
          if (sourceOutput.type !== targetInput.type && 
              sourceOutput.type !== 'any' && 
              targetInput.type !== 'any') {
            errors.push({
              id: `edge-${edge.id}-type-mismatch`,
              type: 'edge',
              severity: 'warning',
              message: `Type mismatch: ${sourceOutput.type} → ${targetInput.type}`,
              details: 'Data types may not be compatible',
              edgeId: edge.id
            });
          }
        }
      }
    }

    return errors;
  }

  validateWorkflowStructure(nodes: WorkflowNode[], edges: WorkflowEdge[]): ValidationError[] {
    const errors: ValidationError[] = [];

    // Check for disconnected nodes
    const connectedNodes = new Set<string>();
    edges.forEach(edge => {
      connectedNodes.add(edge.source);
      connectedNodes.add(edge.target);
    });

    nodes.forEach(node => {
      const nodeDefinition = this.nodeDefinitions[node.type];
      
      // Skip validation for trigger nodes (they don't need inputs)
      if (nodeDefinition?.category === 'trigger') {
        return;
      }

      if (!connectedNodes.has(node.id)) {
        errors.push({
          id: `node-${node.id}-disconnected`,
          type: 'node',
          severity: 'warning',
          message: 'Node is not connected to the workflow',
          nodeId: node.id
        });
      }
    });

    // Check for circular dependencies
    const circularPaths = this.detectCircularDependencies(nodes, edges);
    circularPaths.forEach((path, index) => {
      errors.push({
        id: `circular-${index}`,
        type: 'edge',
        severity: 'error',
        message: 'Circular dependency detected',
        details: `Circular path: ${path.join(' → ')}`
      });
    });

    return errors;
  }

  detectCircularDependencies(nodes: WorkflowNode[], edges: WorkflowEdge[]): string[][] {
    const adjacencyList: Record<string, string[]> = {};
    const visited = new Set<string>();
    const recursionStack = new Set<string>();
    const circularPaths: string[][] = [];

    // Build adjacency list
    nodes.forEach(node => {
      adjacencyList[node.id] = [];
    });
    
    edges.forEach(edge => {
      if (adjacencyList[edge.source]) {
        adjacencyList[edge.source].push(edge.target);
      }
    });

    // DFS to detect cycles
    const dfs = (nodeId: string, path: string[]): void => {
      visited.add(nodeId);
      recursionStack.add(nodeId);
      path.push(nodeId);

      const neighbors = adjacencyList[nodeId] || [];
      for (const neighbor of neighbors) {
        if (!visited.has(neighbor)) {
          dfs(neighbor, [...path]);
        } else if (recursionStack.has(neighbor)) {
          // Found a cycle
          const cycleStart = path.indexOf(neighbor);
          circularPaths.push([...path.slice(cycleStart), neighbor]);
        }
      }

      recursionStack.delete(nodeId);
    };

    // Run DFS from each unvisited node
    nodes.forEach(node => {
      if (!visited.has(node.id)) {
        dfs(node.id, []);
      }
    });

    return circularPaths;
  }

  // Real-time validation for single node updates
  validateNodeUpdate(node: WorkflowNode): ValidationError[] {
    return this.validateNode(node);
  }

  // Real-time validation for edge updates
  validateEdgeUpdate(edge: WorkflowEdge, nodes: WorkflowNode[]): ValidationError[] {
    return this.validateEdge(edge, nodes);
  }
}