import React, { createContext, useContext, useState, useCallback, ReactNode } from 'react';
import { KeyboardShortcut } from '../hooks/useKeyboardShortcuts';

interface KeyboardShortcutsContextType {
  shortcuts: KeyboardShortcut[];
  registerShortcut: (shortcut: KeyboardShortcut) => void;
  unregisterShortcut: (key: string) => void;
  isHelpOpen: boolean;
  setIsHelpOpen: (open: boolean) => void;
  executeShortcut: (key: string) => void;
}

const KeyboardShortcutsContext = createContext<KeyboardShortcutsContextType | undefined>(undefined);

interface KeyboardShortcutsProviderProps {
  children: ReactNode;
}

export const KeyboardShortcutsProvider: React.FC<KeyboardShortcutsProviderProps> = ({ children }) => {
  const [shortcuts, setShortcuts] = useState<KeyboardShortcut[]>([]);
  const [isHelpOpen, setIsHelpOpen] = useState(false);
  
  const registerShortcut = useCallback((shortcut: KeyboardShortcut) => {
    setShortcuts(prev => {
      // Remove any existing shortcut with the same key combination
      const filtered = prev.filter(s => 
        !(s.key === shortcut.key && 
          s.ctrl === shortcut.ctrl && 
          s.cmd === shortcut.cmd && 
          s.shift === shortcut.shift && 
          s.alt === shortcut.alt)
      );
      return [...filtered, shortcut];
    });
  }, []);
  
  const unregisterShortcut = useCallback((key: string) => {
    setShortcuts(prev => prev.filter(s => s.key !== key));
  }, []);
  
  const executeShortcut = useCallback((key: string) => {
    const shortcut = shortcuts.find(s => s.key === key);
    if (shortcut && shortcut.enabled !== false) {
      shortcut.action();
    }
  }, [shortcuts]);
  
  const value = {
    shortcuts,
    registerShortcut,
    unregisterShortcut,
    isHelpOpen,
    setIsHelpOpen,
    executeShortcut,
  };
  
  return (
    <KeyboardShortcutsContext.Provider value={value}>
      {children}
    </KeyboardShortcutsContext.Provider>
  );
};

export const useKeyboardShortcutsContext = () => {
  const context = useContext(KeyboardShortcutsContext);
  if (!context) {
    throw new Error('useKeyboardShortcutsContext must be used within KeyboardShortcutsProvider');
  }
  return context;
};