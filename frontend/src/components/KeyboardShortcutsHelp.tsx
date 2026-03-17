import React, { useEffect } from 'react';
import { useKeyboardShortcutsContext } from '../contexts/KeyboardShortcutsContext';
import { formatShortcut, KeyboardShortcut } from '../hooks/useKeyboardShortcuts';
import { FiX } from 'react-icons/fi';
import clsx from 'clsx';
import { useTheme } from '../contexts/ThemeContext';

export const KeyboardShortcutsHelp: React.FC = () => {
  const { shortcuts, isHelpOpen, setIsHelpOpen } = useKeyboardShortcutsContext();
  const { isDark } = useTheme();
  
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isHelpOpen) {
        setIsHelpOpen(false);
      }
    };
    
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [isHelpOpen, setIsHelpOpen]);
  
  if (!isHelpOpen) return null;
  
  // Group shortcuts by category
  const groupedShortcuts = shortcuts.reduce((acc, shortcut) => {
    if (!acc[shortcut.category]) {
      acc[shortcut.category] = [];
    }
    acc[shortcut.category].push(shortcut);
    return acc;
  }, {} as Record<string, KeyboardShortcut[]>);
  
  const categoryTitles = {
    canvas: 'Canvas Operations',
    node: 'Node Operations',
    workflow: 'Workflow Operations',
    ui: 'UI Controls',
    general: 'General',
  };
  
  const categoryIcons = {
    canvas: '🖼️',
    node: '📦',
    workflow: '⚡',
    ui: '🎨',
    general: '⚙️',
  };
  
  return (
    <div 
      className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in"
      onClick={() => setIsHelpOpen(false)}
      role="dialog"
      aria-modal="true"
      aria-labelledby="shortcuts-title"
    >
      <div 
        className={clsx(
          "bg-background-elevated rounded-xl shadow-xl border border-border",
          "w-full max-w-4xl max-h-[80vh] overflow-hidden animate-scale-in"
        )}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <div className="flex items-center space-x-3">
            <span className="text-2xl">⌨️</span>
            <h2 id="shortcuts-title" className="text-lg font-semibold text-foreground">
              Keyboard Shortcuts
            </h2>
          </div>
          <button
            onClick={() => setIsHelpOpen(false)}
            className={clsx(
              "p-2 rounded-lg transition-colors",
              "hover:bg-background-secondary text-foreground-secondary hover:text-foreground"
            )}
            aria-label="Close shortcuts help"
          >
            <FiX size={20} />
          </button>
        </div>
        
        {/* Content */}
        <div className="p-6 overflow-y-auto max-h-[calc(80vh-80px)]">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {Object.entries(groupedShortcuts).map(([category, categoryShortcuts]) => (
              <div key={category} className="space-y-3">
                <div className="flex items-center space-x-2 mb-3">
                  <span className="text-xl">{categoryIcons[category as keyof typeof categoryIcons]}</span>
                  <h3 className="font-semibold text-foreground">
                    {categoryTitles[category as keyof typeof categoryTitles]}
                  </h3>
                </div>
                
                <div className="space-y-2">
                  {categoryShortcuts.map((shortcut, index) => (
                    <div 
                      key={`${shortcut.key}-${index}`}
                      className={clsx(
                        "flex items-center justify-between px-3 py-2 rounded-lg",
                        isDark ? "bg-gray-800/50" : "bg-gray-100/50"
                      )}
                    >
                      <span className="text-sm text-foreground-secondary">
                        {shortcut.description}
                      </span>
                      <kbd className={clsx(
                        "px-2 py-1 text-xs font-mono rounded",
                        "border",
                        isDark 
                          ? "bg-gray-700 border-gray-600 text-gray-300" 
                          : "bg-white border-gray-300 text-gray-700"
                      )}>
                        {formatShortcut(shortcut)}
                      </kbd>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
          
          {/* Tips */}
          <div className={clsx(
            "mt-8 p-4 rounded-lg",
            isDark ? "bg-blue-900/20 border border-blue-800/30" : "bg-blue-50 border border-blue-200"
          )}>
            <h4 className={clsx(
              "font-semibold mb-2",
              isDark ? "text-blue-400" : "text-blue-700"
            )}>
              💡 Pro Tips
            </h4>
            <ul className={clsx(
              "text-sm space-y-1",
              isDark ? "text-blue-300" : "text-blue-600"
            )}>
              <li>• Press <kbd className="px-1 py-0.5 text-xs font-mono bg-background rounded">?</kbd> at any time to show this help</li>
              <li>• Most shortcuts work with both Ctrl (Windows/Linux) and ⌘ (Mac)</li>
              <li>• Shortcuts are context-aware and won't interfere with typing</li>
              <li>• Use <kbd className="px-1 py-0.5 text-xs font-mono bg-background rounded">Esc</kbd> to cancel operations or close dialogs</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};