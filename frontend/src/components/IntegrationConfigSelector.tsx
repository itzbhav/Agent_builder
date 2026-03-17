import React, { useState, useEffect, useRef } from 'react';
import { ChevronDown, Key, Settings, AlertCircle, Check, Shield, Zap } from 'lucide-react';
import axios from 'axios';
import { useWorkflowStore } from '../store/workflowStore';

interface ConfigOption {
  value: string;
  label: string;
  description: string;
  type: 'manual' | 'auto' | 'specific';
  is_default?: boolean;
  default_config?: string;
}

interface IntegrationConfigSelectorProps {
  integrationId: string;
  currentValue?: string;
  onChange: (value: string) => void;
  nodeType: string;
  onOpenIntegrationConfig?: () => void;
  nodeConfig?: Record<string, any>;
}

export function IntegrationConfigSelector({ 
  integrationId, 
  currentValue = '', 
  onChange,
  nodeType,
  onOpenIntegrationConfig,
  nodeConfig = {}
}: IntegrationConfigSelectorProps) {
  const [options, setOptions] = useState<ConfigOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [isOpen, setIsOpen] = useState(false);
  const [hasConfigs, setHasConfigs] = useState(false);
  const [hasManualCredentials, setHasManualCredentials] = useState(false);
  const hasSetManualRef = useRef(false);

  useEffect(() => {
    loadConfigurations();
  }, [integrationId]);

  // Trigger validation when credential configuration issues are detected
  useEffect(() => {
    const hasConfigurationIssue = !currentValue && !hasManualCredentials;
    if (hasConfigurationIssue) {
      // Trigger store validation to ensure canvas node shows error indicators
      const { validateWorkflow } = useWorkflowStore.getState();
      validateWorkflow();
    }
  }, [currentValue, hasManualCredentials]);

  // Check if node has manual credentials configured and auto-set to manual mode
  useEffect(() => {
    const credentialFields = ['api_token', 'api_key', 'api_secret', 'access_token', 'bot_token', 'api_credentials'];
    const hasCredentials = credentialFields.some(field => {
      const value = nodeConfig[field];
      return value && value !== '' && value !== null && value !== undefined;
    });
    
    setHasManualCredentials(hasCredentials);
    
    // Only auto-set once and only if we have credentials but no current selection
    if (hasCredentials && !currentValue && !hasSetManualRef.current) {
      console.log(`[IntegrationConfigSelector] Auto-setting to manual mode for integration ${integrationId} - found credentials:`, 
        credentialFields.filter(field => nodeConfig[field]));
      hasSetManualRef.current = true;
      onChange('__manual__');
    }
    
    // Reset the ref if current value is set (user made a choice)
    if (currentValue) {
      hasSetManualRef.current = false;
    }
  }, [nodeConfig, currentValue, integrationId, onChange]);

  const loadConfigurations = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/integrations/${integrationId}/available-configs`);
      setOptions(response.data.options || []);
      setHasConfigs(response.data.has_configs);
    } catch (error) {
      console.error('Failed to load integration configurations:', error);
      // Fallback to manual option only
      setOptions([{
        value: '__manual__',
        label: '🔧 Manual Configuration',
        description: 'Enter credentials directly',
        type: 'manual'
      }]);
      setHasConfigs(false);
    } finally {
      setLoading(false);
    }
  };

  const selectedOption = options.find(opt => opt.value === currentValue) || options[0];

  const getStatusIcon = () => {
    if (!selectedOption) return null;
    
    switch (selectedOption.type) {
      case 'manual':
        return <Settings className="w-4 h-4 text-foreground-muted" />;
      case 'auto':
        return <Shield className="w-4 h-4 text-success-500" />;
      case 'specific':
        return <Key className="w-4 h-4 text-brand-500" />;
      default:
        return null;
    }
  };


  if (loading) {
    return (
      <div className="animate-pulse">
        <div className="h-10 bg-background-secondary rounded-lg"></div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <label className="block text-sm font-medium text-foreground">
        Credential Configuration
      </label>
      

      {/* Dropdown Selector */}
      <div className="relative">
        <button
          type="button"
          onClick={() => setIsOpen(!isOpen)}
          className="w-full px-3 py-2.5 bg-background border border-border rounded-lg flex items-center justify-between hover:border-border-focus focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-colors"
        >
          <div className="flex items-center gap-2">
            {getStatusIcon()}
            <span className={`text-sm ${selectedOption ? 'text-foreground' : 'text-foreground-muted'}`}>
              {selectedOption?.label || 'Select credential configuration...'}
            </span>
          </div>
          <ChevronDown className={`w-4 h-4 text-foreground-muted transition-transform ${isOpen ? 'rotate-180' : ''}`} />
        </button>

        {/* Dropdown Menu */}
        {isOpen && (
          <div className="absolute z-10 w-full mt-1 bg-background-elevated border border-border rounded-lg shadow-lg overflow-hidden">
            {options.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => {
                  onChange(option.value);
                  setIsOpen(false);
                }}
                className={`w-full px-3 py-2.5 text-left flex items-start gap-2 transition-colors ${
                  option.value === currentValue 
                    ? 'bg-brand-100 text-brand-900' 
                    : 'hover:bg-background-secondary text-foreground'
                }`}
              >
                <div className="mt-0.5">
                  {option.type === 'manual' && <Settings className="w-4 h-4 text-foreground-muted" />}
                  {option.type === 'auto' && <Shield className="w-4 h-4 text-success-500" />}
                  {option.type === 'specific' && <Key className="w-4 h-4 text-brand-500" />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">
                    {option.label}
                  </div>
                  {option.description && (
                    <div className="text-xs text-foreground-muted mt-0.5">
                      {option.description}
                    </div>
                  )}
                </div>
                {option.value === currentValue && (
                  <Check className="w-4 h-4 text-brand-600 mt-0.5 flex-shrink-0" />
                )}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Validation Warning */}
      {!currentValue && !hasManualCredentials && (
        <div className="flex items-start gap-2 p-3 bg-error-50 border border-error-200 rounded-lg">
          <AlertCircle className="w-4 h-4 text-error-600 mt-0.5 flex-shrink-0" />
          <div className="text-xs text-error-800">
            <div className="font-medium mb-1">Configuration Required</div>
            Please select how to provide credentials for this integration.
          </div>
        </div>
      )}


      {/* Help Text */}
      <div className="flex items-center justify-between">
        <div className="flex-1">
          {!hasConfigs && (
            <div className="flex items-start gap-2 p-3 bg-warning-50 border border-warning-200 rounded-lg">
              <AlertCircle className="w-4 h-4 text-warning-600 mt-0.5 flex-shrink-0" />
              <div className="text-xs text-warning-800">
                No centralized configurations available.
              </div>
            </div>
          )}
        </div>
        
        {/* Quick Link to Integration Config */}
        <button 
          onClick={(e) => {
            e.preventDefault();
            onOpenIntegrationConfig?.();
          }}
          className="text-xs text-brand-600 hover:text-brand-700 underline decoration-1 underline-offset-2 hover:decoration-2 transition-all ml-3 flex-shrink-0"
        >
          Manage Integrations
        </button>
      </div>
    </div>
  );
}