import { ValidationError } from './workflowValidator';

export interface ValidationPreferences {
  mode: 'strict' | 'balanced' | 'minimal';
  showWarnings: boolean;
  showNotifications: 'all' | 'errors-only' | 'critical-only' | 'none';
  delayMs: number; // Debounce validation to avoid overwhelming
}

export const DEFAULT_VALIDATION_PREFERENCES: ValidationPreferences = {
  mode: 'balanced',
  showWarnings: true,
  showNotifications: 'errors-only',
  delayMs: 1500, // Wait 1.5s before showing validation
};

export class ValidationUXManager {
  private preferences: ValidationPreferences;
  private validationTimers: Map<string, NodeJS.Timeout> = new Map();
  private lastValidationTime: number = 0;
  private suppressUntil: number = 0;
  
  constructor(preferences: ValidationPreferences = DEFAULT_VALIDATION_PREFERENCES) {
    this.preferences = preferences;
  }

  updatePreferences(preferences: Partial<ValidationPreferences>) {
    this.preferences = { ...this.preferences, ...preferences };
  }

  /**
   * Determines if validation should be shown based on UX preferences
   */
  shouldShowValidation(errors: ValidationError[]): boolean {
    // Don't show validation if user is actively building (within suppress window)
    if (Date.now() < this.suppressUntil) {
      return false;
    }

    // Filter based on notification preferences
    const relevantErrors = this.filterErrorsByPreferences(errors);
    
    return relevantErrors.length > 0;
  }

  /**
   * Determines which errors to show based on user preferences
   */
  filterErrorsByPreferences(errors: ValidationError[]): ValidationError[] {
    let filtered = errors;

    // Filter by severity based on preferences
    switch (this.preferences.showNotifications) {
      case 'none':
        return [];
      case 'critical-only':
        filtered = errors.filter(e => 
          e.severity === 'error' && this.isCriticalError(e)
        );
        break;
      case 'errors-only':
        filtered = errors.filter(e => e.severity === 'error');
        break;
      case 'all':
      default:
        filtered = this.preferences.showWarnings 
          ? errors 
          : errors.filter(e => e.severity === 'error');
        break;
    }

    // Prioritize errors by importance
    return filtered.sort((a, b) => this.getErrorPriority(b) - this.getErrorPriority(a));
  }

  /**
   * Determines if an error is critical (blocks workflow execution)
   */
  private isCriticalError(error: ValidationError): boolean {
    const criticalTypes = [
      'missing-definition',
      'circular-dependency', 
      'no-credentials',
      'missing-source',
      'missing-target'
    ];
    
    return criticalTypes.some(type => error.id.includes(type));
  }

  /**
   * Gets priority score for error (higher = more important)
   */
  private getErrorPriority(error: ValidationError): number {
    if (this.isCriticalError(error)) return 10;
    if (error.severity === 'error') return 5;
    if (error.severity === 'warning') return 2;
    return 1;
  }

  /**
   * Debounced validation - only show after user stops making changes
   */
  scheduleValidation(nodeId: string, callback: () => void): void {
    // Clear existing timer
    const existingTimer = this.validationTimers.get(nodeId);
    if (existingTimer) {
      clearTimeout(existingTimer);
    }

    // Set new timer
    const timer = setTimeout(() => {
      callback();
      this.validationTimers.delete(nodeId);
    }, this.preferences.delayMs);

    this.validationTimers.set(nodeId, timer);
  }

  /**
   * Suppress validation notifications temporarily (when user is actively editing)
   */
  suppressValidationTemporarily(durationMs: number = 3000): void {
    this.suppressUntil = Date.now() + durationMs;
  }

  /**
   * Get visual styling intensity based on mode
   */
  getVisualIntensity(): 'subtle' | 'moderate' | 'prominent' {
    switch (this.preferences.mode) {
      case 'minimal': return 'subtle';
      case 'strict': return 'prominent';
      case 'balanced':
      default: return 'moderate';
    }
  }

  /**
   * Should show inline validation (on nodes/edges) vs just in summary
   */
  shouldShowInlineValidation(): boolean {
    return this.preferences.mode !== 'minimal';
  }

  /**
   * Get maximum number of notifications to show simultaneously
   */
  getMaxNotifications(): number {
    switch (this.preferences.mode) {
      case 'minimal': return 1;
      case 'balanced': return 3;
      case 'strict': return 5;
      default: return 3;
    }
  }

  /**
   * Smart grouping of similar errors
   */
  groupSimilarErrors(errors: ValidationError[]): ValidationError[] {
    const grouped: Map<string, ValidationError[]> = new Map();
    
    errors.forEach(error => {
      const key = `${error.type}-${error.message.split(' ')[0]}`;
      if (!grouped.has(key)) {
        grouped.set(key, []);
      }
      grouped.get(key)!.push(error);
    });

    // Create summary errors for groups with multiple items
    const result: ValidationError[] = [];
    
    grouped.forEach((errorGroup, key) => {
      if (errorGroup.length === 1) {
        result.push(errorGroup[0]);
      } else {
        // Create a grouped error
        const firstError = errorGroup[0];
        result.push({
          id: `grouped-${key}`,
          type: firstError.type,
          severity: firstError.severity,
          message: `${firstError.message} (${errorGroup.length} nodes)`,
          details: `Multiple nodes have this issue: ${errorGroup.map(e => e.nodeId).filter(Boolean).join(', ')}`,
        });
      }
    });

    return result;
  }

  /**
   * Context-aware validation - only show relevant errors for current focus
   */
  getContextualErrors(
    allErrors: ValidationError[], 
    selectedNodeId?: string,
    isWorkflowComplete: boolean = false
  ): ValidationError[] {
    // If a node is selected, prioritize its errors
    if (selectedNodeId) {
      const nodeErrors = allErrors.filter(e => e.nodeId === selectedNodeId);
      const otherCriticalErrors = allErrors.filter(e => 
        e.nodeId !== selectedNodeId && this.isCriticalError(e)
      );
      
      return [...nodeErrors, ...otherCriticalErrors.slice(0, 2)];
    }

    // If workflow seems complete, show all critical errors
    if (isWorkflowComplete) {
      return this.filterErrorsByPreferences(allErrors);
    }

    // During building, only show the most critical issues
    return allErrors.filter(e => this.isCriticalError(e)).slice(0, 3);
  }
}