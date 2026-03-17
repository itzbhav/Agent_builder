"""
Field Mapping Nodes
===================
Nodes for mapping and transforming fields between different systems.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class FieldMapperNode(BaseNode):
    """Maps and transforms fields between different systems"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="field_mapper",
            name="Field Mapper",
            category=NodeCategory.UTILITY,
            description="Maps and transforms fields between different systems with type handling",
            icon="▶️",
            inputs=[
                NodePort(
                    id="input_data",
                    name="Input Data",
                    type="object",
                    required=True,
                    description="Data to map"
                ),
                NodePort(
                    id="field_metadata",
                    name="Field Metadata",
                    type="object",
                    required=False,
                    description="Target system field metadata"
                )
            ],
            outputs=[
                NodePort(
                    id="mapped_data",
                    name="Mapped Data",
                    type="object",
                    description="Transformed data with mapped fields"
                ),
                NodePort(
                    id="validation_errors",
                    name="Validation Errors",
                    type="array",
                    description="Field validation errors"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "mapping_strategy": {
                            "type": "string",
                            "enum": ["direct", "fuzzy", "semantic", "rule_based", "hybrid"],
                            "default": "hybrid",
                            "title": "Mapping Strategy",
                            "description": "How to match fields: direct (exact names), fuzzy (similar names), semantic (AI-based), rule-based (custom logic), hybrid (combination)"
                        },
                        "field_mappings": {
                            "type": "array",
                            "title": "Field Mappings",
                            "description": "Define how source fields map to target fields with type conversions and transformations",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "source": {"type": "string", "title": "Source Field", "description": "Name of the source field"},
                                    "target": {"type": "string", "title": "Target Field", "description": "Name of the target field"},
                                    "type": {
                                        "type": "string",
                                        "enum": ["string", "number", "integer", "float", "boolean", "date", "datetime", "array", "object", "auto"],
                                        "default": "auto",
                                        "title": "Target Data Type",
                                        "description": "Expected data type for the target field"
                                    },
                                    "transform": {
                                        "type": "string",
                                        "enum": ["none", "to_upper", "to_lower", "trim", "normalize_phone", "normalize_email", "to_currency", "iso_to_timestamp", "timestamp_to_iso", "join_array", "split_string", "custom"],
                                        "default": "none",
                                        "title": "Transform Function",
                                        "description": "Built-in transformation to apply to the field value"
                                    },
                                    "required": {
                                        "type": "boolean",
                                        "default": False,
                                        "title": "Required Field",
                                        "description": "Mark field as required - mapping fails if source field is missing"
                                    },
                                    "default_value": {
                                        "type": ["string", "number", "boolean", "null"],
                                        "title": "Default Value",
                                        "description": "Value to use if source field is missing or null"
                                    }
                                },
                                "required": ["source", "target"]
                            },
                            "default": []
                        },
                        "fuzzy_matching": {
                            "type": "object",
                            "title": "Fuzzy Matching Configuration",
                            "description": "Settings for matching similar field names when exact matches aren't found",
                            "properties": {
                                "enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Fuzzy Matching",
                                    "description": "Attempt to match fields with similar names"
                                },
                                "threshold": {
                                    "type": "number",
                                    "minimum": 0.1,
                                    "maximum": 1.0,
                                    "default": 0.7,
                                    "title": "Similarity Threshold",
                                    "description": "Minimum similarity score (0.6=permissive, 0.7=balanced, 0.85=conservative)"
                                }
                            }
                        }
                    },
                    "required": ["mapping_strategy"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Standard API Integration",
                        "description": "Common configuration for mapping between REST APIs",
                        "config": {
                            "mapping_strategy": "hybrid",
                            "field_mappings": [
                                {"source": "user_name", "target": "username", "type": "string", "required": True},
                                {"source": "email_addr", "target": "email", "type": "string", "transform": "normalize_email"},
                                {"source": "created_date", "target": "createdAt", "type": "datetime", "transform": "iso_to_timestamp"}
                            ],
                            "fuzzy_matching": {
                                "enabled": True,
                                "threshold": 0.7
                            }
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Advanced field mapping with multiple transformation modes"""
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            input_data = inputs.get('input_data', inputs.get('input', {}))
            
            # Check if this is a conversation intent - if so, pass through without processing
            if isinstance(input_data, dict):
                intent = input_data.get('intent', input_data.get('tool_name', ''))
                route = input_data.get('route', '')
                
                # Skip processing for conversation intents but preserve context
                if intent == 'conversation' or route == 'conversation':
                    print(f"[FieldMapper] Skipping conversation intent, passing through with context preservation")
                    
                    # Preserve additional context from workflow state if available
                    enriched_data = input_data.copy()
                    workflow_state = context.get('workflow_state')
                    trigger_data = context.get('trigger_data', {})
                    
                    # Add session context if missing
                    if trigger_data and 'session_id' in trigger_data and 'session_id' not in enriched_data:
                        enriched_data['session_id'] = trigger_data['session_id']
                    
                    # Add user message if missing
                    if trigger_data and 'user_input' in trigger_data and 'user_message' not in enriched_data:
                        enriched_data['user_message'] = trigger_data['user_input']
                    
                    return {
                        'mapped_data': enriched_data,
                        'output': enriched_data,
                        'mapped': False,
                        'skipped': True,
                        'reason': 'conversation_intent'
                    }
            
            # Get configuration
            field_mappings = self.config.get('mappings', {})
            mode = self.config.get('mode', 'rename')
            preserve_unmapped = self.config.get('preserve_unmapped', False)
            validation_rules = self.config.get('validation_rules', [])
            
            if not field_mappings:
                return {'output': input_data, 'mapped': True, 'transformations': 0}
            
            result = {}
            transformation_count = 0
            
            # Start with preserved fields if requested
            if preserve_unmapped and isinstance(input_data, dict):
                result = input_data.copy()
            
            if mode == 'rename':
                # Rename fields
                for old_key, new_key in field_mappings.items():
                    if isinstance(input_data, dict) and old_key in input_data:
                        value = input_data[old_key]
                        # Apply validation if specified
                        if self._validate_field_value(old_key, value, validation_rules):
                            result[new_key] = value
                            transformation_count += 1
                            # Remove original key if preserving unmapped
                            if preserve_unmapped and old_key in result:
                                del result[old_key]
                
            elif mode == 'extract':
                # Extract specific fields
                result = {}  # Don't preserve when extracting
                fields_to_extract = field_mappings.get('fields', [])
                for field_name in fields_to_extract:
                    if isinstance(input_data, dict) and field_name in input_data:
                        value = input_data[field_name]
                        if self._validate_field_value(field_name, value, validation_rules):
                            result[field_name] = value
                            transformation_count += 1
            
            elif mode == 'transform':
                # Transform field values using expressions
                for field_name, transform_rule in field_mappings.items():
                    if isinstance(input_data, dict) and field_name in input_data:
                        original_value = input_data[field_name]
                        transformed_value = self._apply_transformation(original_value, transform_rule)
                        if self._validate_field_value(field_name, transformed_value, validation_rules):
                            result[field_name] = transformed_value
                            transformation_count += 1
            
            elif mode == 'flatten':
                # Flatten nested objects
                result = self._flatten_object(input_data, field_mappings.get('separator', '.'))
                transformation_count = len(result)
            
            elif mode == 'nest':
                # Create nested structure
                result = self._nest_object(input_data, field_mappings)
                transformation_count = len(field_mappings)
            
            else:
                return {
                    'output': input_data, 
                    'mapped': False, 
                    'error': f'Unknown mapping mode: {mode}'
                }
            
            return {
                'mapped_data': result,  # Primary output for downstream nodes
                'output': result,
                'mapped': True,
                'mode': mode,
                'transformations': transformation_count,
                'input_fields': len(input_data) if isinstance(input_data, dict) else 1,
                'output_fields': len(result) if isinstance(result, dict) else 1
            }
            
        except Exception as e:
            return {
                'mapped_data': input_data,  # Pass through on error
                'output': input_data,
                'mapped': False,
                'error': f'Field mapping failed: {str(e)}'
            }
    
    def _validate_field_value(self, field_name: str, value: any, validation_rules: list) -> bool:
        """Validate field value against rules"""
        try:
            for rule in validation_rules:
                if rule.get('field') == field_name:
                    rule_type = rule.get('type', 'required')
                    
                    if rule_type == 'required' and (value is None or value == ''):
                        return False
                    elif rule_type == 'type_check':
                        expected_type = rule.get('expected_type', 'string')
                        if expected_type == 'string' and not isinstance(value, str):
                            return False
                        elif expected_type == 'number' and not isinstance(value, (int, float)):
                            return False
                        elif expected_type == 'boolean' and not isinstance(value, bool):
                            return False
            
            return True
            
        except Exception:
            return True  # If validation fails, allow the value
    
    def _apply_transformation(self, value: any, transform_rule: dict) -> any:
        """Apply transformation rule to a value"""
        try:
            rule_type = transform_rule.get('type', 'identity')
            
            if rule_type == 'identity':
                return value
            elif rule_type == 'uppercase' and isinstance(value, str):
                return value.upper()
            elif rule_type == 'lowercase' and isinstance(value, str):
                return value.lower()
            elif rule_type == 'multiply' and isinstance(value, (int, float)):
                factor = transform_rule.get('factor', 1)
                return value * factor
            elif rule_type == 'format' and isinstance(value, (int, float)):
                format_str = transform_rule.get('format', '{:.2f}')
                return format_str.format(value)
            else:
                return value
                
        except Exception:
            return value
    
    def _flatten_object(self, obj: dict, separator: str = '.') -> dict:
        """Flatten nested dictionary"""
        def _flatten_recursive(obj, parent_key=''):
            items = []
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_key = f"{parent_key}{separator}{key}" if parent_key else key
                    if isinstance(value, dict):
                        items.extend(_flatten_recursive(value, new_key).items())
                    else:
                        items.append((new_key, value))
            return dict(items)
        
        return _flatten_recursive(obj)
    
    def _nest_object(self, obj: dict, mapping: dict) -> dict:
        """Create nested structure from flat dictionary"""
        result = {}
        
        for flat_key, nested_path in mapping.items():
            if flat_key in obj:
                value = obj[flat_key]
                keys = nested_path.split('.')
                
                current = result
                for key in keys[:-1]:
                    if key not in current:
                        current[key] = {}
                    current = current[key]
                
                current[keys[-1]] = value
        
        return result
    
    def generate_code(self, language: str = "python") -> str:
        mappings = self.config.get('field_mappings', [])
        fuzzy = self.config.get('fuzzy_matching', {})
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Map fields between systems"""
    import difflib
    from datetime import datetime
    
    data = input_data.get('input_data', {{}})
    metadata = input_data.get('field_metadata', {{}})
    mappings = {json.dumps(mappings)}
    fuzzy_enabled = {fuzzy.get('enabled', True)}
    fuzzy_threshold = {fuzzy.get('threshold', 0.7)}
    
    mapped = {{}}
    errors = []
    
    # Built-in transforms
    transforms = {{
        'iso_to_timestamp': lambda x: int(datetime.fromisoformat(x.replace('Z', '+00:00')).timestamp()),
        'to_upper': lambda x: str(x).upper(),
        'to_lower': lambda x: str(x).lower(),
        'to_bool': lambda x: bool(x),
        'to_int': lambda x: int(x),
        'to_float': lambda x: float(x),
        'join_array': lambda x: ', '.join(x) if isinstance(x, list) else x
    }}
    
    for mapping in mappings:
        source = mapping['source']
        target = mapping['target']
        field_type = mapping.get('type', 'string')
        transform = mapping.get('transform')
        default = mapping.get('default')
        
        # Get value with fuzzy matching
        value = data.get(source)
        
        if value is None and fuzzy_enabled:
            # Try fuzzy matching
            matches = difflib.get_close_matches(source, data.keys(), n=1, cutoff=fuzzy_threshold)
            if matches:
                value = data.get(matches[0])
        
        if value is None:
            if default is not None:
                value = default
            elif mapping.get('required', False):
                errors.append(f"Required field '{{source}}' is missing")
                continue
            else:
                continue
        
        # Apply transformation
        if transform and transform in transforms:
            try:
                value = transforms[transform](value)
            except Exception as e:
                errors.append(f"Transform failed for '{{source}}': {{str(e)}}")
                continue
        
        # Type conversion
        try:
            if field_type == 'integer':
                value = int(value)
            elif field_type == 'float':
                value = float(value)
            elif field_type == 'boolean':
                value = bool(value)
            elif field_type == 'string':
                value = str(value)
        except (ValueError, TypeError) as e:
            errors.append(f"Type conversion failed for '{{source}}': {{str(e)}}")
            continue
        
        mapped[target] = value
    
    return {{
        'mapped_data': mapped,
        'validation_errors': errors
    }}
'''