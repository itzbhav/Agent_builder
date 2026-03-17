import React, { useState, useEffect } from 'react';
import { 
  Key, 
  Settings, 
  ChevronDown, 
  ChevronUp,
  AlertCircle,
  Check,
  X,
  Plus,
  Trash2,
  Eye,
  EyeOff,
  RefreshCw,
  Shield,
  Link2
} from 'lucide-react';
import axios from 'axios';
import toast from 'react-hot-toast';

interface IntegrationCredentialField {
  type: string;
  title: string;
  description: string;
  required: boolean;
  format?: string;
  default?: any;
}

interface IntegrationConfig {
  name: string;
  enabled: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
  has_credentials: boolean;
}

interface Integration {
  id: string;
  name: string;
  description: string;
  icon: string;
  credential_fields: Record<string, IntegrationCredentialField>;
  configured: boolean;
  config_count: number;
  has_default: boolean;
  configs?: IntegrationConfig[];
}

interface IntegrationConfigurationProps {
  onClose?: () => void;
  onSave?: () => void;
}

export function IntegrationConfiguration({ onClose, onSave }: IntegrationConfigurationProps) {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedIntegration, setExpandedIntegration] = useState<string | null>(null);
  const [showCredentials, setShowCredentials] = useState<Record<string, boolean>>({});
  const [editingConfig, setEditingConfig] = useState<Record<string, any>>({});
  const [testingConfig, setTestingConfig] = useState<string | null>(null);
  const [savingConfig, setSavingConfig] = useState<string | null>(null);

  useEffect(() => {
    loadIntegrations();
  }, []);

  const loadIntegrations = async () => {
    try {
      setLoading(true);
      const response = await axios.get('/api/integrations/');
      setIntegrations(response.data.integrations);
    } catch (error) {
      console.error('Failed to load integrations:', error);
      toast.error('Failed to load integrations');
    } finally {
      setLoading(false);
    }
  };

  const refreshIntegrations = async () => {
    try {
      const response = await axios.post('/api/integrations/refresh');
      toast.success('Integrations refreshed');
      await loadIntegrations();
    } catch (error) {
      console.error('Failed to refresh integrations:', error);
      toast.error('Failed to refresh integrations');
    }
  };

  const handleAddConfiguration = (integrationId: string) => {
    setEditingConfig({
      integrationId,
      isNew: true,
      config_name: '',
      credentials: {},
      is_default: false,
      enabled: true
    });
  };

  const handleEditConfiguration = async (integrationId: string, configName: string) => {
    // For editing, we don't load the actual credentials (security)
    // User will need to re-enter them
    setEditingConfig({
      integrationId,
      isNew: false,
      config_name: configName,
      credentials: {},
      is_default: false,
      enabled: true
    });
  };

  const handleSaveConfiguration = async () => {
    const config = editingConfig;
    if (!config.config_name) {
      toast.error('Configuration name is required');
      return;
    }

    setSavingConfig(config.integrationId);
    
    try {
      if (config.isNew) {
        // Create new configuration
        await axios.post(`/api/integrations/${config.integrationId}/configurations`, {
          config_name: config.config_name,
          credentials: config.credentials,
          is_default: config.is_default,
          enabled: config.enabled
        });
        toast.success(`Configuration '${config.config_name}' created`);
      } else {
        // Update existing configuration
        await axios.put(
          `/api/integrations/${config.integrationId}/configurations/${config.config_name}`,
          {
            credentials: Object.keys(config.credentials).length > 0 ? config.credentials : null,
            is_default: config.is_default,
            enabled: config.enabled
          }
        );
        toast.success(`Configuration '${config.config_name}' updated`);
      }
      
      setEditingConfig({});
      await loadIntegrations();
      
      if (onSave) {
        onSave();
      }
    } catch (error: any) {
      console.error('Failed to save configuration:', error);
      toast.error(error.response?.data?.detail || 'Failed to save configuration');
    } finally {
      setSavingConfig(null);
    }
  };

  const handleDeleteConfiguration = async (integrationId: string, configName: string) => {
    if (!confirm(`Delete configuration '${configName}'?`)) {
      return;
    }

    try {
      await axios.delete(`/api/integrations/${integrationId}/configurations/${configName}`);
      toast.success(`Configuration '${configName}' deleted`);
      await loadIntegrations();
    } catch (error) {
      console.error('Failed to delete configuration:', error);
      toast.error('Failed to delete configuration');
    }
  };

  const handleTestConfiguration = async (integrationId: string) => {
    const config = editingConfig;
    if (!config.credentials || Object.keys(config.credentials).length === 0) {
      toast.error('Please enter credentials to test');
      return;
    }

    setTestingConfig(integrationId);
    
    try {
      const response = await axios.post(`/api/integrations/${integrationId}/test`, {
        credentials: config.credentials
      });
      
      if (response.data.success) {
        toast.success(response.data.message);
      } else {
        toast.error(response.data.message);
      }
    } catch (error: any) {
      console.error('Failed to test configuration:', error);
      toast.error(error.response?.data?.detail || 'Failed to test configuration');
    } finally {
      setTestingConfig(null);
    }
  };

  const toggleCredentialVisibility = (fieldName: string) => {
    setShowCredentials(prev => ({
      ...prev,
      [fieldName]: !prev[fieldName]
    }));
  };

  const renderCredentialField = (
    fieldName: string, 
    fieldInfo: IntegrationCredentialField,
    value: string,
    onChange: (value: string) => void
  ) => {
    const isPassword = fieldInfo.format === 'password';
    const showField = showCredentials[fieldName];

    return (
      <div key={fieldName} className="space-y-1">
        <label className="flex items-center justify-between text-sm font-medium text-foreground">
          <span className="flex items-center gap-1">
            {fieldInfo.title}
            {fieldInfo.required && <span className="text-error-500">*</span>}
          </span>
          {isPassword && (
            <button
              type="button"
              onClick={() => toggleCredentialVisibility(fieldName)}
              className="p-1 hover:bg-background-secondary rounded"
            >
              {showField ? <EyeOff size={14} /> : <Eye size={14} />}
            </button>
          )}
        </label>
        <input
          type={isPassword && !showField ? 'password' : 'text'}
          value={value || ''}
          onChange={(e) => onChange(e.target.value)}
          placeholder={fieldInfo.description || `Enter ${fieldInfo.title}`}
          className="w-full px-3 py-2 bg-background border border-border rounded-lg focus:outline-none focus:border-brand-500 text-sm"
        />
      </div>
    );
  };

  const renderIntegrationCard = (integration: Integration) => {
    const isExpanded = expandedIntegration === integration.id;
    const isEditing = editingConfig.integrationId === integration.id;

    return (
      <div key={integration.id} className="bg-background-elevated rounded-lg border border-border overflow-hidden">
        <div 
          className="p-4 flex items-center justify-between cursor-pointer hover:bg-background-secondary transition-colors"
          onClick={() => setExpandedIntegration(isExpanded ? null : integration.id)}
        >
          <div className="flex items-center gap-3">
            <div className="text-2xl">{integration.icon || '🔌'}</div>
            <div>
              <h3 className="font-medium text-foreground">{integration.name}</h3>
              <p className="text-sm text-foreground-muted">{integration.description}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {integration.configured && (
              <div className="flex items-center gap-2">
                <span className="px-2 py-1 bg-success-100 text-success-700 rounded-full text-xs font-medium">
                  {integration.config_count} configured
                </span>
                {integration.has_default && (
                  <span className="px-2 py-1 bg-brand-100 text-brand-700 rounded-full text-xs font-medium">
                    Has default
                  </span>
                )}
              </div>
            )}
            {isExpanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
          </div>
        </div>

        {isExpanded && (
          <div className="border-t border-border">
            {/* Existing Configurations */}
            {integration.configs && integration.configs.length > 0 && (
              <div className="p-4 space-y-2">
                <h4 className="text-sm font-medium text-foreground-secondary mb-3">
                  Existing Configurations
                </h4>
                {integration.configs.map(config => (
                  <div key={config.name} className="flex items-center justify-between p-3 bg-background rounded-lg border border-border">
                    <div className="flex items-center gap-3">
                      <Shield size={16} className="text-foreground-muted" />
                      <div>
                        <span className="font-medium text-sm">{config.name}</span>
                        <div className="flex items-center gap-2 mt-1">
                          {config.is_default && (
                            <span className="px-1.5 py-0.5 bg-brand-100 text-brand-700 rounded text-xs">
                              Default
                            </span>
                          )}
                          {config.enabled ? (
                            <span className="px-1.5 py-0.5 bg-success-100 text-success-700 rounded text-xs">
                              Enabled
                            </span>
                          ) : (
                            <span className="px-1.5 py-0.5 bg-gray-100 text-gray-700 rounded text-xs">
                              Disabled
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleEditConfiguration(integration.id, config.name);
                        }}
                        className="p-1.5 hover:bg-background-secondary rounded-lg transition-colors"
                      >
                        <Settings size={16} />
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteConfiguration(integration.id, config.name);
                        }}
                        className="p-1.5 hover:bg-error-100 hover:text-error-600 rounded-lg transition-colors"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Add/Edit Configuration Form */}
            {isEditing ? (
              <div className="p-4 bg-background-secondary space-y-4">
                <h4 className="text-sm font-medium text-foreground-secondary">
                  {editingConfig.isNew ? 'Add New Configuration' : 'Edit Configuration'}
                </h4>
                
                <div className="space-y-3">
                  {/* Configuration Name */}
                  <div className="space-y-1">
                    <label className="text-sm font-medium text-foreground">
                      Configuration Name <span className="text-error-500">*</span>
                    </label>
                    <input
                      type="text"
                      value={editingConfig.config_name || ''}
                      onChange={(e) => setEditingConfig({
                        ...editingConfig,
                        config_name: e.target.value
                      })}
                      placeholder="e.g., Production, Development"
                      className="w-full px-3 py-2 bg-background border border-border rounded-lg focus:outline-none focus:border-brand-500 text-sm"
                      disabled={!editingConfig.isNew}
                    />
                  </div>

                  {/* Credential Fields */}
                  <div className="space-y-3">
                    {Object.entries(integration.credential_fields).map(([fieldName, fieldInfo]) => 
                      renderCredentialField(
                        fieldName,
                        fieldInfo,
                        editingConfig.credentials?.[fieldName] || '',
                        (value) => setEditingConfig({
                          ...editingConfig,
                          credentials: {
                            ...editingConfig.credentials,
                            [fieldName]: value
                          }
                        })
                      )
                    )}
                  </div>

                  {/* Options */}
                  <div className="flex items-center gap-4">
                    <label className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={editingConfig.is_default || false}
                        onChange={(e) => setEditingConfig({
                          ...editingConfig,
                          is_default: e.target.checked
                        })}
                        className="rounded text-brand-600 focus:ring-brand-500"
                      />
                      <span className="text-sm">Set as default</span>
                    </label>
                    <label className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={editingConfig.enabled !== false}
                        onChange={(e) => setEditingConfig({
                          ...editingConfig,
                          enabled: e.target.checked
                        })}
                        className="rounded text-brand-600 focus:ring-brand-500"
                      />
                      <span className="text-sm">Enabled</span>
                    </label>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex items-center gap-2 pt-2">
                  <button
                    onClick={handleSaveConfiguration}
                    disabled={savingConfig === integration.id}
                    className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50"
                  >
                    {savingConfig === integration.id ? 'Saving...' : 'Save Configuration'}
                  </button>
                  <button
                    onClick={() => handleTestConfiguration(integration.id)}
                    disabled={testingConfig === integration.id}
                    className="px-4 py-2 bg-success-600 hover:bg-success-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50"
                  >
                    {testingConfig === integration.id ? 'Testing...' : 'Test Configuration'}
                  </button>
                  <button
                    onClick={() => setEditingConfig({})}
                    className="px-4 py-2 border border-border hover:bg-background-secondary rounded-lg font-medium text-sm transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div className="p-4 border-t border-border">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleAddConfiguration(integration.id);
                  }}
                  className="flex items-center gap-2 px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-lg font-medium text-sm transition-colors"
                >
                  <Plus size={16} />
                  Add Configuration
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between p-6 border-b border-border">
        <div>
          <h2 className="text-xl font-semibold text-foreground flex items-center gap-2">
            <Link2 size={20} />
            Integration Configuration
          </h2>
          <p className="text-sm text-foreground-muted mt-1">
            Configure API keys and credentials for your integrations
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={refreshIntegrations}
            className="p-2 hover:bg-background-secondary rounded-lg transition-colors"
            title="Refresh integrations"
          >
            <RefreshCw size={18} />
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="p-2 hover:bg-background-secondary rounded-lg transition-colors"
            >
              <X size={18} />
            </button>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-8 w-8 border-2 border-brand-200 border-t-brand-600"></div>
          </div>
        ) : integrations.length === 0 ? (
          <div className="text-center py-12">
            <AlertCircle size={48} className="mx-auto text-foreground-muted mb-4" />
            <h3 className="text-lg font-medium text-foreground mb-2">No Integrations Found</h3>
            <p className="text-foreground-muted">
              No integration nodes have been discovered. Add integration nodes to the system to configure them here.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {integrations.map(renderIntegrationCard)}
          </div>
        )}
      </div>

      {/* Info Footer */}
      <div className="p-4 border-t border-border bg-background-secondary">
        <div className="flex items-start gap-2">
          <AlertCircle size={16} className="text-foreground-muted mt-0.5" />
          <div className="text-sm text-foreground-muted">
            <p>Credentials are stored securely and injected into integration nodes at runtime.</p>
            <p>Configure once, use across all workflows without exposing sensitive data.</p>
          </div>
        </div>
      </div>
    </div>
  );
}