import { useEffect, useCallback, useRef } from 'react';

export interface KeyboardShortcut {
  key: string;
  ctrl?: boolean;
  cmd?: boolean;
  shift?: boolean;
  alt?: boolean;
  description: string;
  category: 'canvas' | 'node' | 'workflow' | 'ui' | 'general';
  action: () => void;
  enabled?: boolean;
}

interface UseKeyboardShortcutsOptions {
  enabled?: boolean;
  preventDefault?: boolean;
}

export const useKeyboardShortcuts = (
  shortcuts: KeyboardShortcut[],
  options: UseKeyboardShortcutsOptions = {}
) => {
  const { enabled = true, preventDefault = true } = options;
  const shortcutsRef = useRef(shortcuts);
  
  // Update shortcuts ref when they change
  useEffect(() => {
    shortcutsRef.current = shortcuts;
  }, [shortcuts]);
  
  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    if (!enabled) return;
    
    const activeElement = document.activeElement;
    const isInputFocused = activeElement instanceof HTMLInputElement || 
                          activeElement instanceof HTMLTextAreaElement ||
                          activeElement?.getAttribute('contenteditable') === 'true';
    
    // Don't handle shortcuts when typing in inputs (unless it's a global shortcut)
    if (isInputFocused && !event.ctrlKey && !event.metaKey) return;
    
    const matchingShortcuts = shortcutsRef.current.filter(shortcut => {
      if (shortcut.enabled === false) return false;
      
      const keyMatches = event.key.toLowerCase() === shortcut.key.toLowerCase() ||
                        (shortcut.key === 'Delete' && event.key === 'Backspace');
      
      const ctrlMatches = shortcut.ctrl ? (event.ctrlKey || event.metaKey) : true;
      const cmdMatches = shortcut.cmd ? event.metaKey : true;
      const shiftMatches = shortcut.shift ? event.shiftKey : (!shortcut.shift || !event.shiftKey);
      const altMatches = shortcut.alt ? event.altKey : (!shortcut.alt || !event.altKey);
      
      return keyMatches && ctrlMatches && cmdMatches && shiftMatches && altMatches;
    });
    
    if (matchingShortcuts.length > 0) {
      if (preventDefault) {
        event.preventDefault();
        event.stopPropagation();
      }
      
      // Execute the first matching shortcut
      matchingShortcuts[0].action();
    }
  }, [enabled, preventDefault]);
  
  useEffect(() => {
    if (!enabled) return;
    
    window.addEventListener('keydown', handleKeyDown);
    
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [enabled, handleKeyDown]);
  
  return {
    shortcuts: shortcutsRef.current,
  };
};

// Common keyboard shortcuts definitions
export const createShortcut = (
  key: string,
  action: () => void,
  description: string,
  category: KeyboardShortcut['category'],
  modifiers: Partial<Pick<KeyboardShortcut, 'ctrl' | 'cmd' | 'shift' | 'alt'>> = {}
): KeyboardShortcut => ({
  key,
  action,
  description,
  category,
  ...modifiers,
  enabled: true,
});

// Platform-specific modifier key
export const getModifierKey = () => {
  const isMac = navigator.platform.toUpperCase().indexOf('MAC') >= 0;
  return isMac ? 'cmd' : 'ctrl';
};

// Format shortcut for display
export const formatShortcut = (shortcut: KeyboardShortcut): string => {
  const parts: string[] = [];
  
  if (shortcut.ctrl || shortcut.cmd) {
    const isMac = navigator.platform.toUpperCase().indexOf('MAC') >= 0;
    parts.push(isMac ? '⌘' : 'Ctrl');
  }
  
  if (shortcut.shift) parts.push('⇧');
  if (shortcut.alt) parts.push('⌥');
  
  // Format special keys
  const keyDisplay = shortcut.key.length === 1 
    ? shortcut.key.toUpperCase()
    : shortcut.key.charAt(0).toUpperCase() + shortcut.key.slice(1);
    
  parts.push(keyDisplay);
  
  return parts.join('+');
};