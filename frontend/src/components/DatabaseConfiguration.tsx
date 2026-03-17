import React, { useState, useEffect } from 'react';
import { 
  Database, 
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
  HelpCircle,
  Activity,
  Server
} from 'lucide-react';

export type DatabaseProvider = 'sqlite' | 'postgresql' | 'mysql' | 'existing';

export interface DatabaseSchema {
  name: string;
  description: string;
  tables: string[];
  complexity: 'minimal' | 'standard' | 'advanced';
}

export interface DatabaseProviderConfig {
  provider: DatabaseProvider;
  enabled: boolean;
  connection_string?: string;
  host?: string;
  port?: number;
  database?: string;
  username?: string;
  password?: string;
  schema_type?: string;
  auto_create_schema?: boolean;
  timeout?: number;
  max_connections?: number;
  ssl?: boolean;
  
  // SQLite specific
  file_path?: string;
  
  // Advanced options
  custom_options?: Record<string, any>;
}

interface DatabaseConfigurationProps {
  onClose?: () => void;
  onSave?: (configs: Record<DatabaseProvider, DatabaseProviderConfig>) => void;
}

const PROVIDER_INFO: Record<DatabaseProvider, { name: string; icon: string; color: string; docs: string; description: string }> = {
  sqlite: {
    name: 'SQLite',
    icon: '📁',
    color: 'blue',
    docs: 'https://sqlite.org/docs.html',
    description: 'File-based database, perfect for development and small applications'
  },
  postgresql: {
    name: 'PostgreSQL',
    icon: '🐘',
    color: 'indigo',
    docs: 'https://postgresql.org/docs',
    description: 'Professional database for production applications'
  },
  mysql: {
    name: 'MySQL',
    icon: '🐬',
    color: 'orange',
    docs: 'https://dev.mysql.com/doc',
    description: 'Popular database for web applications'
  },
  existing: {
    name: 'Custom Connection',
    icon: '🔌',
    color: 'gray',
    docs: '#',
    description: 'Connect to an existing database with custom settings'
  }
};

const SCHEMA_TEMPLATES: Record<string, DatabaseSchema> = {
  minimal: {
    name: 'Minimal Schema',
    description: 'Basic conversation storage only',
    tables: ['conversations'],
    complexity: 'minimal'
  },
  standard: {
    name: 'Standard Schema',
    description: 'Conversations with metadata and analytics',
    tables: ['conversations', 'sessions', 'analytics'],
    complexity: 'standard'
  },
  advanced: {
    name: 'Advanced Schema',
    description: 'Full feature set with embeddings and performance tracking',
    tables: ['conversations', 'sessions', 'analytics', 'embeddings', 'performance_metrics'],
    complexity: 'advanced'
  }
};

export function DatabaseConfiguration({ onClose, onSave }: DatabaseConfigurationProps) {
  const [configs, setConfigs] = useState<Record<DatabaseProvider, DatabaseProviderConfig>>({
    sqlite: {
      provider: 'sqlite',
      enabled: false,
      file_path: 'storage/conversations.db',
      schema_type: 'standard',
      auto_create_schema: true,
      timeout: 30
    },
    postgresql: {
      provider: 'postgresql',
      enabled: false,
      host: 'localhost',
      port: 5432,
      schema_type: 'standard',
      auto_create_schema: true,
      timeout: 30,
      max_connections: 10,
      ssl: false
    },
    mysql: {
      provider: 'mysql',
      enabled: false,
      host: 'localhost',
      port: 3306,
      schema_type: 'standard',
      auto_create_schema: true,
      timeout: 30,
      max_connections: 10,
      ssl: false
    },
    existing: {
      provider: 'existing',
      enabled: false,
      schema_type: 'standard',
      auto_create_schema: false,
      timeout: 30
    }
  });

  const [expandedProvider, setExpandedProvider] = useState<DatabaseProvider | null>(null);
  const [showPasswords, setShowPasswords] = useState<Record<DatabaseProvider, boolean>>({
    sqlite: false,
    postgresql: false,
    mysql: false,
    existing: false
  });
  const [testingProvider, setTestingProvider] = useState<DatabaseProvider | null>(null);
  const [testResults, setTestResults] = useState<Record<DatabaseProvider, { success: boolean; message: string; schema_valid?: boolean } | null>>({} as Record<DatabaseProvider, { success: boolean; message: string; schema_valid?: boolean } | null>);
  const [connectionStats, setConnectionStats] = useState<Record<string, any>>({});

  useEffect(() => {
    loadConfigs();
    loadConnectionStats();
  }, []);

  const loadConfigs = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/database/providers');
      const data = await response.json();
      if (data.providers) {
        const configMap: Record<string, DatabaseProviderConfig> = {};
        data.providers.forEach((config: DatabaseProviderConfig) => {
          configMap[config.provider] = config;
        });
        setConfigs(prev => ({ ...prev, ...configMap }));
      }
    } catch (error) {
      console.error('Failed to load database configs:', error);
    }
  };

  const loadConnectionStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/database/stats');
      const data = await response.json();
      setConnectionStats(data.stats || {});
    } catch (error) {
      console.error('Failed to load connection stats:', error);
    }
  };

  const updateConfig = (provider: DatabaseProvider, updates: Partial<DatabaseProviderConfig>) => {
    setConfigs(prev => ({
      ...prev,
      [provider]: { ...prev[provider], ...updates }
    }));
  };

  const togglePasswordVisibility = (provider: DatabaseProvider) => {
    setShowPasswords(prev => ({ ...prev, [provider]: !prev[provider] }));
  };

  const validateConfig = (provider: DatabaseProvider, config: DatabaseProviderConfig): string | null => {
    if (!config.enabled) return null;
    
    switch (provider) {
      case 'sqlite':
        if (!config.file_path?.trim()) return 'Database file path is required';
        break;
      case 'postgresql':
      case 'mysql':
        if (!config.host?.trim()) return 'Host is required';
        if (!config.port || config.port < 1 || config.port > 65535) return 'Valid port is required';
        if (!config.database?.trim()) return 'Database name is required';
        if (!config.username?.trim()) return 'Username is required';
        if (!config.password?.trim()) return 'Password is required';
        break;
      case 'existing':
        if (!config.connection_string?.trim()) return 'Connection string is required';
        try {
          new URL(config.connection_string.replace(/^[^:]+:/, 'http:'));
        } catch {
          return 'Invalid connection string format';
        }
        break;
    }
    return null;
  };

  const buildConnectionString = (provider: DatabaseProvider, config: DatabaseProviderConfig): string => {
    switch (provider) {
      case 'sqlite':
        return `sqlite:///${config.file_path}`;
      case 'postgresql':
        return `postgresql://${config.username}:${config.password}@${config.host}:${config.port}/${config.database}`;
      case 'mysql':
        return `mysql://${config.username}:${config.password}@${config.host}:${config.port}/${config.database}`;
      case 'existing':
        return config.connection_string || '';
      default:
        return '';
    }
  };

  const testProvider = async (provider: DatabaseProvider) => {
    const config = configs[provider];
    
    const validationError = validateConfig(provider, config);
    if (validationError) {
      setTestResults(prev => ({
        ...prev,
        [provider]: {
          success: false,
          message: validationError
        }
      }));
      return;
    }

    setTestingProvider(provider);
    setTestResults(prev => ({ ...prev, [provider]: null }));

    try {
      const connectionString = buildConnectionString(provider, config);
      const response = await fetch('http://localhost:8000/api/database/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          provider, 
          config: { ...config, connection_string: connectionString }
        })
      });

      const result = await response.json();
      setTestResults(prev => ({
        ...prev,
        [provider]: {
          success: result.success,
          message: result.message || (result.success ? 'Connection successful' : 'Connection failed'),
          schema_valid: result.schema_valid
        }
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        [provider]: {
          success: false,
          message: `Network error: ${error instanceof Error ? error.message : 'Unknown error'}`
        }
      }));
    } finally {
      setTestingProvider(null);
    }
  };

  const saveConfigs = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/database/providers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ providers: Object.values(configs) })
      });

      if (response.ok) {
        onSave?.(configs);
        onClose?.();
      }
    } catch (error) {
      console.error('Failed to save database configs:', error);
    }
  };

  const renderProviderConfig = (provider: DatabaseProvider) => {
    const config = configs[provider];
    const info = PROVIDER_INFO[provider];
    const testResult = testResults[provider];
    const stats = connectionStats[provider];

    return (
      <div key={provider} className="border border-border rounded-lg mb-4 overflow-hidden bg-background-elevated">
        <div
          className={`flex items-center justify-between p-4 cursor-pointer hover:bg-background-secondary transition-colors ${
            config.enabled ? 'bg-background-secondary' : ''
          }`}
          onClick={() => setExpandedProvider(expandedProvider === provider ? null : provider)}
        >
          <div className="flex items-center space-x-3">
            <span className="text-2xl">{info.icon}</span>
            <div>
              <h3 className="font-semibold text-foreground">{info.name}</h3>
              <p className="text-sm text-foreground-secondary">{info.description}</p>
              {stats && (
                <div className="text-xs text-foreground-secondary mt-1">
                  {stats.total_connections} connections • {stats.total_queries} queries
                </div>
              )}
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            <label className="relative inline-flex items-center cursor-pointer" onClick={e => e.stopPropagation()}>
              <input
                type="checkbox"
                checked={config.enabled}
                onChange={(e) => updateConfig(provider, { enabled: e.target.checked })}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-background-tertiary peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-brand-500/20 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-border after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600 dark:bg-gray-700 dark:peer-checked:bg-brand-500"></div>
            </label>
            
            {expandedProvider === provider ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
          </div>
        </div>

        {expandedProvider === provider && (
          <div className="border-t border-border p-4 space-y-4 bg-background">
            {/* Provider-specific configuration forms will be rendered here */}
            {renderProviderForm(provider, config)}
            
            {/* Test Connection */}
            <div className="flex items-center justify-between pt-4 border-t border-border">
              <div className="flex items-center space-x-2">
                {testResult && (
                  <div className={`flex items-center space-x-2 text-sm ${
                    testResult.success 
                      ? 'text-success-600 dark:text-success-400' 
                      : 'text-error-600 dark:text-error-400'
                  }`}>
                    {testResult.success ? <Check size={16} /> : <X size={16} />}
                    <span>{testResult.message}</span>
                    {testResult.schema_valid !== undefined && (
                      <span className="text-xs">
                        • Schema: {testResult.schema_valid ? 'Valid' : 'Invalid'}
                      </span>
                    )}
                  </div>
                )}
              </div>
              
              <button
                onClick={() => testProvider(provider)}
                disabled={testingProvider === provider || !config.enabled}
                className="px-4 py-2 text-sm bg-background-secondary text-foreground rounded-md hover:bg-background-tertiary disabled:opacity-50 border border-border transition-colors"
              >
                {testingProvider === provider ? 'Testing...' : 'Test Connection'}
              </button>
            </div>
          </div>
        )}
      </div>
    );
  };

  const renderProviderForm = (provider: DatabaseProvider, config: DatabaseProviderConfig) => {
    switch (provider) {
      case 'sqlite':
        return renderSQLiteForm(config);
      case 'postgresql':
      case 'mysql':
        return renderServerForm(provider, config);
      case 'existing':
        return renderExistingForm(config);
      default:
        return null;
    }
  };

  const renderSQLiteForm = (config: DatabaseProviderConfig) => (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-foreground mb-1">
          Database File Path
        </label>
        <input
          type="text"
          value={config.file_path || ''}
          onChange={(e) => updateConfig('sqlite', { file_path: e.target.value })}
          placeholder="storage/conversations.db"
          className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
        />
      </div>
      {renderSchemaSelection(config)}
    </div>
  );

  const renderServerForm = (provider: DatabaseProvider, config: DatabaseProviderConfig) => (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-foreground mb-1">Host</label>
          <input
            type="text"
            value={config.host || ''}
            onChange={(e) => updateConfig(provider, { host: e.target.value })}
            placeholder="localhost"
            className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-foreground mb-1">Port</label>
          <input
            type="number"
            value={config.port || ''}
            onChange={(e) => updateConfig(provider, { port: parseInt(e.target.value) })}
            placeholder={provider === 'postgresql' ? '5432' : '3306'}
            className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
          />
        </div>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-foreground mb-1">Database Name</label>
        <input
          type="text"
          value={config.database || ''}
          onChange={(e) => updateConfig(provider, { database: e.target.value })}
          placeholder="agentbuilder"
          className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
        />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-foreground mb-1">Username</label>
          <input
            type="text"
            value={config.username || ''}
            onChange={(e) => updateConfig(provider, { username: e.target.value })}
            placeholder="username"
            className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-foreground mb-1">Password</label>
          <div className="relative">
            <input
              type={showPasswords[provider] ? 'text' : 'password'}
              value={config.password || ''}
              onChange={(e) => updateConfig(provider, { password: e.target.value })}
              placeholder="password"
              className="w-full px-3 py-2 pr-10 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
            />
            <button
              type="button"
              onClick={() => togglePasswordVisibility(provider)}
              className="absolute right-2 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600 p-1"
            >
              {showPasswords[provider] ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>
      </div>

      {renderSchemaSelection(config)}
      {renderAdvancedSettings(provider, config)}
    </div>
  );

  const renderExistingForm = (config: DatabaseProviderConfig) => (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-foreground mb-1">
          Connection String
        </label>
        <input
          type="text"
          value={config.connection_string || ''}
          onChange={(e) => updateConfig('existing', { connection_string: e.target.value })}
          placeholder="postgresql://user:pass@host:port/db or sqlite:///path/to/db.db"
          className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
        />
      </div>
      {renderSchemaSelection(config)}
    </div>
  );

  const renderSchemaSelection = (config: DatabaseProviderConfig) => (
    <div>
      <label className="block text-sm font-medium text-foreground mb-2">Schema Template</label>
      <div className="space-y-2">
        {Object.entries(SCHEMA_TEMPLATES).map(([key, schema]) => (
          <label key={key} className="flex items-start space-x-2 cursor-pointer">
            <input
              type="radio"
              name="schema_type"
              value={key}
              checked={config.schema_type === key}
              onChange={(e) => updateConfig(config.provider, { schema_type: e.target.value })}
              className="mt-1"
            />
            <div>
              <div className="font-medium text-foreground">{schema.name}</div>
              <div className="text-sm text-foreground-secondary">{schema.description}</div>
              <div className="text-xs text-foreground-secondary">
                Tables: {schema.tables.join(', ')}
              </div>
            </div>
          </label>
        ))}
      </div>
      
      <label className="flex items-center space-x-2 mt-3">
        <input
          type="checkbox"
          checked={config.auto_create_schema || false}
          onChange={(e) => updateConfig(config.provider, { auto_create_schema: e.target.checked })}
        />
        <span className="text-sm text-foreground">Automatically create schema if it doesn't exist</span>
      </label>
    </div>
  );

  const renderAdvancedSettings = (provider: DatabaseProvider, config: DatabaseProviderConfig) => (
    <details className="border-t border-border pt-4">
      <summary className="cursor-pointer text-sm font-medium text-foreground mb-2">
        Advanced Settings
      </summary>
      <div className="space-y-3 mt-3">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Timeout (seconds)
            </label>
            <input
              type="number"
              value={config.timeout || 30}
              onChange={(e) => updateConfig(provider, { timeout: parseInt(e.target.value) })}
              min="1"
              max="300"
              className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-foreground mb-1">
              Max Connections
            </label>
            <input
              type="number"
              value={config.max_connections || 10}
              onChange={(e) => updateConfig(provider, { max_connections: parseInt(e.target.value) })}
              min="1"
              max="100"
              className="w-full px-3 py-2 border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 bg-background text-foreground"
            />
          </div>
        </div>

        {(provider === 'postgresql' || provider === 'mysql') && (
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={config.ssl || false}
              onChange={(e) => updateConfig(provider, { ssl: e.target.checked })}
            />
            <span className="text-sm text-foreground">Use SSL connection</span>
          </label>
        )}
      </div>
    </details>
  );

  return (
    <div className="flex flex-col h-full bg-background rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex justify-between items-center p-5 border-b border-border bg-background-elevated">
        <div className="flex items-center space-x-3">
          <Database size={24} className="text-brand-500" />
          <h2 className="text-xl font-semibold text-foreground">Database Configuration</h2>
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
              <p className="font-medium mb-1">Configure your database connections</p>
              <p>
                Set up database storage for conversations, analytics, and agent memory.
                Your credentials are stored securely and used only for database operations.
              </p>
            </div>
          </div>
        </div>

        <div className="space-y-2">
          {Object.keys(configs).map(provider => renderProviderConfig(provider as DatabaseProvider))}
        </div>
      </div>

      {/* Footer */}
      <div className="flex justify-end gap-3 p-5 border-t border-border bg-background-secondary">
        <button
          onClick={() => onClose?.()}
          className="px-4 py-2 text-foreground-secondary bg-background hover:bg-background-tertiary border border-border rounded-md transition-colors"
        >
          Cancel
        </button>
        <button
          onClick={saveConfigs}
          className="px-4 py-2 bg-brand-500 text-white rounded-md hover:bg-brand-600 transition-colors"
        >
          Save Configuration
        </button>
      </div>
    </div>
  );
}