import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useWorkflowStore } from '../store/workflowStore';
import { 
  FiX, 
  FiSettings, 
  FiBook, 
  FiCode,
  FiCopy,
  FiCheck,
  FiAlertCircle,
  FiInfo,
  FiArrowLeft,
  FiArrowRight,
  FiLink,
  FiEdit3
} from 'react-icons/fi';
import { Tooltip } from './Tooltip';
import { RouteConfigurationPanel } from './RouteConfigurationPanel';
import { IntegrationConfigSelector } from './IntegrationConfigSelector';
import clsx from 'clsx';

type Tab = 'configuration' | 'connections' | 'examples' | 'code';

// Smart Agent LLM Configuration Select Component
interface SmartAgentLLMConfigSelectProps {
  value: string;
  providerType: string;
  onChange: (value: string) => void;
  className: string;
  nodeType?: string;
}

const SmartAgentLLMConfigSelect: React.FC<SmartAgentLLMConfigSelectProps> = ({
  value, providerType, onChange, className, nodeType = 'smart_agent'
}) => {
  const { nodeDefinitions } = useWorkflowStore(); // Watch for node definition changes
  const [configurations, setConfigurations] = useState<Array<{name: string, title: string}>>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadConfigurations = async () => {
      if (!providerType) return;
      
      setLoading(true);
      try {
        const response = await fetch(`/api/nodes/${nodeType}/llm_configs/${providerType}`);
        if (response.ok) {
          const data = await response.json();
          console.log(`🔄 [${nodeType.toUpperCase()}_SELECT] Loaded fresh configurations:`, data.configurations?.map(c => c.name));
          setConfigurations(data.configurations || []);
        } else {
          setConfigurations([{name: 'error', title: '⚠️ Error loading configurations'}]);
        }
      } catch (error) {
        console.error('Failed to load LLM configurations:', error);
        setConfigurations([{name: 'error', title: '⚠️ Failed to load configurations'}]);
      } finally {
        setLoading(false);
      }
    };

    loadConfigurations();
  }, [providerType, nodeType, nodeDefinitions]); // FIXED: Also refresh when nodeType or nodeDefinitions change

  // FIXED: Disable automatic value clearing to prevent LLM config resets
  // Users should manually select configurations - don't auto-clear valid saved values
  /*
  useEffect(() => {
    if (value && 
        value !== '' && 
        value !== 'not_configured' &&
        !configurations.some(c => c.name === value)) {
      console.log('🔧 [SMART_AGENT_SELECT] Clearing invalid value:', value, 'configurations:', configurations.map(c => c.name));
      onChange('');
    }
  }, [configurations, value, onChange]);
  */
  
  // Log configuration loading for debugging
  useEffect(() => {
    console.log('🔧 [SMART_AGENT_SELECT] Configurations loaded:', configurations.map(c => c.name), 'for provider:', providerType);
  }, [configurations, providerType]);

  if (loading) {
    return (
      <select className={className} disabled>
        <option>Loading configurations...</option>
      </select>
    );
  }

  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className={className}
    >
      <option value="">Select {providerType} configuration...</option>
      {configurations.map((config) => (
        <option key={config.name} value={config.name} disabled={config.name === 'not_configured' || config.name === 'error'}>
          {config.title}
        </option>
      ))}
    </select>
  );
};

interface PropertyInspectorProps {
  onOpenIntegrationConfig?: () => void;
}

const PropertyInspector: React.FC<PropertyInspectorProps> = ({ onOpenIntegrationConfig }) => {
  const { selectedNode, nodes, edges, nodeDefinitions, updateNodeConfig } = useWorkflowStore();
  const [localConfig, setLocalConfig] = useState<Record<string, any>>({});
  const [activeTab, setActiveTab] = useState<Tab>('configuration');
  const [copiedExample, setCopiedExample] = useState<number | null>(null);
  
  // Smart Agent discovery state - SIMPLIFIED (no more async API calls needed)
  
  const selectedNodeData = nodes.find(n => n.id === selectedNode);
  const nodeDefinition = selectedNodeData ? nodeDefinitions[selectedNodeData.type] : null;
  
  useEffect(() => {
    if (selectedNodeData) {
      setLocalConfig(selectedNodeData.data.config || {});
      
      // Smart Agent nodes will use direct discovery via useMemo (no state management needed)
    }
  }, [selectedNode, selectedNodeData]);
  
  // SIMPLIFIED: Direct Smart Agent discovery using existing workflow data
  const discoverSmartAgentIntegrations = useMemo(() => {
    if (!selectedNodeData || selectedNodeData.type !== 'smart_agent') {
      return { integrations: [], tools: [], memoryNodes: [] };
    }
    
    console.log('🔍 [DISCOVERY] Performing direct discovery for Smart Agent:', selectedNodeData.id);
    console.log('🔍 [DISCOVERY] Available edges:', edges.length);
    console.log('🔍 [DISCOVERY] Available nodes:', nodes.length);
    
    // Find connected integration nodes
    const connectedEdges = edges.filter(e => e.source === selectedNodeData.id);
    console.log('🔍 [DISCOVERY] Edges from Smart Agent:', connectedEdges.length, connectedEdges.map(e => `${e.source} -> ${e.target}`));
    const connectedIntegrations = [];
    const connectedMemoryNodes = [];
    
    for (const edge of connectedEdges) {
      const targetNode = nodes.find(n => n.id === edge.target);
      console.log('🔍 [DISCOVERY] Checking edge target:', edge.target, 'found node:', targetNode ? `${targetNode.type} (${targetNode.data?.label})` : 'NOT FOUND');
      
      if (!targetNode) continue;
      
      console.log('🔍 [DISCOVERY] Node type check:', targetNode.type, 'ends with _integration:', targetNode.type.endsWith('_integration'));
      
      if (targetNode.type.endsWith('_integration')) {
        connectedIntegrations.push({
          node_id: targetNode.id,
          integration_type: targetNode.type,
          label: targetNode.data.label,
          operation: targetNode.data.config?.operation || 'unknown'
        });
      } else if (['short_term_memory', 'long_term_memory', 'memory_manager'].includes(targetNode.type)) {
        connectedMemoryNodes.push({
          node_id: targetNode.id,
          memory_type: targetNode.type,
          label: targetNode.data.label
        });
      }
    }
    
    // HYBRID: Combine live edge discovery with saved operations data
    const availableTools = [];
    const nodeConfig = selectedNodeData.data?.config || {};
    const allSavedTools = nodeConfig.available_tools || [];
    
    console.log('🔄 [DISCOVERY] Hybrid approach: using live edges + saved operations data');
    console.log('🔄 [DISCOVERY] Currently connected integrations:', connectedIntegrations.map(i => i.integration_type));
    console.log('🔄 [DISCOVERY] Total saved tools available:', allSavedTools.length);
    
    // For each currently connected integration, get its tools
    for (const integration of connectedIntegrations) {
      // Find saved tools for this specific integration
      const integrationTools = allSavedTools.filter((tool: any) => 
        tool.integration_node_id === integration.node_id || 
        tool.integration === integration.integration_type
      );
      
      if (integrationTools.length > 0) {
        // Use real saved operations data for this integration
        console.log(`✅ [DISCOVERY] Found ${integrationTools.length} saved tools for ${integration.integration_type}`);
        availableTools.push(...integrationTools);
      } else {
        // Generate placeholder for newly connected integration
        const integrationName = integration.integration_type.replace('_integration', '');
        console.log(`⚠️ [DISCOVERY] No saved data for ${integration.integration_type}, using placeholder`);
        
        availableTools.push({
          name: `${integrationName}_live_discovery`,
          original_operation: "live_discovery",
          description: `${integrationName} integration discovered (save workflow to load all operations)`,
          action: `Connects to ${integrationName} integration`,
          parameters: {},
          expected_output: `${integrationName} operation results`,
          integration: integration.integration_type,
          integration_node_id: integration.node_id
        });
      }
    }
    
    console.log('🔍 [DISCOVERY] Final results:', connectedIntegrations.length, 'integrations,', availableTools.length, 'tools');
    console.log('🔍 [DISCOVERY] Integration details:', connectedIntegrations.map(i => `${i.integration_type} (${i.node_id})`));
    
    return {
      integrations: connectedIntegrations,
      tools: availableTools,
      memoryNodes: connectedMemoryNodes
    };
  }, [selectedNodeData, nodes, edges]);

  // ENHANCED: Auto-update Smart Agent config with live discovery data
  useEffect(() => {
    if (selectedNodeData?.type === 'smart_agent' && discoverSmartAgentIntegrations) {
      const discoveryConfig = {
        discovered_integrations: discoverSmartAgentIntegrations.integrations,
        available_tools: discoverSmartAgentIntegrations.tools
      };
      
      // Only update if discovery data actually changed
      const currentConfig = selectedNodeData.data?.config || {};
      const currentIntegrations = currentConfig.discovered_integrations || [];
      const currentTools = currentConfig.available_tools || [];
      
      if (currentIntegrations.length !== discoveryConfig.discovered_integrations.length || 
          currentTools.length !== discoveryConfig.available_tools.length) {
        
        console.log('🔄 [DISCOVERY] Updating Smart Agent config with live discovery data');
        setLocalConfig(prev => ({
          ...prev,
          ...discoveryConfig
        }));
        
        // Also update the workflow store
        if (selectedNode) {
          updateNodeConfig(selectedNode, {
            ...localConfig,
            ...discoveryConfig
          });
        }
      }
    }
  }, [discoverSmartAgentIntegrations, selectedNodeData, selectedNode, updateNodeConfig]);

  const configSchema = useMemo(() => {
    return nodeDefinition?.config?.schema?.properties || {};
  }, [nodeDefinition]);

  const hasExamples = useMemo(() => {
    return nodeDefinition?.config?.examples && nodeDefinition.config.examples.length > 0;
  }, [nodeDefinition]);

  // FIXED: handleConfigChange moved to proper hook order location
  const handleConfigChange = useCallback((keyOrConfig: string | Record<string, any>, value?: any) => {
    console.log('🔧 [INSPECTOR] handleConfigChange triggered:', {
      type: typeof keyOrConfig,
      key: typeof keyOrConfig === 'string' ? keyOrConfig : 'object',
      value: value,
      node: selectedNode,
      currentConfig: localConfig
    });
    
    let newConfig: Record<string, any>;
    
    if (typeof keyOrConfig === 'object') {
      // Full config object from custom panel
      newConfig = keyOrConfig;
    } else {
      // Single key-value from regular fields
      newConfig = { ...localConfig, [keyOrConfig]: value };
    }
    
    // Check if config actually changed (enhanced comparison for Smart Agent LLM fields)
    let configsEqual = false;
    
    if (typeof keyOrConfig === 'string') {
      const currentValue = localConfig[keyOrConfig];
      const newValue = value;
      
      // Special handling for Smart Agent LLM configuration fields
      if (keyOrConfig.startsWith('llm_')) {
        // For LLM fields, be more strict about change detection
        const normalizedCurrent = currentValue === undefined ? '' : String(currentValue);
        const normalizedNew = newValue === undefined ? '' : String(newValue);
        
        configsEqual = normalizedCurrent === normalizedNew;
        
        console.log('🔧 [INSPECTOR] LLM Field change detected:', {
          key: keyOrConfig,
          currentValue: normalizedCurrent,
          newValue: normalizedNew,
          equal: configsEqual,
          node: selectedNode
        });
        
        // Extra protection: if both are empty/not_configured, consider them equal
        if ((normalizedCurrent === '' || normalizedCurrent === 'not_configured') && 
            (normalizedNew === '' || normalizedNew === 'not_configured')) {
          console.log('🔧 [INSPECTOR] Both values are empty/not_configured, treating as equal');
          configsEqual = true;
        }
      } else {
        // Handle undefined vs empty string for other fields
        const normalizedCurrent = currentValue === undefined ? '' : currentValue;
        const normalizedNew = newValue === undefined ? '' : newValue;
        configsEqual = normalizedCurrent === normalizedNew;
      }
    } else {
      // For object changes, compare everything
      configsEqual = JSON.stringify(localConfig) === JSON.stringify(newConfig);
    }
      
    if (configsEqual) {
      console.log('🔧 [INSPECTOR] Config unchanged (same value), skipping update:', { key: keyOrConfig, value });
      return;
    }
    
    // REMOVED: LLM configuration block - allow legitimate user updates
    // The loop should be fixed by proper change detection above
    
    console.log('🔧 [INSPECTOR] Config changed, updating local and store');
    setLocalConfig(newConfig);
    
    if (selectedNode) {
      updateNodeConfig(selectedNode, newConfig);
    }
  }, [localConfig, selectedNode, updateNodeConfig]);
  
  if (!selectedNode || !selectedNodeData || !nodeDefinition) {
    return (
      <div className="w-96 bg-background-elevated border-l border-border flex flex-col h-full">
        <div className="p-6 text-center flex-1 flex items-center justify-center">
          <div className="max-w-sm">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-background-secondary flex items-center justify-center">
              <FiSettings className="text-foreground-muted" size={24} />
            </div>
            <h3 className="text-lg font-semibold text-foreground mb-2">Properties Panel</h3>
            <p className="text-foreground-secondary text-sm leading-relaxed">
              Select a node from the canvas to view and edit its configuration properties.
            </p>
          </div>
        </div>
      </div>
    );
  }
  

  const copyToClipboard = (text: string, exampleIndex: number) => {
    navigator.clipboard.writeText(text);
    setCopiedExample(exampleIndex);
    setTimeout(() => setCopiedExample(null), 2000);
  };

  const applyExample = (example: any, index: number) => {
    const exampleConfig = example.config || example;
    setLocalConfig(exampleConfig);
    updateNodeConfig(selectedNode, exampleConfig);
    setCopiedExample(index);
    setTimeout(() => setCopiedExample(null), 2000);
  };
  
  const renderField = (key: string, fieldSchema: any) => {
    const value = localConfig[key] ?? fieldSchema.default ?? '';
    const isRequired = nodeDefinition?.config?.schema?.required?.includes(key) || false;
    const hasError = isRequired && (value === '' || value === null || value === undefined);
    
    const handleTextChange = (newValue: any) => {
      console.log('📝 [INSPECTOR] handleTextChange for field:', key, 'value:', newValue, 'node:', selectedNode);
      const newConfig = { ...localConfig, [key]: newValue };
      setLocalConfig(newConfig);
      updateNodeConfig(selectedNode, newConfig);
    };

    const fieldClasses = clsx(
      "form-input w-full px-3 py-2.5 rounded-lg transition-all duration-200",
      hasError && "border-error-300 focus:border-error-500 focus:ring-error-500/20"
    );
    
    switch (fieldSchema.type) {
      case 'string':
        if (fieldSchema.enum) {
          // Special handling for Smart Agent and DSPy Smart Agent LLM configuration dependent dropdown
          if (key === 'llm_configuration' && (selectedNodeData?.type === 'smart_agent' || selectedNodeData?.type === 'dspy_smart_agent')) {
            return <SmartAgentLLMConfigSelect
              value={value}
              providerType={localConfig['llm_provider_type'] || 'openai'}
              onChange={(newValue: string) => handleConfigChange(key, newValue)}
              className={fieldClasses}
              nodeType={selectedNodeData?.type || 'smart_agent'}
            />;
          }
          
          return (
            <select
              value={value}
              onChange={(e) => handleConfigChange(key, e.target.value)}
              className={fieldClasses}
            >
              <option value="">Select option...</option>
              {fieldSchema.enum.map((option: string) => (
                <option key={option} value={option}>
                  {option.replace(/_/g, ' ')}
                </option>
              ))}
            </select>
          );
        }
        
        if (fieldSchema.format === 'textarea' || key === 'code' || key.includes('template')) {
          return (
            <textarea
              value={String(value)}
              onChange={(e) => handleTextChange(e.target.value)}
              placeholder={fieldSchema.placeholder || `Enter ${fieldSchema.title || key}...`}
              rows={6}
              className={clsx(fieldClasses, "font-mono text-sm resize-y min-h-[120px]")}
            />
          );
        }
        
        return (
          <input
            type="text"
            value={String(value)}
            onChange={(e) => handleTextChange(e.target.value)}
            placeholder={fieldSchema.placeholder || `Enter ${fieldSchema.title || key}...`}
            className={fieldClasses}
          />
        );
        
      case 'number':
      case 'integer':
        return (
          <input
            type="number"
            value={String(value)}
            min={fieldSchema.minimum}
            max={fieldSchema.maximum}
            step={fieldSchema.type === 'integer' ? 1 : 'any'}
            onChange={(e) => {
              const numValue = fieldSchema.type === 'integer' 
                ? parseInt(e.target.value) || 0 
                : parseFloat(e.target.value) || 0;
              handleTextChange(numValue);
            }}
            placeholder={fieldSchema.placeholder || '0'}
            className={fieldClasses}
          />
        );
        
      case 'boolean':
        return (
          <div className="flex items-center space-x-3">
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(value)}
                onChange={(e) => handleConfigChange(key, e.target.checked)}
                className="sr-only"
              />
              <div className={clsx(
                "w-11 h-6 rounded-full transition-colors duration-200 ease-in-out",
                value ? "bg-brand-600" : "bg-background-tertiary border border-border"
              )}>
                <div className={clsx(
                  "w-5 h-5 bg-white rounded-full shadow-sm transition-transform duration-200 ease-in-out transform",
                  value ? "translate-x-5" : "translate-x-0.5"
                )}></div>
              </div>
              <span className="ml-3 text-sm text-foreground">
                {fieldSchema.title || key} {value ? 'enabled' : 'disabled'}
              </span>
            </label>
          </div>
        );
        
      case 'object':
        return (
          <div className="space-y-2">
            <textarea
              value={JSON.stringify(value || {}, null, 2)}
              onChange={(e) => {
                try {
                  const parsed = JSON.parse(e.target.value);
                  handleTextChange(parsed);
                } catch {
                  // Invalid JSON, don't update
                }
              }}
              rows={6}
              className={clsx(fieldClasses, "font-mono text-sm")}
              placeholder={fieldSchema.placeholder || "{}"}
            />
            <p className="text-xs text-foreground-muted">
              Enter valid JSON object
            </p>
          </div>
        );
        
      case 'array':
        return (
          <div className="space-y-2">
            <textarea
              value={JSON.stringify(value || [], null, 2)}
              onChange={(e) => {
                try {
                  const parsed = JSON.parse(e.target.value);
                  if (Array.isArray(parsed)) {
                    handleTextChange(parsed);
                  }
                } catch {
                  // Invalid JSON, don't update
                }
              }}
              rows={4}
              className={clsx(fieldClasses, "font-mono text-sm")}
              placeholder={fieldSchema.placeholder || "[]"}
            />
            <p className="text-xs text-foreground-muted">
              Enter valid JSON array
            </p>
          </div>
        );
        
      default:
        return (
          <input
            type="text"
            value={String(value)}
            onChange={(e) => handleTextChange(e.target.value)}
            className={fieldClasses}
            placeholder={fieldSchema.placeholder || `Enter ${fieldSchema.title || key}...`}
          />
        );
    }
  };
  
  return (
    <div className="w-96 bg-background-elevated border-l border-border flex flex-col h-full">
      {/* Header */}
      <div className="p-5 border-b border-border">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-foreground">Properties</h3>
          <button
            onClick={() => useWorkflowStore.getState().setSelectedNode(null)}
            className="p-1.5 text-foreground-muted hover:text-foreground hover:bg-background-secondary rounded-lg transition-colors"
          >
            <FiX size={18} />
          </button>
        </div>
        
        {/* Node Info */}
        <div className="flex items-start space-x-3">
          <div className="w-10 h-10 rounded-lg bg-background border border-border flex items-center justify-center">
            <span className="text-xl">{nodeDefinition.icon}</span>
          </div>
          <div className="flex-1 min-w-0">
            <h4 className="font-semibold text-foreground truncate">{nodeDefinition.name}</h4>
            <p className="text-sm text-foreground-secondary capitalize">
              {nodeDefinition.category.replace('_', ' ')}
            </p>
            <p className="text-xs text-foreground-muted mt-1 line-clamp-2">
              {nodeDefinition.description}
            </p>
          </div>
        </div>
      </div>
      
      {/* Tabs */}
      <div className="border-b border-border">
        <nav className="flex space-x-1 px-5">
          {[
            { id: 'configuration', label: 'Config', icon: FiSettings },
            { id: 'connections', label: 'Connections', icon: FiLink },
            ...(hasExamples ? [{ id: 'examples' as Tab, label: 'Examples', icon: FiBook }] : []),
            { id: 'code', label: 'Code', icon: FiCode }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as Tab)}
              className={clsx(
                "flex items-center space-x-2 px-3 py-3 text-sm font-medium border-b-2 transition-colors",
                activeTab === tab.id
                  ? "border-brand-500 text-brand-600"
                  : "border-transparent text-foreground-secondary hover:text-foreground hover:border-border-focus"
              )}
            >
              <tab.icon size={16} />
              <span>{tab.label}</span>
            </button>
          ))}
        </nav>
      </div>
      
      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto">
        {activeTab === 'configuration' && (
          <div className="p-5 space-y-6">
            {/* Basic Properties */}
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-foreground mb-2">
                  Node ID
                </label>
                <input
                  type="text"
                  value={selectedNode || ''}
                  readOnly
                  placeholder="No node selected"
                  className="form-input w-full px-3 py-2.5 rounded-lg font-mono text-sm bg-gray-50 text-gray-600 cursor-not-allowed"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-foreground mb-2">
                  <span className="flex items-center gap-2">
                    <FiEdit3 className="w-4 h-4" />
                    Display Label
                  </span>
                  <span className="text-xs text-foreground-secondary ml-2">
                    (Used for LLM tool matching and routing)
                  </span>
                </label>
                <input
                  type="text"
                  value={selectedNodeData.data.label || ''}
                  onChange={(e) => {
                    const { updateNode } = useWorkflowStore.getState();
                    updateNode(selectedNode, {
                      data: { ...selectedNodeData.data, label: e.target.value }
                    });
                  }}
                  placeholder="e.g., create_content, search_notion, conversation"
                  className="form-input w-full px-3 py-2.5 rounded-lg"
                />
                <p className="text-xs text-foreground-muted mt-1">
                  <strong>Important:</strong> Use clear tool names that match your LLM configuration (e.g., "create_content", "search_notion", "conversation")
                </p>
              </div>
            </div>
            
            {/* Custom Routing Configuration for intent_router */}
            {selectedNodeData.type === 'intent_router' && (
              <div>
                <div className="flex items-center space-x-2 mb-4">
                  <h4 className="font-semibold text-foreground">Routing Configuration</h4>
                  <FiInfo className="text-foreground-muted" size={14} />
                </div>
                <RouteConfigurationPanel
                  config={localConfig}
                  onChange={handleConfigChange}
                  connectedNodes={nodes
                    .filter(n => edges.some(e => e.source === selectedNode && e.target === n.id))
                    .map(n => ({
                      id: n.id,
                      type: n.type,
                      label: n.data.label || nodeDefinitions[n.type]?.name || n.type
                    }))}
                />
              </div>
            )}
            
            {/* Integration Configuration Selector */}
            {nodeDefinition?.category === 'integration' && (
              <div className="border-t border-border pt-4">
                <IntegrationConfigSelector
                  integrationId={nodeDefinition.id}
                  currentValue={localConfig.integration_config_name || ''}
                  onChange={(value) => handleConfigChange('integration_config_name', value)}
                  nodeType={selectedNodeData.type}
                  onOpenIntegrationConfig={onOpenIntegrationConfig}
                  nodeConfig={localConfig}
                />
              </div>
            )}
            
            {/* Configuration Fields (for non-router nodes or additional fields) */}
            {Object.keys(configSchema).length > 0 && selectedNodeData.type !== 'intent_router' && (
              <div className="space-y-4">
                <div className="flex items-center space-x-2">
                  <h4 className="font-semibold text-foreground">Configuration</h4>
                  <FiInfo className="text-foreground-muted" size={14} />
                </div>
                
                {Object.entries(configSchema).map(([key, schema]: [string, any]) => {
                  // Skip integration_config_name as it's handled by the selector
                  if (key === 'integration_config_name') return null;
                  
                  // Hide credential fields when using centralized config
                  const isCredentialField = ['api_token', 'api_key', 'api_secret', 'access_token', 'bot_token', 'password', 'api_credentials'].includes(key);
                  const usingCentralizedConfig = localConfig.integration_config_name !== '__manual__';
                  if (nodeDefinition?.category === 'integration' && isCredentialField && usingCentralizedConfig) {
                    return null;
                  }
                  
                  const isRequired = nodeDefinition?.config?.schema?.required?.includes(key) || false;
                  return (
                    <div key={key} className="space-y-2">
                      <div className="flex items-center justify-between">
                        <label className="flex items-center space-x-2 text-sm font-medium text-foreground">
                          <span>
                            {schema.title || key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                            {isRequired && <span className="text-error-500">*</span>}
                          </span>
                          {schema.description && (
                            <Tooltip 
                              content={
                                <div className="max-w-xs">
                                  <p className="text-xs">{schema.description}</p>
                                  {schema.examples && (
                                    <div className="mt-2 pt-2 border-t border-gray-700 dark:border-gray-600">
                                      <p className="text-xs font-medium mb-1">Examples:</p>
                                      <div className="space-y-1">
                                        {schema.examples.map((ex: any, i: number) => (
                                          <code key={i} className="block text-xs bg-gray-800 dark:bg-gray-700 px-1 rounded">
                                            {JSON.stringify(ex)}
                                          </code>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                </div>
                              } 
                              delay={300}
                            >
                              <div className="cursor-help">
                                <FiInfo className="text-foreground-muted hover:text-foreground transition-colors" size={14} />
                              </div>
                            </Tooltip>
                          )}
                        </label>
                        {schema.default !== undefined && (
                          <span className="text-xs text-foreground-muted">
                            Default: <code className="font-mono bg-background-secondary px-1 rounded">
                              {JSON.stringify(schema.default)}
                            </code>
                          </span>
                        )}
                      </div>
                      {renderField(key, schema)}
                      {schema.enum && (
                        <p className="text-xs text-foreground-muted">
                          Options: {schema.enum.join(', ')}
                        </p>
                      )}
                      {schema.minimum !== undefined || schema.maximum !== undefined ? (
                        <p className="text-xs text-foreground-muted">
                          Range: {schema.minimum ?? '-∞'} to {schema.maximum ?? '∞'}
                        </p>
                      ) : null}
                      {schema.pattern && (
                        <p className="text-xs text-foreground-muted">
                          Pattern: <code className="font-mono">{schema.pattern}</code>
                        </p>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
        
        {activeTab === 'examples' && hasExamples && (
          <div className="p-5">
            <div className="space-y-4">
              <div className="flex items-center space-x-2 mb-4">
                <FiBook className="text-foreground-secondary" size={16} />
                <h4 className="font-semibold text-foreground">Configuration Examples</h4>
              </div>
              
              {nodeDefinition.config.examples?.map((example: any, index: number) => (
                <div key={index} className="border border-border rounded-lg p-4 space-y-3">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h5 className="font-medium text-foreground">
                        {example.name || `Example ${index + 1}`}
                      </h5>
                      {example.description && (
                        <p className="text-sm text-foreground-secondary mt-1">
                          {example.description}
                        </p>
                      )}
                    </div>
                    <div className="flex space-x-2">
                      <button
                        onClick={() => copyToClipboard(JSON.stringify(example.config || example, null, 2), index)}
                        className="p-2 text-foreground-muted hover:text-foreground hover:bg-background-secondary rounded-lg transition-colors"
                        title="Copy to clipboard"
                      >
                        {copiedExample === index ? <FiCheck size={16} /> : <FiCopy size={16} />}
                      </button>
                      <button
                        onClick={() => applyExample(example, index)}
                        className="btn-primary px-3 py-1.5 text-sm rounded-lg"
                      >
                        Apply
                      </button>
                    </div>
                  </div>
                  
                  <pre className="text-xs bg-background-secondary rounded-lg p-3 overflow-x-auto font-mono text-foreground-secondary">
                    {JSON.stringify(example.config || example, null, 2)}
                  </pre>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {activeTab === 'code' && (
          <div className="p-5">
            <div className="space-y-4">
              <div className="flex items-center space-x-2 mb-4">
                <FiCode className="text-foreground-secondary" size={16} />
                <h4 className="font-semibold text-foreground">Generated Code Preview</h4>
              </div>
              
              <div className="bg-background-secondary rounded-lg border border-border overflow-hidden">
                <div className="flex items-center justify-between px-4 py-2 bg-background-tertiary border-b border-border">
                  <span className="text-sm font-medium text-foreground">Node Implementation</span>
                  <button
                    onClick={() => copyToClipboard('// Code preview not available in this view', 0)}
                    className="p-1.5 text-foreground-muted hover:text-foreground hover:bg-background-secondary rounded-lg transition-colors"
                  >
                    <FiCopy size={14} />
                  </button>
                </div>
                <pre className="p-4 text-xs font-mono text-foreground-secondary overflow-x-auto max-h-96">
                  {`// Generated code for: ${nodeDefinition.name}
// Type: ${nodeDefinition.category}
// Configuration: ${JSON.stringify(localConfig, null, 2)}

// This preview shows how this node will be implemented in the generated agent.
// The actual implementation varies based on the selected configuration options.

async function ${selectedNode.replace(/[^a-zA-Z0-9]/g, '_')}(input_data, context) {
  // Node-specific implementation goes here
  return { success: true, data: input_data };
}`}
                </pre>
              </div>
              
              <div className="flex items-start space-x-2 p-3 bg-warning-50 dark:bg-warning-950 border border-warning-200 dark:border-warning-800 rounded-lg">
                <FiAlertCircle className="text-warning-600 dark:text-warning-400 mt-0.5" size={16} />
                <div>
                  <p className="text-sm text-warning-800 dark:text-warning-200 font-medium">Code Preview</p>
                  <p className="text-xs text-warning-700 dark:text-warning-300 mt-1">
                    This is a simplified preview. The actual generated code will include full implementation details and error handling.
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}
        
        {activeTab === 'connections' && (
          <div className="p-5 space-y-6">
            {/* Inputs Section */}
            <div className="space-y-3">
              <div className="flex items-center space-x-2 mb-3">
                <FiArrowLeft className="text-foreground-secondary" size={16} />
                <h4 className="font-semibold text-foreground">Inputs</h4>
                <span className="text-xs text-foreground-muted bg-background-secondary px-2 py-0.5 rounded">
                  {nodeDefinition.inputs.length}
                </span>
              </div>
              
              {nodeDefinition.inputs.length === 0 ? (
                <p className="text-sm text-foreground-muted italic">No inputs</p>
              ) : (
                <div className="space-y-3">
                  {nodeDefinition.inputs.map((input) => (
                    <div key={input.id} className="border border-border rounded-lg p-4 space-y-2">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center space-x-2">
                            <h5 className="font-medium text-foreground">{input.name}</h5>
                            {input.required && (
                              <span className="text-xs px-2 py-0.5 bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400 rounded">
                                Required
                              </span>
                            )}
                            {input.multiple && (
                              <span className="text-xs px-2 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 rounded">
                                Multiple
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-foreground-secondary mt-1">
                            Type: <code className="font-mono bg-background-secondary px-1 rounded">{input.type}</code>
                          </p>
                          {input.description && (
                            <p className="text-sm text-foreground-secondary mt-2">
                              {input.description}
                            </p>
                          )}
                        </div>
                      </div>
                      
                      {/* Common Sources */}
                      <div className="pt-2 border-t border-border">
                        <p className="text-xs font-medium text-foreground-muted mb-1">Common sources:</p>
                        <p className="text-xs text-foreground-secondary">
                          {input.type === 'string' && 'Text nodes, User inputs, API responses'}
                          {input.type === 'number' && 'Calculations, Counters, Numeric fields'}
                          {input.type === 'boolean' && 'Logic nodes, Comparisons, Toggle switches'}
                          {input.type === 'object' && 'API responses, Form data, Structured data'}
                          {input.type === 'array' && 'List operations, Multiple selections, API arrays'}
                          {!['string', 'number', 'boolean', 'object', 'array'].includes(input.type) && 'Any compatible node output'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            
            {/* Outputs Section */}
            <div className="space-y-3">
              <div className="flex items-center space-x-2 mb-3">
                <FiArrowRight className="text-foreground-secondary" size={16} />
                <h4 className="font-semibold text-foreground">Outputs</h4>
                <span className="text-xs text-foreground-muted bg-background-secondary px-2 py-0.5 rounded">
                  {nodeDefinition.outputs.length}
                </span>
              </div>
              
              {nodeDefinition.outputs.length === 0 ? (
                <p className="text-sm text-foreground-muted italic">No outputs</p>
              ) : (
                <div className="space-y-3">
                  {nodeDefinition.outputs.map((output) => (
                    <div key={output.id} className="border border-border rounded-lg p-4 space-y-2">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center space-x-2">
                            <h5 className="font-medium text-foreground">{output.name}</h5>
                            {output.multiple && (
                              <span className="text-xs px-2 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 rounded">
                                Multiple
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-foreground-secondary mt-1">
                            Type: <code className="font-mono bg-background-secondary px-1 rounded">{output.type}</code>
                          </p>
                          {output.description && (
                            <p className="text-sm text-foreground-secondary mt-2">
                              {output.description}
                            </p>
                          )}
                        </div>
                      </div>
                      
                      {/* Common Destinations */}
                      <div className="pt-2 border-t border-border">
                        <p className="text-xs font-medium text-foreground-muted mb-1">Common destinations:</p>
                        <p className="text-xs text-foreground-secondary">
                          {output.type === 'string' && 'Display nodes, API inputs, Text processing'}
                          {output.type === 'number' && 'Calculations, Comparisons, Display nodes'}
                          {output.type === 'boolean' && 'Conditional nodes, Filters, Toggle controls'}
                          {output.type === 'object' && 'Data processing, API inputs, Storage nodes'}
                          {output.type === 'array' && 'Loop nodes, List displays, Batch operations'}
                          {!['string', 'number', 'boolean', 'object', 'array'].includes(output.type) && 'Any compatible node input'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            
            {/* Connection Tips */}
            <div className="p-4 bg-info-50 dark:bg-info-950 border border-info-200 dark:border-info-800 rounded-lg">
              <div className="flex items-start space-x-2">
                <FiInfo className="text-info-600 dark:text-info-400 mt-0.5" size={16} />
                <div className="space-y-2">
                  <p className="text-sm text-info-800 dark:text-info-200 font-medium">Connection Tips</p>
                  <ul className="text-xs text-info-700 dark:text-info-300 space-y-1">
                    <li>• Hover over connection points to see details</li>
                    <li>• Required inputs show an amber ring</li>
                    <li>• Multiple connections allowed where indicated</li>
                    <li>• Type compatibility is enforced automatically</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PropertyInspector;