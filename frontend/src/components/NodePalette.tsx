import React, { useState, useMemo } from 'react';
import { NodeDefinition } from '../types';
import { useWorkflowStore } from '../store/workflowStore';
import { 
  FiSearch, 
  FiChevronDown, 
  FiChevronRight, 
  FiX,
  FiZap,
  FiPlay,
  FiGitBranch,
  FiRefreshCw,
  FiLink,
  FiDownload
} from 'react-icons/fi';
import clsx from 'clsx';
import { FaBrain } from 'react-icons/fa';




const CategoryIcons: Record<string, React.ComponentType<{ size?: number }>> = {
  trigger: FiZap,
  action: FiPlay,
  logic: FiGitBranch,
  transform: FiRefreshCw,
  integration: FiLink,
  output: FiDownload,
  agent_core: FaBrain,
};

const CategoryColors: Record<string, string> = {
  trigger: 'node-trigger',
  action: 'node-action',
  logic: 'node-logic',
  transform: 'node-transform',
  integration: 'node-integration',
  output: 'node-output',
  agent_core: 'node-agent_core',
};

const NodePalette: React.FC = () => {
  const { nodeCategories } = useWorkflowStore();
  const [searchTerm, setSearchTerm] = useState('');
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(
    new Set(['trigger', 'action', 'agent_core'])
  );
  
  const onDragStart = (event: React.DragEvent, nodeType: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.effectAllowed = 'move';
  };
  
  const toggleCategory = (category: string) => {
    setExpandedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(category)) {
        next.delete(category);
      } else {
        next.add(category);
      }
      return next;
    });
  };

  const clearSearch = () => {
    setSearchTerm('');
  };
  
  const filteredCategories = useMemo(() => {
    return Object.entries(nodeCategories).reduce(
      (acc, [category, nodes]) => {
        const filtered = nodes.filter((node: NodeDefinition) =>
          node.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
          node.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
          category.toLowerCase().includes(searchTerm.toLowerCase())
        );
        if (filtered.length > 0) {
          acc[category] = filtered;
        }
        return acc;
      },
      {} as Record<string, NodeDefinition[]>
    );
  }, [nodeCategories, searchTerm]);

  const totalNodes = useMemo(() => {
    return Object.values(filteredCategories).reduce((sum, nodes) => sum + nodes.length, 0);
  }, [filteredCategories]);
  
  return (
    <div className="w-72 bg-background-elevated border-r border-border flex flex-col h-full" role="region" aria-label="Node palette">
      <div className="p-5 border-b border-border">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-foreground">Node Library</h2>
          <div className="text-xs text-foreground-muted bg-background-secondary px-2 py-1 rounded-md" aria-live="polite">
            {totalNodes} nodes
          </div>
        </div>
        
        {/* Enhanced Search */}
        <div className="relative">
          <FiSearch className="absolute left-3 top-1/2 transform -translate-y-1/2 text-foreground-muted" size={16} aria-hidden="true" />
          <input
            type="text"
            placeholder="Search nodes and categories..."
            className="form-input w-full pl-9 pr-9 py-2.5 text-sm rounded-lg transition-all duration-200"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            aria-label="Search nodes"
            aria-describedby="search-results"
          />
          {searchTerm && (
            <button
              onClick={clearSearch}
              className="absolute right-3 top-1/2 transform -translate-y-1/2 text-foreground-muted hover:text-foreground transition-colors"
              aria-label="Clear search"
            >
              <FiX size={16} />
            </button>
          )}
        </div>

        {searchTerm && (
          <div id="search-results" className="mt-3 text-xs text-foreground-muted" aria-live="polite">
            {totalNodes > 0 ? `Found ${totalNodes} matching nodes` : 'No matching nodes found'}
          </div>
        )}
      </div>
      
      <div className="flex-1 overflow-y-auto">
        {Object.entries(filteredCategories).length === 0 ? (
          <div className="p-6 text-center">
            <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-background-secondary flex items-center justify-center">
              <FiSearch className="text-foreground-muted" size={20} />
            </div>
            <p className="text-sm text-foreground-secondary mb-1">No results found</p>
            <p className="text-xs text-foreground-muted">Try adjusting your search terms</p>
          </div>
        ) : (
          Object.entries(filteredCategories).map(([category, nodes]) => {
            const isExpanded = expandedCategories.has(category);
            const CategoryIcon = CategoryIcons[category] || FiPlay;
            
            return (
              <div key={category} className="border-b border-border/50 last:border-b-0">
                <button
                  onClick={() => toggleCategory(category)}
                  className="w-full px-5 py-3 text-left hover:bg-background-secondary transition-colors focus:outline-none focus:bg-background-secondary group"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className="flex items-center space-x-2">
                        {isExpanded ? (
                          <FiChevronDown size={14} className="text-foreground-muted group-hover:text-foreground transition-colors" />
                        ) : (
                          <FiChevronRight size={14} className="text-foreground-muted group-hover:text-foreground transition-colors" />
                        )}
                        <CategoryIcon size={16} />
                      </div>
                      <span className="font-medium text-foreground capitalize">
                        {category.replace('_', ' ')}
                      </span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <span className="text-xs text-foreground-muted bg-background-tertiary px-2 py-0.5 rounded-full">
                        {nodes.length}
                      </span>
                    </div>
                  </div>
                </button>
                
                {isExpanded && (
                  <div className="px-3 pb-3 animate-slide-down">
                    <div className="space-y-1">
                      {nodes.map((node: NodeDefinition) => (
                        <div
                          key={node.id}
                          draggable
                          onDragStart={(e) => onDragStart(e, node.id)}
                          className={clsx(
                            'group p-3 rounded-lg cursor-move border border-border/50 bg-background transition-all duration-200',
                            'hover:border-border-focus hover:shadow-sm hover:-translate-y-0.5',
                            'active:scale-95 active:shadow-none',
                            CategoryColors[category] || 'bg-background'
                          )}
                        >
                          <div className="flex items-start space-x-3">
                            <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-background-elevated border border-border/50 flex items-center justify-center group-hover:border-border-focus transition-colors">
                              <span className="text-lg">{node.icon}</span>
                            </div>
                            <div className="flex-1 min-w-0">
                              <div className="font-medium text-sm text-foreground truncate group-hover:text-brand-700 transition-colors">
                                {node.name}
                              </div>
                              <div className="text-xs text-foreground-secondary mt-0.5 line-clamp-2 leading-relaxed">
                                {node.description}
                              </div>
                              {/* Node meta info */}
                              <div className="flex items-center mt-2 space-x-2">
                                {node.config?.examples && node.config.examples.length > 0 && (
                                  <div className="text-xs text-foreground-muted bg-background-secondary px-1.5 py-0.5 rounded">
                                    {node.config.examples.length} examples
                                  </div>
                                )}
                                <div className="text-xs text-foreground-muted bg-background-secondary px-1.5 py-0.5 rounded capitalize">
                                  {category.replace('_', ' ')}
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
      
      {/* Footer with quick actions */}
      <div className="p-4 border-t border-border bg-background-secondary/50">
        <div className="flex items-center justify-between text-xs text-foreground-muted">
          <span>Drag nodes to canvas</span>
          <div className="flex items-center space-x-1">
            <kbd className="px-1.5 py-0.5 bg-background border border-border rounded text-xs">⌘</kbd>
            <span>+</span>
            <kbd className="px-1.5 py-0.5 bg-background border border-border rounded text-xs">K</kbd>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NodePalette;