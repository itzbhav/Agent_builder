import React, { useState, useEffect } from 'react';
import { 
  Brain, 
  ChevronDown, 
  ChevronUp,
  AlertCircle,
  Check,
  X,
  Plus,
  Trash2,
  Eye,
  EyeOff,
  Edit3,
  Save,
  HelpCircle
} from 'lucide-react';

export type LLMProvider = 'openai' | 'anthropic' | 'azure_openai' | 'google' | 'local' | 'custom';

export interface LLMProviderConfig {
  provider: LLMProvider;
  config_name: string;
  enabled: boolean;
  api_key?: string;
  base_url?: string;
  organization?: string;
  default_model?: string;
  timeout?: number;
  max_retries?: number;
  custom_headers?: Record<string, string>;
  
  // Provider specific fields
  azure_endpoint?: string;
  api_version?: string;
  deployment_name?: string;
  model_path?: string;
  model_type?: string;
  gpu_layers?: number;
  context_size?: number;
}

interface LLMConfigurationProps {
  onClose?: () => void;
  onSave?: () => void;
}

const PROVIDER_INFO: Record<LLMProvider, { name: string; icon: string; color: string; docs: string }> = {
  openai: {
    name: 'OpenAI',
    icon: '🤖',
    color: 'emerald',
    docs: 'https://platform.openai.com/docs'
  },
  anthropic: {
    name: 'Anthropic',
    icon: '🧠',
    color: 'purple',
    docs: 'https://docs.anthropic.com'
  },
  azure_openai: {
    name: 'Azure OpenAI',
    icon: '☁️',
    color: 'blue',
    docs: 'https://azure.microsoft.com/en-us/products/ai-services/openai-service'
  },
  google: {
    name: 'Google AI',
    icon: '🔮',
    color: 'red',
    docs: 'https://ai.google.dev'
  },
  local: {
    name: 'Local Models',
    icon: '💻',
    color: 'gray',
    docs: 'https://ollama.ai'
  },
  custom: {
    name: 'Custom Provider',
    icon: '⚙️',
    color: 'amber',
    docs: '#'
  }
};

export function LLMConfiguration({ onClose, onSave }: LLMConfigurationProps) {
  const [allConfigurations, setAllConfigurations] = useState<LLMProviderConfig[]>([]);
  const [expandedProvider, setExpandedProvider] = useState<LLMProvider | null>(null);
  const [editingConfig, setEditingConfig] = useState<any>(null);
  const [showApiKeys, setShowApiKeys] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadConfigs();
  }, []);

  const loadConfigs = async () => {
    try {
      setLoading(true);
      const response = await fetch('/api/llm/providers');
      const data = await response.json();
      setAllConfigurations(data.providers || []);
    } catch (error) {
      console.error('Failed to load configs:', error);
    } finally {
      setLoading(false);
    }
  };

  const getConfigurationsForProvider = (provider: LLMProvider): LLMProviderConfig[] => {
    return allConfigurations.filter(config => config.provider === provider);
  };

  const handleAddConfiguration = (provider: LLMProvider) => {
    const providerInfo = PROVIDER_INFO[provider];
    const existingCount = getConfigurationsForProvider(provider).length;
    
    // SIMPLIFIED: Smart defaults with only essential user-configurable fields
    const defaultConfig = {
      isNew: true,
      provider,
      config_name: existingCount === 0 
        ? `${providerInfo.name} Main` 
        : `${providerInfo.name} Config ${existingCount + 1}`,
      enabled: true,
      api_key: '',
      
      // Smart defaults based on provider type  
      default_model: 
        provider === 'openai' ? 'gpt-4' :
        provider === 'anthropic' ? 'claude-3-haiku' :
        provider === 'google' ? 'gemini-pro' :
        provider === 'azure_openai' ? 'gpt-4' :
        provider === 'local' ? 'llama2' : '',
      
      // Provider-specific essential fields
      ...(provider === 'openai' && {
        organization: ''
      }),
      ...(provider === 'azure_openai' && {
        azure_endpoint: '',
        deployment_name: ''
      }),
      ...(provider === 'local' && {
        base_url: 'http://localhost:11434',
        model_type: 'ollama'
      })
    };

    setEditingConfig(defaultConfig);
  };

  const handleEditConfiguration = (config: LLMProviderConfig) => {
    console.log('✏️ [LLM_CONFIG] Edit button clicked for config:', {
      config_name: config.config_name,
      provider: config.provider,
      enabled: config.enabled,
      has_api_key: !!config.api_key
    });
    
    const editData = {
      isNew: false,
      originalName: config.config_name,
      originalApiKey: config.api_key, // Store original for display purposes
      ...config,
      api_key: '', // Clear for security, but store original separately
      showApiKeyChange: false // Initially don't show change option
    };
    
    console.log('✏️ [LLM_CONFIG] Setting editingConfig with:', {
      isNew: editData.isNew,
      originalName: editData.originalName,
      config_name: editData.config_name,
      provider: editData.provider,
      has_original_key: !!editData.originalApiKey
    });
    
    setEditingConfig(editData);
  };

  const handleSaveConfiguration = async () => {
    const config = editingConfig;
    if (!config.config_name?.trim()) {
      alert('Configuration name is required');
      return;
    }

    if (!config.api_key?.trim() && config.isNew) {
      alert('API key is required');
      return;
    }

    try {
      // SIMPLIFIED: Create configuration with smart defaults based on provider
      const configToSave: LLMProviderConfig = {
        provider: config.provider,
        config_name: config.config_name.trim(),
        enabled: config.enabled ?? true,
        api_key: config.api_key?.trim() || config.originalApiKey, // Use new key or keep original
        
        // HARDCODED: Provider-specific technical defaults (users don't need to configure)
        base_url: config.provider === 'openai' ? 'https://api.openai.com/v1' :
                  config.provider === 'anthropic' ? 'https://api.anthropic.com/v1' :
                  config.provider === 'google' ? 'https://generativelanguage.googleapis.com/v1' :
                  config.provider === 'local' ? (config.base_url?.trim() || 'http://localhost:11434') :
                  config.base_url?.trim(),
        
        // User-configurable fields
        organization: config.organization?.trim() || undefined,
        default_model: config.default_model?.trim() || 
                      (config.provider === 'openai' ? 'gpt-4' :
                       config.provider === 'anthropic' ? 'claude-3-haiku' :
                       config.provider === 'google' ? 'gemini-pro' : 
                       undefined),
        
        // HARDCODED: Technical settings with sensible defaults
        timeout: 30,
        max_retries: 3,
        custom_headers: {},
        
        // Provider-specific essential fields
        azure_endpoint: config.azure_endpoint?.trim(),
        api_version: config.provider === 'azure_openai' ? '2024-02-15-preview' : undefined,
        deployment_name: config.deployment_name?.trim(),
        model_type: config.provider === 'local' ? (config.model_type || 'ollama') : undefined,
        
        // HARDCODED: Advanced settings users don't typically need to change
        ...(config.provider === 'openai' && {
          default_temperature: 0.7,
          default_top_p: 1.0,
          frequency_penalty: 0.0,
          presence_penalty: 0.0
        }),
        ...(config.provider === 'anthropic' && {
          default_temperature: 0.7,
          default_max_tokens: 1024,
          claude_version: 'claude-3'
        }),
        ...(config.provider === 'local' && {
          gpu_layers: 0,
          context_size: 2048
        })
      };
      
      let updatedConfigs: LLMProviderConfig[];
      
      console.log('💾 [LLM_CONFIG] Saving configuration:', {
        isNew: config.isNew,
        originalName: config.originalName,
        newName: configToSave.config_name,
        allConfigNames: allConfigurations.map(c => c.config_name)
      });
      
      if (config.isNew) {
        // Check for duplicate names
        if (allConfigurations.some(c => c.config_name === configToSave.config_name)) {
          alert('Configuration name already exists. Please choose a different name.');
          return;
        }
        console.log('💾 [LLM_CONFIG] Creating new configuration');
        updatedConfigs = [...allConfigurations, configToSave];
      } else {
        // Update existing configuration - FIXED REPLACEMENT LOGIC
        console.log('💾 [LLM_CONFIG] Updating existing configuration - looking for:', config.originalName);
        console.log('💾 [LLM_CONFIG] Available config names in array:', allConfigurations.map(c => c.config_name));
        
        // Find the exact index of configuration to replace
        const targetIndex = allConfigurations.findIndex(c => 
          c.config_name === config.originalName
        );
        
        if (targetIndex === -1) {
          console.error('💾 [LLM_CONFIG] Original configuration not found!');
          console.error('💾 [LLM_CONFIG] Looking for:', config.originalName);
          console.error('💾 [LLM_CONFIG] Available:', allConfigurations.map(c => c.config_name));
          alert(`Original configuration "${config.originalName}" not found. Creating new instead.`);
          updatedConfigs = [...allConfigurations, configToSave];
        } else {
          console.log('💾 [LLM_CONFIG] Found target config at index:', targetIndex);
          console.log('💾 [LLM_CONFIG] Replacing:', allConfigurations[targetIndex].config_name, '→', configToSave.config_name);
          
          // Create new array with the target configuration replaced
          updatedConfigs = [...allConfigurations];
          
          // Preserve existing API key if not provided in edit
          const updatedConfig = {
            ...configToSave,
            api_key: configToSave.api_key || allConfigurations[targetIndex].api_key
          };
          
          // Replace the configuration at the exact index
          updatedConfigs[targetIndex] = updatedConfig;
          
          console.log('💾 [LLM_CONFIG] Successfully replaced configuration');
          console.log('💾 [LLM_CONFIG] Final array length:', updatedConfigs.length);
          console.log('💾 [LLM_CONFIG] Final config names:', updatedConfigs.map(c => c.config_name));
        }
      }
      
      // Save to backend
      const response = await fetch('/api/llm/providers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ providers: updatedConfigs })
      });

      if (response.ok) {
        console.log('💾 [LLM_CONFIG] Backend save successful, updating frontend state');
        console.log('💾 [LLM_CONFIG] Using local updatedConfigs (clean state) instead of reloading');
        
        // Use the clean local state instead of reloading from backend
        setAllConfigurations(updatedConfigs);
        setEditingConfig(null);
        
        // Verify our local state matches what we expect
        const finalConfigNames = updatedConfigs.map(c => c.config_name);
        console.log('💾 [LLM_CONFIG] Final frontend state:', finalConfigNames);
        
        alert(`Configuration '${config.config_name}' ${config.isNew ? 'created' : 'updated'} successfully!`);
      } else {
        const errorData = await response.text();
        console.error('💾 [LLM_CONFIG] Backend save failed:', errorData);
        throw new Error(errorData);
      }
      
    } catch (error) {
      console.error('Failed to save configuration:', error);
      alert('Failed to save configuration. Please try again.');
    }
  };

  const handleDeleteConfiguration = async (configName: string) => {
    if (!confirm(`Are you sure you want to delete '${configName}'? This action cannot be undone.`)) {
      return;
    }

    try {
      const updatedConfigs = allConfigurations.filter(c => c.config_name !== configName);
      
      const response = await fetch('/api/llm/providers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ providers: updatedConfigs })
      });

      if (response.ok) {
        setAllConfigurations(updatedConfigs);
        alert(`Configuration '${configName}' deleted successfully!`);
      } else {
        throw new Error('Failed to delete configuration');
      }
    } catch (error) {
      console.error('Failed to delete configuration:', error);
      alert('Failed to delete configuration. Please try again.');
    }
  };

  const toggleApiKeyVisibility = (configName: string) => {
    setShowApiKeys(prev => ({ ...prev, [configName]: !prev[configName] }));
  };

  const validateConfig = (config: LLMProviderConfig): string | null => {
    if (!config.enabled) return null;
    
    switch (config.provider) {
      case 'openai':
        if (!config.api_key?.trim()) return 'API key is required';
        if (config.api_key.length < 20) return 'API key appears to be too short';
        break;
      case 'anthropic':
        if (!config.api_key?.trim()) return 'API key is required';
        if (!config.api_key.startsWith('sk-ant-')) return 'Anthropic API keys should start with "sk-ant-"';
        break;
      case 'azure_openai':
        if (!config.api_key?.trim()) return 'API key is required';
        if (!config.azure_endpoint?.trim()) return 'Azure endpoint is required';
        break;
      case 'google':
        if (!config.api_key?.trim()) return 'API key is required';
        break;
      case 'local':
        if (!config.base_url?.trim()) return 'Base URL is required';
        break;
    }
    return null;
  };

  const renderConfigurationCard = (config: LLMProviderConfig) => {
    const error = validateConfig(config);
    const showKey = showApiKeys[config.config_name];

    return (
      <div key={config.config_name} className="border border-border rounded-lg p-4 bg-background-secondary">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center space-x-3">
            <span className={`w-3 h-3 rounded-full ${config.enabled ? 'bg-green-500' : 'bg-gray-300'}`}></span>
            <div>
              <h4 className="font-medium text-foreground">{config.config_name}</h4>
              <p className="text-sm text-foreground-muted">
                {config.default_model || 'No default model'} 
                {config.organization && ` • ${config.organization}`}
              </p>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            {config.api_key && (
              <span className="text-green-600 dark:text-green-400 text-sm font-medium">
                ✅ Configured
              </span>
            )}
            <button
              onClick={() => handleEditConfiguration(config)}
              className="p-2 hover:bg-background-tertiary rounded-md text-foreground-secondary hover:text-foreground transition-colors"
              title="Edit configuration"
            >
              <Edit3 size={16} />
            </button>
            <button
              onClick={() => handleDeleteConfiguration(config.config_name)}
              className="p-2 hover:bg-red-50 rounded-md text-foreground-secondary hover:text-red-600 transition-colors"
              title="Delete configuration"
            >
              <Trash2 size={16} />
            </button>
          </div>
        </div>

        {error && (
          <div className="flex items-center space-x-2 text-sm text-error-600 dark:text-error-400 mb-2">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

      </div>
    );
  };

  const renderProviderSection = (provider: LLMProvider) => {
    const providerConfigs = getConfigurationsForProvider(provider);
    const info = PROVIDER_INFO[provider];

    return (
      <div key={provider} className="border border-border rounded-lg mb-4 overflow-hidden bg-background-elevated">
        <div
          className="flex items-center justify-between p-4 cursor-pointer hover:bg-background-secondary transition-colors"
          onClick={() => setExpandedProvider(expandedProvider === provider ? null : provider)}
        >
          <div className="flex items-center space-x-3">
            <span className="text-2xl">{info.icon}</span>
            <div>
              <h3 className="font-semibold text-foreground">{info.name}</h3>
              <p className="text-sm text-foreground-secondary">
                {providerConfigs.length} configuration(s) • {providerConfigs.filter(c => c.enabled).length} enabled
              </p>
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            <button
              onClick={(e) => {
                e.stopPropagation();
                handleAddConfiguration(provider);
              }}
              className="flex items-center space-x-1 px-3 py-1 text-sm bg-brand-500 hover:bg-brand-600 text-white rounded-md transition-colors"
              title={`Add ${info.name} configuration`}
            >
              <Plus size={16} />
              <span>Add</span>
            </button>
            
            {expandedProvider === provider ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
          </div>
        </div>

        {expandedProvider === provider && (
          <div className="border-t border-border p-4 bg-background">
            {providerConfigs.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-foreground-muted mb-4">No {info.name} configurations yet</p>
                <button
                  onClick={() => handleAddConfiguration(provider)}
                  className="flex items-center space-x-2 px-4 py-2 mx-auto bg-brand-500 hover:bg-brand-600 text-white rounded-md transition-colors"
                >
                  <Plus size={16} />
                  <span>Add {info.name} Configuration</span>
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {providerConfigs.map(config => renderConfigurationCard(config))}
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  const renderEditModal = () => {
    if (!editingConfig) return null;

    const config = editingConfig;
    const info = PROVIDER_INFO[config.provider as LLMProvider]; // Fix TypeScript error

    return (
      <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6">
        <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-2xl max-h-[90vh] overflow-y-auto">
          <div className="flex items-center justify-between p-6 border-b border-border">
            <div className="flex items-center space-x-3">
              <span className="text-2xl">{info.icon}</span>
              <h3 className="text-lg font-semibold text-foreground">
                {config.isNew ? `Add ${info.name} Configuration` : `Edit ${config.config_name}`}
              </h3>
            </div>
            <button
              onClick={() => setEditingConfig(null)}
              className="p-2 hover:bg-background-secondary rounded-lg transition-colors"
            >
              <X size={20} />
            </button>
          </div>

          <div className="p-6 space-y-4">
            {/* Configuration Name */}
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">
                Configuration Name *
              </label>
              <input
                type="text"
                value={config.config_name || ''}
                onChange={(e) => setEditingConfig({...config, config_name: e.target.value})}
                placeholder={`e.g., "${info.name} Development", "${info.name} Production"`}
                className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
              />
              <p className="mt-1 text-xs text-foreground-muted">
                Choose a descriptive name to identify this configuration
              </p>
            </div>

            {/* API Key with Status and Change Option */}
            {config.provider !== 'local' && (
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  API Key {config.isNew ? '*' : ''}
                </label>
                
                {!config.isNew && (
                  <div className="mb-3 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="text-green-600 dark:text-green-400 font-medium text-sm">
                          ✅ API Key Configured
                        </span>
                        <span className="text-xs text-green-600 dark:text-green-400 font-mono">
                          (•••{editingConfig.originalApiKey?.slice(-4) || 'kept'})
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => setEditingConfig({...config, showApiKeyChange: !config.showApiKeyChange})}
                        className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
                      >
                        {config.showApiKeyChange ? 'Cancel Change' : 'Change API Key'}
                      </button>
                    </div>
                  </div>
                )}
                
                {(config.isNew || config.showApiKeyChange) && (
                  <div className="relative">
                    <input
                      type={showApiKeys[`edit_${config.provider}`] ? 'text' : 'password'}
                      value={config.api_key || ''}
                      onChange={(e) => setEditingConfig({...config, api_key: e.target.value})}
                      placeholder={config.isNew ? 'Enter your API key' : 'Enter new API key (or leave blank to keep existing)'}
                      className="w-full px-3 py-2 pr-12 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                    />
                    <button
                      type="button"
                      onClick={() => toggleApiKeyVisibility(`edit_${config.provider}`)}
                      className="absolute right-3 top-1/2 transform -translate-y-1/2 text-foreground-muted hover:text-foreground"
                    >
                      {showApiKeys[`edit_${config.provider}`] ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                )}
                
                {!config.isNew && !config.showApiKeyChange && (
                  <p className="text-xs text-foreground-muted">
                    Your existing API key will be preserved unless you change it above
                  </p>
                )}
              </div>
            )}

            {/* Default Model */}
            <div>
              <label className="block text-sm font-medium text-foreground mb-1">
                Default Model
              </label>
              <input
                type="text"
                value={config.default_model || ''}
                onChange={(e) => setEditingConfig({...config, default_model: e.target.value})}
                placeholder={
                  config.provider === 'openai' ? 'e.g., gpt-4, gpt-3.5-turbo' :
                  config.provider === 'anthropic' ? 'e.g., claude-3-opus, claude-3-sonnet' :
                  config.provider === 'google' ? 'e.g., gemini-pro, gemini-1.5-pro' :
                  'e.g., model-name'
                }
                className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
              />
              <p className="mt-1 text-xs text-foreground-muted">
                {config.provider === 'openai' && 'Choose between gpt-3.5-turbo (fast/cheap) or gpt-4 (smart/expensive)'}
                {config.provider === 'anthropic' && 'Choose between claude-3-haiku (fast), claude-3-sonnet (balanced), or claude-3-opus (best)'}
                {config.provider === 'google' && 'Google AI Studio model name'}
                {config.provider === 'azure_openai' && 'Your Azure deployment model'}
                {config.provider === 'local' && 'Local model name (e.g., llama2, mistral)'}
              </p>
            </div>

            {/* Provider-specific essential fields only */}
            {config.provider === 'openai' && (
              <div>
                <label className="block text-sm font-medium text-foreground mb-1">
                  Organization ID (Optional)
                </label>
                <input
                  type="text"
                  value={config.organization || ''}
                  onChange={(e) => setEditingConfig({...config, organization: e.target.value})}
                  placeholder="org-xxxxxxxxxxxxxxxxxxxxx"
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                />
                <p className="mt-1 text-xs text-foreground-muted">
                  For team/enterprise accounts - leave blank for personal accounts
                </p>
              </div>
            )}

            {config.provider === 'azure_openai' && (
              <>
                <div>
                  <label className="block text-sm font-medium text-foreground mb-1">
                    Azure Endpoint *
                  </label>
                  <input
                    type="url"
                    value={config.azure_endpoint || ''}
                    onChange={(e) => setEditingConfig({...config, azure_endpoint: e.target.value})}
                    placeholder="https://your-resource.openai.azure.com"
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                  />
                  <p className="mt-1 text-xs text-foreground-muted">
                    Your Azure OpenAI resource endpoint
                  </p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-foreground mb-1">
                    Deployment Name (Optional)
                  </label>
                  <input
                    type="text"
                    value={config.deployment_name || ''}
                    onChange={(e) => setEditingConfig({...config, deployment_name: e.target.value})}
                    placeholder="your-deployment-name"
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                  />
                  <p className="mt-1 text-xs text-foreground-muted">
                    Leave blank to use default model as deployment name
                  </p>
                </div>
              </>
            )}

            {config.provider === 'local' && (
              <>
                <div>
                  <label className="block text-sm font-medium text-foreground mb-1">
                    Local Server URL *
                  </label>
                  <input
                    type="url"
                    value={config.base_url || 'http://localhost:11434'}
                    onChange={(e) => setEditingConfig({...config, base_url: e.target.value})}
                    placeholder="http://localhost:11434"
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                  />
                  <p className="mt-1 text-xs text-foreground-muted">
                    URL of your local Ollama or LlamaCpp server
                  </p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-foreground mb-1">
                    Model Type
                  </label>
                  <select
                    value={config.model_type || 'ollama'}
                    onChange={(e) => setEditingConfig({...config, model_type: e.target.value})}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-none focus:border-brand-500 bg-background text-foreground"
                  >
                    <option value="ollama">Ollama (Recommended)</option>
                    <option value="llamacpp">LlamaCpp</option>
                    <option value="local">Generic Local Server</option>
                  </select>
                </div>
              </>
            )}

            {/* Enable/Disable */}
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="config-enabled"
                checked={config.enabled ?? true}
                onChange={(e) => setEditingConfig({...config, enabled: e.target.checked})}
                className="w-4 h-4"
              />
              <label htmlFor="config-enabled" className="text-sm text-foreground">
                Enable this configuration
              </label>
            </div>
          </div>

          <div className="flex justify-end gap-3 p-6 border-t border-border bg-background-secondary">
            <button
              onClick={() => setEditingConfig(null)}
              className="px-4 py-2 text-foreground-secondary bg-background hover:bg-background-tertiary border border-border rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleSaveConfiguration}
              className="px-4 py-2 bg-brand-500 hover:bg-brand-600 text-white rounded-lg transition-colors flex items-center space-x-2"
            >
              <Save size={16} />
              <span>{config.isNew ? 'Create' : 'Update'} Configuration</span>
            </button>
          </div>
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex flex-col h-full bg-background rounded-lg overflow-hidden">
        <div className="flex justify-center items-center p-20">
          <div className="text-center">
            <div className="animate-spin w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-foreground-muted">Loading LLM configurations...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-background rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex justify-between items-center p-5 border-b border-border bg-background-elevated">
        <div className="flex items-center space-x-3">
          <Brain size={24} className="text-brand-500" />
          <h2 className="text-xl font-semibold text-foreground">LLM Provider Configuration</h2>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-md transition-colors"
          >
            <X size={20} />
          </button>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-5">
        <div className="mb-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
          <div className="flex items-start space-x-2">
            <AlertCircle size={20} className="text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-800 dark:text-blue-200">
              <p className="font-medium mb-1">Multiple LLM Configurations</p>
              <p>
                Create multiple named configurations for each LLM provider. This allows different agents 
                to use different models, credentials, or organizations as needed.
              </p>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          {(['openai', 'anthropic', 'azure_openai', 'google', 'local'] as LLMProvider[]).map(provider => 
            renderProviderSection(provider)
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="flex justify-end gap-3 p-5 border-t border-border bg-background-secondary">
        <button
          onClick={() => onClose?.()}
          className="px-4 py-2 text-foreground-secondary bg-background hover:bg-background-tertiary border border-border rounded-md transition-colors"
        >
          Close
        </button>
      </div>

      {/* Edit Modal */}
      {renderEditModal()}
    </div>
  );
}