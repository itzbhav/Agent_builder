import React, { useEffect, useState, useMemo } from 'react';
import { Toaster } from 'react-hot-toast';
import NodePalette from './components/NodePalette';
import WorkflowCanvas from './components/WorkflowCanvas';
import PropertyInspector from './components/PropertyInspector';
import Toolbar from './components/Toolbar';
import { AgentTester } from './components/AgentTester';
import { LLMConfiguration } from './components/LLMConfiguration';
import { DatabaseConfiguration } from './components/DatabaseConfiguration';
import { IntegrationConfiguration } from './components/IntegrationConfiguration';
import { KeyboardShortcutsHelp } from './components/KeyboardShortcutsHelp';
import { ValidationNotifications } from './components/ValidationNotifications';
import NodeDocumentation from './components/NodeDocumentation';
import { useWorkflowStore } from './store/workflowStore';
import { ThemeProvider, useTheme } from './contexts/ThemeContext';
import { KeyboardShortcutsProvider, useKeyboardShortcutsContext } from './contexts/KeyboardShortcutsContext';
import { useKeyboardShortcuts, createShortcut, getModifierKey } from './hooks/useKeyboardShortcuts';
import { announceToScreenReader } from './utils/focusManagement';
import { 
  FiSun, 
  FiMoon, 
  FiMonitor,
  FiEye,
  FiEyeOff,
  FiCpu,
  FiDatabase,
  FiBook
} from 'react-icons/fi';
import { AlertCircle } from 'lucide-react';
import clsx from 'clsx';
import { FaFlask } from 'react-icons/fa';

function AppContent() {
  const { loadNodeDefinitions, refreshNodeDefinitionsSilently, isLoading, error, currentWorkflowId, validationErrors, validationWarnings } = useWorkflowStore();
  
  const [showInspector, setShowInspector] = useState(true);
  const [showTester, setShowTester] = useState(false);
  const [showLLMConfig, setShowLLMConfig] = useState(false);
  const [showDatabaseConfig, setShowDatabaseConfig] = useState(false);
  const [showIntegrationConfig, setShowIntegrationConfig] = useState(false);
  const [showNodePalette, setShowNodePalette] = useState(true);
  const [showDocumentation, setShowDocumentation] = useState(false);
  const { theme, setTheme, isDark } = useTheme();
  const { registerShortcut, setIsHelpOpen } = useKeyboardShortcutsContext();
  
  useEffect(() => {
    loadNodeDefinitions();
  }, [loadNodeDefinitions]);
  
  const themeIcon = useMemo(() => {
    switch (theme) {
      case 'light': return FiSun;
      case 'dark': return FiMoon;
      case 'system': return FiMonitor;
      default: return FiSun;
    }
  }, [theme]);

  const cycleTheme = () => {
    const themes: ('light' | 'dark' | 'system')[] = ['light', 'dark', 'system'];
    const currentIndex = themes.indexOf(theme);
    const nextIndex = (currentIndex + 1) % themes.length;
    setTheme(themes[nextIndex]);
  };
  
  // Register UI keyboard shortcuts
  useEffect(() => {
    const modKey = getModifierKey();
    
    const shortcuts = [
      createShortcut('p', () => {
        setShowInspector(!showInspector);
        announceToScreenReader(`Properties panel ${!showInspector ? 'shown' : 'hidden'}`);
      }, 'Toggle properties panel', 'ui', { [modKey]: true }),
      
      createShortcut('b', () => {
        setShowNodePalette(!showNodePalette);
        announceToScreenReader(`Node palette ${!showNodePalette ? 'shown' : 'hidden'}`);
      }, 'Toggle node palette', 'ui', { [modKey]: true }),
      
      createShortcut('k', () => {
        // TODO: Implement command palette
        announceToScreenReader('Command palette not yet implemented');
      }, 'Open command palette', 'ui', { [modKey]: true }),
      
      createShortcut('d', () => {
        setShowDatabaseConfig(!showDatabaseConfig);
        announceToScreenReader(`Database configuration ${!showDatabaseConfig ? 'opened' : 'closed'}`);
      }, 'Toggle database configuration', 'ui', { [modKey]: true }),
      
      createShortcut('?', () => {
        setIsHelpOpen(true);
      }, 'Show keyboard shortcuts help', 'general'),
    ];
    
    shortcuts.forEach(shortcut => registerShortcut(shortcut));
    
    return () => {
      // Shortcuts are automatically cleaned up by the context
    };
  }, [showInspector, showNodePalette, showDatabaseConfig, setIsHelpOpen]); // Remove registerShortcut from deps
  
  if (isLoading) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <div className="text-center animate-fade-in">
          <div className="animate-spin rounded-full h-12 w-12 border-2 border-brand-200 border-t-brand-600 mx-auto"></div>
          <p className="mt-6 text-foreground-secondary font-medium">Loading AgentBuilder...</p>
          <p className="mt-2 text-sm text-foreground-muted">Initializing node definitions</p>
        </div>
      </div>
    );
  }
  
  if (error) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <div className="text-center animate-fade-in max-w-md">
          <div className="w-16 h-16 mx-auto mb-6 rounded-full bg-error-100 flex items-center justify-center">
            <svg className="w-8 h-8 text-error-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h2 className="text-xl font-semibold text-foreground mb-2">Connection Failed</h2>
          <p className="text-foreground-secondary mb-2">Failed to load node definitions</p>
          <p className="text-sm text-foreground-muted mb-6">{error}</p>
          <button
            onClick={() => loadNodeDefinitions()}
            className="btn-primary px-6 py-2.5 rounded-lg font-medium transition-all hover:scale-105 focus:scale-105"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }
  
  return (
    <div className="h-screen flex flex-col bg-background-secondary">
      <Toaster 
        position="top-right" 
        toastOptions={{
          className: 'bg-background-elevated border border-border text-foreground',
          duration: 4000,
        }}
      />
      
      {/* Modern Header */}
      <header className="bg-background-elevated border-b border-border backdrop-blur-sm sticky top-0 z-40">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center space-x-6">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-500 to-brand-600 flex items-center justify-center">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 7.172V5L8 4z" />
                </svg>
              </div>
              <div>
                <h1 className="text-lg font-semibold text-foreground">AgentBuilder</h1>
                <p className="text-xs text-foreground-muted -mt-0.5">Visual Agent Designer</p>
              </div>
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            {/* Theme Toggle */}
            <button
              onClick={cycleTheme}
              className={clsx(
                "p-2.5 rounded-lg border transition-all",
                "hover:bg-background-secondary hover:border-border-focus",
                "border-border bg-background text-foreground-secondary"
              )}
              title={`Current theme: ${theme}`}
            >
              {React.createElement(themeIcon, { size: 18 })}
            </button>

            {/* Node Documentation */}
            <button
              onClick={() => setShowDocumentation(!showDocumentation)}
              className="btn-secondary px-4 py-2.5 rounded-lg font-medium transition-all hover:scale-105 focus:scale-105 flex items-center space-x-2"
            >
              <FiBook size={16} />
              <span>Documentation</span>
            </button>

            {/* LLM Configuration */}
            <button
              onClick={() => setShowLLMConfig(!showLLMConfig)}
              className="btn-secondary px-4 py-2.5 rounded-lg font-medium transition-all hover:scale-105 focus:scale-105 flex items-center space-x-2"
            >
              <FiCpu size={16} />
              <span>LLM Config</span>
            </button>

            {/* Database Configuration */}
            <button
              onClick={() => setShowDatabaseConfig(!showDatabaseConfig)}
              className="btn-secondary px-4 py-2.5 rounded-lg font-medium transition-all hover:scale-105 focus:scale-105 flex items-center space-x-2"
            >
              <FiDatabase size={16} />
              <span>Database Config</span>
            </button>

            {/* Integration Configuration */}
            <button
              onClick={() => setShowIntegrationConfig(!showIntegrationConfig)}
              className="btn-secondary px-4 py-2.5 rounded-lg font-medium transition-all hover:scale-105 focus:scale-105 flex items-center space-x-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
              </svg>
              <span>Integrations</span>
            </button>

            {/* Test Agent */}
            <button
              onClick={() => setShowTester(!showTester)}
              className="px-4 py-2.5 bg-success-600 hover:bg-success-700 text-white rounded-lg font-medium transition-all hover:scale-105 focus:scale-105 flex items-center space-x-2"
            >
              <FaFlask size={16} />
              <span>{showTester ? 'Hide Tester' : 'Test Agent'}</span>
            </button>

            {/* Properties Toggle */}
            <button
              onClick={() => setShowInspector(!showInspector)}
              className={clsx(
                "p-2.5 rounded-lg border transition-all",
                "hover:bg-background-secondary hover:border-border-focus",
                showInspector ? "bg-brand-50 border-brand-200 text-brand-700" : "border-border bg-background text-foreground-secondary"
              )}
              title={`${showInspector ? 'Hide' : 'Show'} Properties Panel`}
            >
              {showInspector ? <FiEyeOff size={18} /> : <FiEye size={18} />}
            </button>
          </div>
        </div>
      </header>
      
      {/* Enhanced Toolbar */}
      <Toolbar />
      
      {/* Main Content Area */}
      <div className="flex-1 flex overflow-hidden relative">
        {showNodePalette && <NodePalette />}
        <div className="flex-1 relative">
          <WorkflowCanvas />
        </div>
        {showInspector && (
          <PropertyInspector 
            onOpenIntegrationConfig={() => setShowIntegrationConfig(true)} 
          />
        )}
      </div>
      
      {/* Subtle Validation Summary (only for critical workflow-level issues) */}
      {validationErrors.filter(e => e.type === 'workflow' || e.type === 'config').length > 0 && (
        <div className="fixed bottom-6 right-6 z-40">
          <div className="bg-error-50 border border-error-200 rounded-lg p-3 shadow-lg max-w-sm">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-error-600" />
              <span className="text-sm font-medium text-error-800">
                {validationErrors.filter(e => e.type === 'workflow' || e.type === 'config').length} workflow issue{validationErrors.filter(e => e.type === 'workflow' || e.type === 'config').length > 1 ? 's' : ''}
              </span>
            </div>
            <p className="text-xs text-error-700 mt-1">
              Check error indicators on your nodes and connections
            </p>
          </div>
        </div>
      )}
      
      {/* Keyboard Shortcuts Help Modal */}
      <KeyboardShortcutsHelp />
      
      {/* Modern Modal Overlays */}
      {showTester && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
          <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-6xl h-[90vh] flex flex-col animate-scale-in">
            <AgentTester 
              workflowId={currentWorkflowId || undefined} 
              onClose={() => setShowTester(false)} 
            />
          </div>
        </div>
      )}
      
      {showDocumentation && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
          <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-7xl h-[90vh] flex flex-col animate-scale-in overflow-hidden">
            <div className="flex items-center justify-between p-6 border-b border-border">
              <h2 className="text-xl font-semibold text-foreground flex items-center gap-2">
                <FiBook size={20} />
                Node Documentation
              </h2>
              <button
                onClick={() => setShowDocumentation(false)}
                className="p-2 hover:bg-background-secondary rounded-lg transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="flex-1 overflow-auto">
              <NodeDocumentation />
            </div>
          </div>
        </div>
      )}

      {showLLMConfig && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
          <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-4xl h-[90vh] flex flex-col animate-scale-in">
            <LLMConfiguration 
              onClose={() => {
                setShowLLMConfig(false);
                // Silent refresh to update LLM dropdown options without UI flash
                console.log('🔄 [APP] LLM Config closed - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
              onSave={() => {
                setShowLLMConfig(false);
                // Silent refresh after LLM config save to update dropdowns smoothly
                console.log('🔄 [APP] LLM Config saved - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
            />
          </div>
        </div>
      )}

      {showDatabaseConfig && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
          <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-4xl h-[90vh] flex flex-col animate-scale-in">
            <DatabaseConfiguration 
              onClose={() => {
                setShowDatabaseConfig(false);
                // Silent refresh to update database dropdown options without UI flash
                console.log('🔄 [APP] Database Config closed - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
              onSave={() => {
                setShowDatabaseConfig(false);
                // Silent refresh after database config save to update dropdowns smoothly
                console.log('🔄 [APP] Database Config saved - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
            />
          </div>
        </div>
      )}

      {showIntegrationConfig && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
          <div className="bg-background-elevated rounded-xl shadow-xl border border-border w-full max-w-5xl h-[90vh] flex flex-col animate-scale-in">
            <IntegrationConfiguration 
              onClose={() => {
                setShowIntegrationConfig(false);
                // Silent refresh to update integration dropdown options without UI flash
                console.log('🔄 [APP] Integration Config closed - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
              onSave={() => {
                setShowIntegrationConfig(false);
                // Silent refresh after integration config save to update dropdowns smoothly
                console.log('🔄 [APP] Integration Config saved - silent refresh for smooth UX');
                refreshNodeDefinitionsSilently();
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function App() {
  return (
    <ThemeProvider>
      <KeyboardShortcutsProvider>
        <AppContent />
      </KeyboardShortcutsProvider>
    </ThemeProvider>
  );
}

export default App;