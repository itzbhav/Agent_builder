import React, { useState, useEffect } from 'react';
import { FiPlus, FiTrash2, FiCopy, FiCheck, FiInfo, FiZap, FiList, FiGitBranch } from 'react-icons/fi';
import clsx from 'clsx';

interface RouteConfigurationPanelProps {
  config: Record<string, any>;
  onChange: (config: Record<string, any>) => void;
  connectedNodes?: Array<{ id: string; type: string; label: string }>;
}

const ROUTING_TEMPLATES = {
  crud_operations: {
    name: 'CRUD Operations',
    icon: '📝',
    description: 'Create, Read, Update, Delete operations'
  },
  conversational: {
    name: 'Conversational',
    icon: '💬',
    description: 'Chat and conversation routing'
  },
  task_automation: {
    name: 'Task Automation',
    icon: '⚙️',
    description: 'Automated task routing'
  },
  data_processing: {
    name: 'Data Processing',
    icon: '📊',
    description: 'Data import, export, and analysis'
  },
  notification_system: {
    name: 'Notifications',
    icon: '🔔',
    description: 'Email, Slack, SMS routing'
  }
};

export const RouteConfigurationPanel: React.FC<RouteConfigurationPanelProps> = ({
  config,
  onChange,
  connectedNodes = []
}) => {
  const [routingMode, setRoutingMode] = useState(config.routing_mode || 'direct_tool');
  const [selectedTemplate, setSelectedTemplate] = useState(config.routing_template || 'none');
  const [customRoutes, setCustomRoutes] = useState<Record<string, string[]>>(config.routes || {});
  const [newRouteName, setNewRouteName] = useState('');
  const [newKeyword, setNewKeyword] = useState('');
  const [copiedRoute, setCopiedRoute] = useState<string | null>(null);

  useEffect(() => {
    onChange({
      ...config,
      routing_mode: routingMode,
      routing_template: selectedTemplate,
      routes: customRoutes
    });
  }, [routingMode, selectedTemplate, customRoutes]);

  const addRoute = () => {
    if (newRouteName && !customRoutes[newRouteName]) {
      setCustomRoutes({
        ...customRoutes,
        [newRouteName]: []
      });
      setNewRouteName('');
    }
  };

  const deleteRoute = (routeName: string) => {
    const updated = { ...customRoutes };
    delete updated[routeName];
    setCustomRoutes(updated);
  };

  const addKeywordToRoute = (routeName: string) => {
    if (newKeyword && !customRoutes[routeName].includes(newKeyword)) {
      setCustomRoutes({
        ...customRoutes,
        [routeName]: [...customRoutes[routeName], newKeyword]
      });
      setNewKeyword('');
    }
  };

  const removeKeywordFromRoute = (routeName: string, keyword: string) => {
    setCustomRoutes({
      ...customRoutes,
      [routeName]: customRoutes[routeName].filter(k => k !== keyword)
    });
  };

  const copyRouteToClipboard = (routeName: string) => {
    const routeData = { [routeName]: customRoutes[routeName] };
    navigator.clipboard.writeText(JSON.stringify(routeData, null, 2));
    setCopiedRoute(routeName);
    setTimeout(() => setCopiedRoute(null), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Routing Mode Selection */}
      <div>
        <label className="block text-sm font-medium text-foreground mb-3">
          Routing Mode
        </label>
        <div className="grid grid-cols-2 gap-2">
          <button
            onClick={() => setRoutingMode('direct_tool')}
            className={clsx(
              'px-4 py-3 rounded-lg border transition-all text-left',
              routingMode === 'direct_tool'
                ? 'bg-brand-50 border-brand-300 text-brand-700'
                : 'bg-background border-border hover:bg-background-secondary'
            )}
          >
            <div className="flex items-center space-x-2">
              <FiZap className="text-lg" />
              <div>
                <div className="font-medium">Direct Tool</div>
                <div className="text-xs text-foreground-secondary">LLM decides</div>
              </div>
            </div>
          </button>
          
          <button
            onClick={() => setRoutingMode('auto_detect')}
            className={clsx(
              'px-4 py-3 rounded-lg border transition-all text-left',
              routingMode === 'auto_detect'
                ? 'bg-brand-50 border-brand-300 text-brand-700'
                : 'bg-background border-border hover:bg-background-secondary'
            )}
          >
            <div className="flex items-center space-x-2">
              <FiGitBranch className="text-lg" />
              <div>
                <div className="font-medium">Auto-Detect</div>
                <div className="text-xs text-foreground-secondary">Keyword matching</div>
              </div>
            </div>
          </button>
          
          <button
            onClick={() => setRoutingMode('template')}
            className={clsx(
              'px-4 py-3 rounded-lg border transition-all text-left',
              routingMode === 'template'
                ? 'bg-brand-50 border-brand-300 text-brand-700'
                : 'bg-background border-border hover:bg-background-secondary'
            )}
          >
            <div className="flex items-center space-x-2">
              <FiList className="text-lg" />
              <div>
                <div className="font-medium">Template</div>
                <div className="text-xs text-foreground-secondary">Use preset patterns</div>
              </div>
            </div>
          </button>
          
          <button
            onClick={() => setRoutingMode('manual')}
            className={clsx(
              'px-4 py-3 rounded-lg border transition-all text-left',
              routingMode === 'manual'
                ? 'bg-brand-50 border-brand-300 text-brand-700'
                : 'bg-background border-border hover:bg-background-secondary'
            )}
          >
            <div className="flex items-center space-x-2">
              <FiGitBranch className="text-lg" />
              <div>
                <div className="font-medium">Manual</div>
                <div className="text-xs text-foreground-secondary">Custom routes</div>
              </div>
            </div>
          </button>
          
          <button
            onClick={() => setRoutingMode('hybrid')}
            className={clsx(
              'px-4 py-3 rounded-lg border transition-all text-left',
              routingMode === 'hybrid'
                ? 'bg-brand-50 border-brand-300 text-brand-700'
                : 'bg-background border-border hover:bg-background-secondary'
            )}
          >
            <div className="flex items-center space-x-2">
              <FiGitBranch className="text-lg" />
              <div>
                <div className="font-medium">Hybrid</div>
                <div className="text-xs text-foreground-secondary">Auto + Custom</div>
              </div>
            </div>
          </button>
        </div>
      </div>

      {/* Template Selection (if template mode) */}
      {routingMode === 'template' && (
        <div>
          <label className="block text-sm font-medium text-foreground mb-3">
            Select Template
          </label>
          <div className="space-y-2">
            {Object.entries(ROUTING_TEMPLATES).map(([key, template]) => (
              <button
                key={key}
                onClick={() => setSelectedTemplate(key)}
                className={clsx(
                  'w-full px-4 py-3 rounded-lg border transition-all text-left',
                  selectedTemplate === key
                    ? 'bg-brand-50 border-brand-300'
                    : 'bg-background border-border hover:bg-background-secondary'
                )}
              >
                <div className="flex items-center space-x-3">
                  <span className="text-2xl">{template.icon}</span>
                  <div>
                    <div className="font-medium text-foreground">{template.name}</div>
                    <div className="text-xs text-foreground-secondary">{template.description}</div>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Connected Nodes Preview */}
      {(routingMode === 'auto_detect' || routingMode === 'direct_tool') && connectedNodes.length > 0 && (
        <div>
          <label className="block text-sm font-medium text-foreground mb-3">
            <FiInfo className="inline mr-1" />
            Connected Nodes (Available Tools)
          </label>
          <div className="bg-background-secondary rounded-lg p-3 space-y-2">
            {connectedNodes.map(node => (
              <div key={node.id} className="flex items-center justify-between">
                <span className="text-sm text-foreground">{node.label || node.type}</span>
                <span className="text-xs text-foreground-muted bg-background px-2 py-1 rounded">
                  {node.type}
                </span>
              </div>
            ))}
          </div>
          <p className="text-xs text-foreground-secondary mt-2">
            {routingMode === 'direct_tool' 
              ? 'The LLM will route to these tools based on user intent'
              : 'Routes will be automatically generated based on these connected nodes'}
          </p>
        </div>
      )}

      {/* Custom Routes Editor (for manual and hybrid modes) */}
      {(routingMode === 'manual' || routingMode === 'hybrid') && (
        <div>
          <label className="block text-sm font-medium text-foreground mb-3">
            Custom Routes
          </label>
          
          {/* Add New Route */}
          <div className="flex space-x-2 mb-4">
            <input
              type="text"
              value={newRouteName}
              onChange={(e) => setNewRouteName(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && addRoute()}
              placeholder="Enter route name..."
              className="form-input flex-1 px-3 py-2 rounded-lg"
            />
            <button
              onClick={addRoute}
              className="btn-primary px-4 py-2 rounded-lg"
              disabled={!newRouteName}
            >
              <FiPlus className="inline" /> Add Route
            </button>
          </div>

          {/* List of Routes */}
          <div className="space-y-3">
            {Object.entries(customRoutes).map(([routeName, keywords]) => (
              <div key={routeName} className="bg-background-secondary rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium text-foreground">{routeName}</span>
                  <div className="flex space-x-1">
                    <button
                      onClick={() => copyRouteToClipboard(routeName)}
                      className="p-1.5 hover:bg-background rounded transition-colors"
                      title="Copy route"
                    >
                      {copiedRoute === routeName ? (
                        <FiCheck className="text-success-600" />
                      ) : (
                        <FiCopy className="text-foreground-secondary" />
                      )}
                    </button>
                    <button
                      onClick={() => deleteRoute(routeName)}
                      className="p-1.5 hover:bg-background rounded transition-colors"
                      title="Delete route"
                    >
                      <FiTrash2 className="text-error-600" />
                    </button>
                  </div>
                </div>
                
                {/* Keywords */}
                <div className="flex flex-wrap gap-1 mb-2">
                  {keywords.map(keyword => (
                    <span
                      key={keyword}
                      className="inline-flex items-center px-2 py-1 bg-background rounded text-xs"
                    >
                      {keyword}
                      <button
                        onClick={() => removeKeywordFromRoute(routeName, keyword)}
                        className="ml-1 text-foreground-muted hover:text-error-600"
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </div>
                
                {/* Add Keyword */}
                <div className="flex space-x-1">
                  <input
                    type="text"
                    placeholder="Add keyword..."
                    className="form-input flex-1 px-2 py-1 text-sm rounded"
                    onKeyPress={(e) => {
                      if (e.key === 'Enter') {
                        const input = e.target as HTMLInputElement;
                        if (input.value) {
                          setCustomRoutes({
                            ...customRoutes,
                            [routeName]: [...keywords, input.value]
                          });
                          input.value = '';
                        }
                      }
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Info Box */}
      <div className="bg-info-50 border border-info-200 rounded-lg p-3">
        <div className="flex items-start space-x-2">
          <FiInfo className="text-info-600 mt-0.5" />
          <div className="text-sm text-info-700">
            <div className="font-medium mb-1">Routing Mode Tips:</div>
            <ul className="space-y-1 text-xs">
              <li>• <strong>Direct Tool:</strong> Uses LLM's tool selection directly (recommended)</li>
              <li>• <strong>Auto-Detect:</strong> Discovers routes using keyword matching</li>
              <li>• <strong>Template:</strong> Use pre-built patterns for common use cases</li>
              <li>• <strong>Manual:</strong> Full control over route definitions</li>
              <li>• <strong>Hybrid:</strong> Combines auto-detection with custom routes</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};