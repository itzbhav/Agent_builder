import { ValidationError } from './workflowValidator';
import { NodeDefinition } from '../types';

export interface DynamicErrorContext {
  nodeDefinition?: NodeDefinition;
  fieldSchema?: any;
  currentValue?: any;
  nodeId?: string;
  allNodeDefinitions?: Record<string, NodeDefinition>;
}

export class DynamicErrorGuidanceProvider {
  /**
   * Dynamically generates user-friendly guidance based on actual schema and context
   */
  generateGuidance(error: ValidationError, context: DynamicErrorContext) {
    const errorCategory = this.categorizeError(error);
    
    // Use dynamic validator data if available, otherwise generate guidance
    const guidance = {
      title: error.title || this.generateTitle(error, context),
      explanation: error.explanation || this.generateExplanation(error, context),
      steps: error.suggestions?.length ? error.suggestions : this.generateSteps(error, context),
      examples: error.examples?.length ? error.examples : this.generateExamples(error, context),
      learnMore: error.learn_more || this.generateLearnMore(error, context)
    };

    return guidance;
  }

  private categorizeError(error: ValidationError): string {
    // Categorize based on error ID patterns
    const patterns = [
      { pattern: /required/, category: 'required-field' },
      { pattern: /type/, category: 'type-mismatch' },
      { pattern: /format|email|url|json/, category: 'format' },
      { pattern: /credentials|api|token|key/, category: 'credentials' },
      { pattern: /connection|edge/, category: 'connection' },
      { pattern: /circular/, category: 'circular' },
      { pattern: /missing-definition/, category: 'missing-node' },
      { pattern: /min|max|range/, category: 'range' },
      { pattern: /enum|choice/, category: 'invalid-option' }
    ];

    for (const { pattern, category } of patterns) {
      if (pattern.test(error.id.toLowerCase()) || pattern.test(error.message.toLowerCase())) {
        return category;
      }
    }

    return 'generic';
  }

  private generateTitle(error: ValidationError, context: DynamicErrorContext): string {
    const category = this.categorizeError(error);
    const fieldTitle = context.fieldSchema?.title || error.field || 'Field';
    const nodeTitle = context.nodeDefinition?.name || 'Node';

    switch (category) {
      case 'required-field':
        return `Empty required field: "${fieldTitle}"`;
      
      case 'type-mismatch':
        const expectedType = this.getUserFriendlyType(context.fieldSchema?.type);
        return `Wrong input type in "${fieldTitle}" - needs ${expectedType}`;
      
      case 'format':
        return `Invalid format in "${fieldTitle}"`;
      
      case 'credentials':
        return `${nodeTitle} credentials not configured`;
      
      case 'connection':
        return 'Connection issue between nodes';
      
      case 'circular':
        return 'Workflow has a circular loop';
      
      case 'range':
        return `Value out of range in "${fieldTitle}"`;
      
      case 'invalid-option':
        return `Invalid selection in "${fieldTitle}"`;
      
      default:
        return error.message || 'Configuration issue';
    }
  }

  private generateExplanation(error: ValidationError, context: DynamicErrorContext): string {
    const category = this.categorizeError(error);
    const fieldDesc = context.fieldSchema?.description;
    const fieldTitle = context.fieldSchema?.title || error.field;
    const nodeTitle = context.nodeDefinition?.name;

    switch (category) {
      case 'required-field':
        if (fieldDesc) {
          return `This field is required: ${fieldDesc}`;
        }
        return `The "${fieldTitle}" field cannot be left empty. ${nodeTitle} needs this information to work.`;
      
      case 'type-mismatch':
        const currentType = typeof context.currentValue;
        const expectedType = this.getUserFriendlyType(context.fieldSchema?.type);
        return `You entered ${this.describeValue(context.currentValue)} but this field expects ${expectedType}.`;
      
      case 'format':
        if (fieldDesc) {
          return `The format is incorrect. ${fieldDesc}`;
        }
        return `The value doesn't match the expected format for this field.`;
      
      case 'credentials':
        const integrationName = this.extractIntegrationName(context.nodeDefinition);
        return `This node needs ${integrationName} credentials to work. You need to configure how to provide them.`;
      
      case 'range':
        const min = context.fieldSchema?.minimum;
        const max = context.fieldSchema?.maximum;
        if (min !== undefined && max !== undefined) {
          return `The value must be between ${min} and ${max}.`;
        } else if (min !== undefined) {
          return `The value must be at least ${min}.`;
        } else if (max !== undefined) {
          return `The value must be at most ${max}.`;
        }
        return 'The value is outside the allowed range.';
      
      default:
        return error.details || fieldDesc || 'This field needs to be corrected.';
    }
  }

  private generateSteps(error: ValidationError, context: DynamicErrorContext): string[] {
    const category = this.categorizeError(error);
    const fieldTitle = context.fieldSchema?.title || error.field || 'the field';
    const nodeTitle = context.nodeDefinition?.name || 'the node';
    const steps: string[] = [];

    // Always start with selecting the node
    if (error.nodeId) {
      steps.push('Click on the node with the red error indicator');
    }

    switch (category) {
      case 'required-field':
        steps.push(
          'Look at the Properties panel on the right side',
          `Find the field labeled "${fieldTitle}"`,
          `Fill in a value for this field`,
          'The error will clear once the field is filled'
        );
        break;

      case 'type-mismatch':
        const expectedType = this.getUserFriendlyType(context.fieldSchema?.type);
        steps.push(
          'Look at the Properties panel on the right',
          `Find the "${fieldTitle}" field`,
          'Clear the current value',
          `Enter a value that is ${expectedType}`,
          'Check the examples below for the correct format'
        );
        break;

      case 'format':
        steps.push(
          'Look at the Properties panel on the right',
          `Find the "${fieldTitle}" field`,
          'Check the current value for formatting issues',
          'Compare with the examples below',
          'Correct the format to match the examples'
        );
        break;

      case 'credentials':
        steps.push(
          'Look at the Properties panel for this node',
          'Find the "Credential Configuration" dropdown',
          'Choose one of these options:',
          '   • Select an existing configuration if available',
          '   • Choose "Manual Configuration" to enter credentials',
          '',
          'If using Manual Configuration:',
          '   • Fill in the credential fields that appear',
          '   • Make sure to include the entire API key/token'
        );
        break;

      case 'connection':
        steps.push(
          'Look at the connection line showing the error',
          'Check if both connected nodes are properly configured',
          'You can either:',
          '   • Delete this connection and connect to a compatible node',
          '   • Add a transform node between them if needed',
          '   • Fix the configuration of the connected nodes'
        );
        break;

      case 'circular':
        steps.push(
          'Look for nodes connected in a circle',
          'Find the loop mentioned in the error',
          'Break the loop by:',
          '   • Clicking on one of the connections in the loop',
          '   • Pressing Delete to remove it',
          'Restructure your workflow to flow in one direction'
        );
        break;

      case 'range':
        const min = context.fieldSchema?.minimum;
        const max = context.fieldSchema?.maximum;
        steps.push(
          'Look at the Properties panel',
          `Find the "${fieldTitle}" field`,
          `Enter a value that is ${this.describeRange(min, max)}`,
          'The field will validate once the value is in range'
        );
        break;

      default:
        steps.push(
          'Check the Properties panel for this node',
          'Look for fields with red outlines',
          'Fill in any empty required fields',
          'Check that all values match their expected formats'
        );
    }

    return steps;
  }

  private generateExamples(error: ValidationError, context: DynamicErrorContext): string[] {
    const examples: string[] = [];
    const fieldSchema = context.fieldSchema;

    // Use enum values if available
    if (fieldSchema?.enum && Array.isArray(fieldSchema.enum)) {
      return fieldSchema.enum.map((val: any) => String(val));
    }

    // Use examples from schema if provided
    if (fieldSchema?.examples && Array.isArray(fieldSchema.examples)) {
      return fieldSchema.examples.map((ex: any) => String(ex));
    }

    // Use pattern hint if available
    if (fieldSchema?.pattern) {
      examples.push(`Pattern: ${fieldSchema.pattern}`);
    }

    // Generate examples based on type
    const fieldType = fieldSchema?.type;
    const fieldFormat = fieldSchema?.format;
    const fieldName = (error.field || '').toLowerCase();

    // Format-based examples
    if (fieldFormat) {
      switch (fieldFormat) {
        case 'email':
          return ['user@example.com', 'admin@company.org', 'support@service.com'];
        case 'uri':
        case 'url':
          return ['https://example.com', 'https://api.service.com/v1', 'http://localhost:3000'];
        case 'date':
          return ['2024-01-15', '2024-12-31'];
        case 'time':
          return ['14:30:00', '09:00:00'];
        case 'date-time':
          return ['2024-01-15T14:30:00Z', '2024-12-31T23:59:59Z'];
      }
    }

    // Type-based examples
    switch (fieldType) {
      case 'string':
        // Check field name for context-specific examples
        if (fieldName.includes('token') || fieldName.includes('key')) {
          return ['your-api-key-here', 'sk_test_1234567890'];
        }
        if (fieldName.includes('name')) {
          return ['My Workflow', 'Data Processing', 'User Registration'];
        }
        if (fieldName.includes('description')) {
          return ['Processes user data', 'Sends notifications when triggered'];
        }
        return ['example text', 'your value here'];

      case 'number':
      case 'integer':
        const min = fieldSchema?.minimum;
        const max = fieldSchema?.maximum;
        if (min !== undefined && max !== undefined) {
          const mid = Math.floor((min + max) / 2);
          return [String(min), String(mid), String(max)];
        }
        if (fieldName.includes('port')) {
          return ['3000', '8080', '443'];
        }
        if (fieldName.includes('timeout')) {
          return ['30', '60', '300'];
        }
        if (fieldName.includes('temperature')) {
          return ['0.7', '0.3', '0.9'];
        }
        return ['10', '100', '1000'];

      case 'boolean':
        return ['true', 'false'];

      case 'array':
        if (fieldSchema?.items?.type === 'string') {
          return ['["item1", "item2", "item3"]'];
        }
        if (fieldSchema?.items?.type === 'number') {
          return ['[1, 2, 3, 4, 5]'];
        }
        return ['["value1", "value2"]', '[]'];

      case 'object':
        const properties = fieldSchema?.properties;
        if (properties && Object.keys(properties).length > 0) {
          const sampleObj: any = {};
          for (const [key, prop] of Object.entries(properties)) {
            sampleObj[key] = this.getSampleValue((prop as any).type);
          }
          return [JSON.stringify(sampleObj, null, 2)];
        }
        return ['{"key": "value"}', '{}'];

      default:
        return ['Check field description for valid values'];
    }

    return examples;
  }

  private generateLearnMore(error: ValidationError, context: DynamicErrorContext): string {
    const category = this.categorizeError(error);
    const nodeTitle = context.nodeDefinition?.name || 'this node';
    const fieldTitle = context.fieldSchema?.title || error.field;

    switch (category) {
      case 'required-field':
        return `This field is required for ${nodeTitle} to function properly.`;
      
      case 'credentials':
        const integrationName = this.extractIntegrationName(context.nodeDefinition);
        return `You need ${integrationName} API credentials. Get them from your ${integrationName} account settings.`;
      
      case 'format':
        return `Make sure your input exactly matches the format shown in the examples.`;
      
      case 'type-mismatch':
        return `The "${fieldTitle}" field only accepts specific types of input.`;
      
      case 'connection':
        return 'Different nodes expect different types of data. Use transform nodes to convert between types.';
      
      case 'circular':
        return 'Workflows must flow from start to finish without loops.';
      
      default:
        if (context.fieldSchema?.description) {
          return context.fieldSchema.description;
        }
        return 'Check that all required fields are filled and properly formatted.';
    }
  }

  // Helper methods
  private getUserFriendlyType(type?: string): string {
    const typeMap: Record<string, string> = {
      'string': 'text',
      'number': 'a number',
      'integer': 'a whole number (no decimals)',
      'boolean': 'true or false',
      'array': 'a list of items',
      'object': 'structured data (JSON)'
    };
    return typeMap[type?.toLowerCase() || ''] || type || 'the correct type';
  }

  private describeValue(value: any): string {
    if (value === null || value === undefined) {
      return 'nothing';
    }
    if (typeof value === 'string') {
      return `"${value}"`;
    }
    if (typeof value === 'number') {
      return `the number ${value}`;
    }
    if (typeof value === 'boolean') {
      return value ? 'true' : 'false';
    }
    if (Array.isArray(value)) {
      return `a list with ${value.length} items`;
    }
    if (typeof value === 'object') {
      return 'an object';
    }
    return String(value);
  }

  private describeRange(min?: number, max?: number): string {
    if (min !== undefined && max !== undefined) {
      return `between ${min} and ${max}`;
    }
    if (min !== undefined) {
      return `${min} or higher`;
    }
    if (max !== undefined) {
      return `${max} or lower`;
    }
    return 'within the allowed range';
  }

  private extractIntegrationName(nodeDefinition?: NodeDefinition): string {
    if (!nodeDefinition) return 'integration';
    
    // Try to extract from node name or ID
    const name = nodeDefinition.name || nodeDefinition.id || '';
    
    // Remove common suffixes
    const cleaned = name
      .replace(/[_-]integration/gi, '')
      .replace(/[_-]node/gi, '')
      .replace(/[_-]/g, ' ')
      .trim();
    
    // Capitalize first letter
    return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
  }

  private getSampleValue(type?: string): any {
    switch (type) {
      case 'string': return 'example';
      case 'number': return 42;
      case 'integer': return 10;
      case 'boolean': return true;
      case 'array': return [];
      case 'object': return {};
      default: return 'value';
    }
  }
}

// Singleton instance
export const dynamicErrorGuidanceProvider = new DynamicErrorGuidanceProvider();