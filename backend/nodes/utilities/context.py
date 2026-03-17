"""
Context Management Nodes
========================
Nodes for managing context and state between actions in workflows.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ContextManagerNode(BaseNode):
    """Manages context and state between actions in multi-step workflows"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="context_manager",
            name="Context Manager",
            category=NodeCategory.UTILITY,
            description="Manages context and state between actions for multi-step workflows",
            icon="▶️",
            inputs=[
                NodePort(
                    id="action_result",
                    name="Action Result",
                    type="object",
                    required=True,
                    description="Result from the previous action"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    required=False,
                    description="Existing context to update"
                )
            ],
            outputs=[
                NodePort(
                    id="updated_context",
                    name="Updated Context",
                    type="object",
                    description="Updated context with new results"
                ),
                NodePort(
                    id="extracted_data",
                    name="Extracted Data",
                    type="object",
                    description="Specific data extracted for next action"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "context_strategy": {
                            "type": "string",
                            "enum": ["session_based", "conversation_based", "workflow_scoped"],
                            "default": "workflow_scoped",
                            "title": "Context Management Strategy",
                            "description": "How to manage context: session (across all sessions), conversation (per conversation), workflow (per workflow)"
                        },
                        "extraction_rules": {
                            "type": "array",
                            "title": "Data Extraction Rules",
                            "description": "Define how to extract specific data from action results using JSONPath",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string", "title": "Variable Name", "description": "Name for the extracted variable"},
                                    "path": {"type": "string", "title": "JSONPath Expression", "description": "JSONPath to extract data (e.g., $.data.user.id)"},
                                    "transform": {
                                        "type": "string",
                                        "enum": ["none", "first_item", "last_item", "count", "flatten", "join", "unique"],
                                        "default": "none",
                                        "title": "Transform Type",
                                        "description": "How to process extracted data"
                                    },
                                    "required": {
                                        "type": "boolean",
                                        "default": False,
                                        "title": "Required Field",
                                        "description": "Fail extraction if this field is missing"
                                    },
                                    "default_value": {
                                        "type": ["string", "number", "boolean", "null"],
                                        "title": "Default Value",
                                        "description": "Value to use if extraction fails"
                                    }
                                },
                                "required": ["name", "path"]
                            },
                            "default": []
                        },
                        "context_retention": {
                            "type": "object",
                            "title": "Context Retention Policy",
                            "description": "Configure how long and how much context to keep",
                            "properties": {
                                "strategy": {
                                    "type": "string",
                                    "enum": ["time_based", "size_based", "relevance_based", "hybrid"],
                                    "default": "hybrid",
                                    "title": "Retention Strategy"
                                },
                                "max_results": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 1000,
                                    "default": 50,
                                    "title": "Max Results to Keep",
                                    "description": "Maximum number of previous results to retain (1-1000)"
                                },
                                "max_age_hours": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 168,
                                    "default": 24,
                                    "title": "Max Age (hours)",
                                    "description": "Maximum age of context items to retain (1-168 hours)"
                                },
                                "max_size_mb": {
                                    "type": "number",
                                    "minimum": 0.1,
                                    "maximum": 512,
                                    "default": 16,
                                    "title": "Max Size (MB)",
                                    "description": "Maximum total size of context data (0.1-512 MB)"
                                },
                                "retain_errors": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Retain Error Results",
                                    "description": "Keep failed action results for debugging"
                                },
                                "compression_enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Compression",
                                    "description": "Compress context data to save memory"
                                }
                            }
                        }
                    },
                    "required": ["context_strategy"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Standard Workflow Context",
                        "description": "Balanced configuration for typical business workflows",
                        "config": {
                            "context_strategy": "workflow_scoped",
                            "extraction_rules": [
                                {"name": "user_id", "path": "$.user.id", "required": True},
                                {"name": "task_status", "path": "$.status", "default_value": "pending"},
                                {"name": "error_messages", "path": "$.errors[*].message", "transform": "flatten"}
                            ],
                            "context_retention": {
                                "strategy": "hybrid",
                                "max_results": 50,
                                "max_age_hours": 24,
                                "retain_errors": True
                            }
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Manage context and state for multi-step workflows"""
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            action_result = inputs.get('action_result', inputs.get('data', {}))
            existing_context = inputs.get('context', {'previous_results': [], 'session_data': {}})
            
            # Get configuration
            extraction_rules = self.config.get('extraction_rules', [])
            context_strategy = self.config.get('context_strategy', 'workflow_scoped')
            retention = self.config.get('context_retention', {})
            
            # Ensure existing_context is a dict with required structure
            if not isinstance(existing_context, dict):
                existing_context = {'previous_results': [], 'session_data': {}}
            
            if 'previous_results' not in existing_context:
                existing_context['previous_results'] = []
            if 'session_data' not in existing_context:
                existing_context['session_data'] = {}
            
            # Add current action result to context history
            if action_result and action_result != {}:
                existing_context['previous_results'].append({
                    'timestamp': context.get('timestamp', ''),
                    'data': action_result,
                    'success': not isinstance(action_result, dict) or not action_result.get('error')
                })
            
            # Apply retention policy
            max_results = retention.get('max_results', 50)
            retain_errors = retention.get('retain_errors', True)
            
            # Filter and limit results
            if not retain_errors:
                existing_context['previous_results'] = [
                    r for r in existing_context['previous_results'] 
                    if r.get('success', True)
                ]
            
            # Keep only the most recent results
            existing_context['previous_results'] = existing_context['previous_results'][-max_results:]
            
            # Extract data based on configured rules
            extracted_data = {}
            
            if extraction_rules and action_result:
                for rule in extraction_rules:
                    field_name = rule.get('name', '')
                    field_path = rule.get('path', '')
                    default_value = rule.get('default_value', None)
                    required = rule.get('required', False)
                    transform = rule.get('transform', 'none')
                    
                    if field_name and field_path:
                        value = self._extract_field_value(action_result, field_path)
                        
                        # Apply transformation
                        if value is not None:
                            if transform == 'first_item' and isinstance(value, list) and len(value) > 0:
                                value = value[0]
                            elif transform == 'last_item' and isinstance(value, list) and len(value) > 0:
                                value = value[-1]
                            elif transform == 'count' and isinstance(value, (list, dict, str)):
                                value = len(value)
                            elif transform == 'join' and isinstance(value, list):
                                value = ', '.join(str(v) for v in value)
                            elif transform == 'unique' and isinstance(value, list):
                                value = list(set(value))
                        
                        if value is not None:
                            extracted_data[field_name] = value
                        elif required:
                            # If required field is missing, still continue but log the error
                            extracted_data[field_name] = default_value
                            existing_context['session_data']['extraction_errors'] = existing_context['session_data'].get('extraction_errors', [])
                            existing_context['session_data']['extraction_errors'].append(f'Required field {field_name} not found at path {field_path}')
                        else:
                            extracted_data[field_name] = default_value
            else:
                # If no extraction rules, extract common data from action result
                if isinstance(action_result, dict):
                    # Extract commonly used fields
                    for key in ['user_message', 'response', 'data', 'result', 'output', 'success', 'error']:
                        if key in action_result:
                            extracted_data[key] = action_result[key]
            
            # Update session data with extracted information
            existing_context['session_data'].update(extracted_data)
            
            # Return the expected output structure
            return {
                'updated_context': existing_context,
                'extracted_data': extracted_data,
                'success': True,
                'context_size': len(existing_context['previous_results']),
                'extracted_fields': list(extracted_data.keys())
            }
                
        except Exception as e:
            # Return the expected outputs even on error
            return {
                'updated_context': existing_context if 'existing_context' in locals() else {'previous_results': [], 'session_data': {}},
                'extracted_data': {},
                'success': False,
                'error': f'Context management failed: {str(e)}'
            }
    
    def _extract_field_value(self, data: any, path: str) -> any:
        """Extract field value using dot notation path"""
        try:
            if not path:
                return data
            
            # Handle array access like data[0].field
            import re
            parts = re.split(r'[\.\[\]]', path)
            parts = [p for p in parts if p]  # Remove empty parts
            
            current = data
            for part in parts:
                if part.isdigit():
                    # Array index
                    index = int(part)
                    if isinstance(current, (list, tuple)) and 0 <= index < len(current):
                        current = current[index]
                    else:
                        return None
                else:
                    # Object property
                    if isinstance(current, dict) and part in current:
                        current = current[part]
                    elif hasattr(current, part):
                        current = getattr(current, part)
                    else:
                        return None
            
            return current
            
        except (KeyError, IndexError, AttributeError, ValueError, TypeError):
            return None
    
    def generate_code(self, language: str = "python") -> str:
        rules = self.config.get('extraction_rules', [])
        retention = self.config.get('context_retention', {})
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Manage context between actions"""
    from jsonpath_ng import parse
    
    action_result = input_data.get('action_result', {{}})
    existing_context = input_data.get('context', {{'previous_results': [], 'session_data': {{}}}})
    
    # Add current result to context
    if action_result:
        existing_context['previous_results'].append(action_result)
    
    # Apply retention policy
    max_results = {retention.get('max_results', 10)}
    retain_errors = {retention.get('retain_errors', False)}
    
    if not retain_errors:
        existing_context['previous_results'] = [
            r for r in existing_context['previous_results'] 
            if r.get('success', True)
        ]
    
    existing_context['previous_results'] = existing_context['previous_results'][-max_results:]
    
    # Extract data based on rules
    extracted = {{}}
    rules = {json.dumps(rules)}
    
    for rule in rules:
        name = rule['name']
        path = rule['path']
        transform = rule.get('transform', 'none')
        
        try:
            jsonpath_expr = parse(path)
            matches = [match.value for match in jsonpath_expr.find(action_result)]
            
            if transform == 'first_item' and matches:
                extracted[name] = matches[0]
            elif transform == 'last_item' and matches:
                extracted[name] = matches[-1]
            elif transform == 'count':
                extracted[name] = len(matches)
            elif transform == 'flatten' and matches:
                extracted[name] = matches
            elif matches:
                extracted[name] = matches[0] if len(matches) == 1 else matches
            else:
                extracted[name] = None
                
        except Exception as e:
            extracted[name] = None
    
    # Store extracted data in session
    existing_context['session_data'].update(extracted)
    
    return {{
        'updated_context': existing_context,
        'extracted_data': extracted
    }}
'''