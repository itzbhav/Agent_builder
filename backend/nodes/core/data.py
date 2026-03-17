"""
Core Data Processing Nodes
==========================
Data transformation and processing nodes for mapping, filtering, and aggregating data.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class MapDataNode(BaseNode):
    """Transform data structure using mapping rules"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="map_data",
            name="Map Data",
            category=NodeCategory.TRANSFORM,
            description="Transform data structure using mapping rules",
            icon="🔄",
            inputs=[
                NodePort(
                    id="input",
                    name="Input",
                    type="any",
                    required=True,
                    description="Data to transform"
                )
            ],
            outputs=[
                NodePort(
                    id="output",
                    name="Output",
                    type="any",
                    description="Transformed data"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "mapping": {
                            "type": "object",
                            "title": "Field Mapping",
                            "description": "Map input fields to output fields",
                            "additionalProperties": {"type": "string"}
                        },
                        "mode": {
                            "type": "string",
                            "title": "Mapping Mode",
                            "enum": ["simple", "template", "jsonpath"],
                            "default": "simple"
                        },
                        "keep_unmapped": {
                            "type": "boolean",
                            "title": "Keep Unmapped Fields",
                            "default": False
                        }
                    },
                    "required": ["mapping"]
                },
                examples=[
                    {
                        "mapping": {
                            "user_name": "{{input.name}}",
                            "user_email": "{{input.email}}",
                            "timestamp": "{{now()}}"
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Transform data using configured mapping rules"""
        import re
        import json
        from datetime import datetime
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            input_data = inputs.get('input', {})
            
            print(f"[MapDataNode] Inputs: {inputs}")
            print(f"[MapDataNode] Input data: {input_data}")
            
            # Get configuration
            mapping = self.config.get('mapping', {})
            mode = self.config.get('mode', 'simple')
            keep_unmapped = self.config.get('keep_unmapped', False)
            
            print(f"[MapDataNode] Mapping: {mapping}")
            print(f"[MapDataNode] Mode: {mode}")
            
            if not mapping:
                return {'output': input_data}
            
            result = {}
            
            # Keep unmapped fields if requested
            if keep_unmapped:
                result = input_data.copy() if isinstance(input_data, dict) else {}
            
            # Apply mapping based on mode
            if mode == 'simple':
                result.update(self._apply_simple_mapping(mapping, input_data))
            elif mode == 'template':
                result.update(self._apply_template_mapping(mapping, input_data, context))
            elif mode == 'jsonpath':
                result.update(self._apply_jsonpath_mapping(mapping, input_data))
            
            print(f"[MapDataNode] Final result: {result}")
            return {'output': result}
            
        except Exception as e:
            return {
                'output': input_data,
                'error': f'Data mapping failed: {str(e)}'
            }
    
    def _apply_simple_mapping(self, mapping: dict, input_data: dict) -> dict:
        """Apply simple field-to-field mapping"""
        result = {}
        
        for output_key, input_key in mapping.items():
            if isinstance(input_data, dict) and input_key in input_data:
                result[output_key] = input_data[input_key]
            elif hasattr(input_data, input_key):
                result[output_key] = getattr(input_data, input_key)
            else:
                # Handle nested keys like "user.name"
                value = self._get_nested_value(input_data, input_key)
                if value is not None:
                    result[output_key] = value
        
        return result
    
    def _apply_template_mapping(self, mapping: dict, input_data: dict, context: dict) -> dict:
        """Apply template-based mapping with variable substitution"""
        result = {}
        
        for output_key, template in mapping.items():
            if isinstance(template, str):
                # Check if template is a single variable reference
                if template.startswith('{{') and template.endswith('}}') and template.count('{{') == 1:
                    # Extract the variable path
                    var_path = template[2:-2].strip()
                    if var_path.startswith('input.'):
                        # Direct variable reference - return the actual value
                        nested_value = self._get_nested_value(input_data, var_path[6:])
                        if nested_value is not None:
                            result[output_key] = nested_value
                            print(f"[MapDataNode] Direct assignment {output_key} = {nested_value}")
                            continue
                
                # Replace variables in template
                value = template
                
                # Replace input data variables (including nested paths)
                if isinstance(input_data, dict):
                    # Handle nested paths like {{input.data.items}}
                    import re
                    input_patterns = re.findall(r'\{\{input\.([^}]+)\}\}', value)
                    for pattern in input_patterns:
                        nested_value = self._get_nested_value(input_data, pattern)
                        print(f"[MapDataNode] Looking for pattern: {pattern}, found: {nested_value}")
                        if nested_value is not None:
                            if isinstance(nested_value, (dict, list)):
                                import json
                                value = value.replace(f'{{{{input.{pattern}}}}}', json.dumps(nested_value))
                            else:
                                value = value.replace(f'{{{{input.{pattern}}}}}', str(nested_value))
                            print(f"[MapDataNode] After replacement: {value}")
                    
                    # Handle simple replacements
                    for key, val in input_data.items():
                        value = value.replace(f'{{{{{key}}}}}', str(val))
                
                # Replace context variables
                for key, val in context.items():
                    if isinstance(val, (str, int, float, bool)):
                        value = value.replace(f'{{{{context.{key}}}}}', str(val))
                
                # Handle special variables
                value = value.replace('{{timestamp}}', datetime.now().isoformat())
                value = value.replace('{{date}}', datetime.now().date().isoformat())
                
                result[output_key] = value
                print(f"[MapDataNode] Set {output_key} = {value}")
            else:
                result[output_key] = template
                print(f"[MapDataNode] Set {output_key} = {template} (no string)")
        
        return result
    
    def _apply_jsonpath_mapping(self, mapping: dict, input_data: dict) -> dict:
        """Apply JSONPath-style mapping (simplified implementation)"""
        result = {}
        
        for output_key, path in mapping.items():
            if isinstance(path, str):
                # Simplified JSONPath implementation
                if path.startswith('$.'):
                    # Remove $. prefix
                    path = path[2:]
                
                value = self._get_nested_value(input_data, path)
                if value is not None:
                    result[output_key] = value
            else:
                result[output_key] = path
        
        return result
    
    def _get_nested_value(self, data: any, path: str) -> any:
        """Get value from nested object using dot notation"""
        try:
            if not isinstance(data, dict):
                return None
            
            keys = path.split('.')
            value = data
            
            for key in keys:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                elif isinstance(value, list) and key.isdigit():
                    index = int(key)
                    if 0 <= index < len(value):
                        value = value[index]
                    else:
                        return None
                else:
                    return None
            
            return value
            
        except (KeyError, IndexError, ValueError, TypeError):
            return None
    
    def generate_code(self, language: str = "python") -> str:
        mapping = self.config.get('mapping', {})
        keep_unmapped = self.config.get('keep_unmapped', False)
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Map data transformation"""
    from datetime import datetime
    import re
    
    mapping = {json.dumps(mapping)}
    result = {{}}
    
    # Apply mappings
    for output_key, template in mapping.items():
        # Simple template replacement
        value = template
        
        # Replace {{{{input.field}}}} patterns
        for match in re.findall(r'{{{{input\\.([^}}]+)}}}}', template):
            field_value = input_data
            for part in match.split('.'):
                if isinstance(field_value, dict):
                    field_value = field_value.get(part, '')
                else:
                    field_value = ''
                    break
            value = value.replace(f'{{{{input.{match}}}}}', str(field_value))
        
        # Replace {{{{now()}}}} with current timestamp
        value = value.replace('{{{{now()}}}}', datetime.now().isoformat())
        
        result[output_key] = value
    
    # Keep unmapped fields if configured
    if {keep_unmapped}:
        for key, value in input_data.items():
            if key not in result:
                result[key] = value
    
    return result
'''


class FilterNode(BaseNode):
    """Filter arrays based on conditions"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="filter",
            name="Filter",
            category=NodeCategory.TRANSFORM,
            description="Filter arrays based on conditions",
            icon="🔄",
            inputs=[
                NodePort(
                    id="items",
                    name="Items",
                    type="array",
                    required=True,
                    description="Array to filter"
                )
            ],
            outputs=[
                NodePort(
                    id="filtered",
                    name="Filtered",
                    type="array",
                    description="Filtered items"
                ),
                NodePort(
                    id="rejected",
                    name="Rejected",
                    type="array",
                    description="Items that didn't match"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "condition": {
                            "type": "string",
                            "title": "Filter Condition",
                            "description": "JavaScript expression (item available as 'item')"
                        },
                        "filters": {
                            "type": "array",
                            "title": "Multiple Filters",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "field": {"type": "string"},
                                    "operator": {
                                        "type": "string",
                                        "enum": ["equals", "not_equals", "contains", "greater_than", "less_than", "in", "not_in"]
                                    },
                                    "value": {"type": "any"}
                                }
                            }
                        }
                    }
                },
                examples=[
                    {
                        "condition": "item.active === true && item.value > 100"
                    },
                    {
                        "filters": [
                            {"field": "status", "operator": "equals", "value": "active"},
                            {"field": "priority", "operator": "greater_than", "value": 5}
                        ]
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Filter array items based on condition"""
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            items_input = inputs.get('items', [])
            
            print(f"[FilterNode] Inputs received: {inputs}")
            print(f"[FilterNode] Items input: {items_input}")
            
            # Handle different input formats
            if isinstance(items_input, dict):
                # Check if this looks like a mapped data structure
                if 'items' in items_input and isinstance(items_input['items'], list):
                    items = items_input['items']
                elif 'data' in items_input:
                    if isinstance(items_input['data'], dict) and 'items' in items_input['data']:
                        items = items_input['data']['items']
                    else:
                        items = items_input['data']
                elif 'filtered' in items_input:
                    items = items_input['filtered']
                elif 'completed' in items_input:
                    items = items_input['completed']
                else:
                    # Check if any value is a list - use that
                    list_values = [v for v in items_input.values() if isinstance(v, list)]
                    if list_values:
                        items = list_values[0]
                    else:
                        # Convert dict values to list
                        items = list(items_input.values())
            elif isinstance(items_input, list):
                items = items_input
            else:
                # Single item - convert to list
                items = [items_input] if items_input is not None else []
            
            print(f"[FilterNode] Extracted items: {items}")
            
            # Get configuration
            condition = self.config.get('condition', 'true')
            mode = self.config.get('mode', 'include')
            limit = self.config.get('limit', None)
            
            print(f"[FilterNode] Using condition: {condition}")
            
            filtered_items = []
            rejected_items = []
            
            for index, item in enumerate(items):
                try:
                    # Evaluate condition for this item
                    condition_result = self._evaluate_filter_condition(condition, item, index, context)
                    print(f"[FilterNode] Item {index}: {item}, condition result: {condition_result}")
                    
                    if condition_result:
                        if mode == 'include':
                            filtered_items.append(item)
                        else:  # mode == 'exclude'
                            rejected_items.append(item)
                    else:
                        if mode == 'include':
                            rejected_items.append(item)
                        else:  # mode == 'exclude'
                            filtered_items.append(item)
                    
                    # Apply limit if specified
                    if limit and len(filtered_items) >= limit:
                        # Add remaining items to rejected
                        rejected_items.extend(items[index + 1:])
                        break
                        
                except Exception as e:
                    # If condition evaluation fails, treat as rejected
                    rejected_items.append(item)
            
            result = {
                'filtered': filtered_items,
                'rejected': rejected_items,
                'total_input': len(items),
                'total_filtered': len(filtered_items),
                'total_rejected': len(rejected_items)
            }
            print(f"[FilterNode] Returning result: {result}")
            return result
            
        except Exception as e:
            # Return original items if filtering fails
            return {
                'filtered': items if 'items' in locals() else [],
                'rejected': [],
                'error': f'Filter execution failed: {str(e)}'
            }
    
    def _evaluate_filter_condition(self, condition: str, item: any, index: int, context: dict) -> bool:
        """Evaluate filter condition for an item"""
        try:
            # Convert JavaScript-style condition to Python
            condition_py = condition.replace('===', '==').replace('!==', '!=')
            condition_py = condition_py.replace('&&', ' and ').replace('||', ' or ')
            condition_py = condition_py.replace('!', ' not ')
            
            print(f"[FilterNode] Original condition: {condition}")
            print(f"[FilterNode] Python condition: {condition_py}")
            print(f"[FilterNode] Item data: {item}")
            
            # Handle item property access - use regex for proper replacement
            import re
            if isinstance(item, dict):
                # Replace item.property with item_obj.get('property')
                condition_py = re.sub(r'item\.(\w+)', r'item_obj.get("\1")', condition_py)
            else:
                # Replace item.property with getattr(item_obj, 'property')
                condition_py = re.sub(r'item\.(\w+)', r'getattr(item_obj, "\1", None)', condition_py)
            
            print(f"[FilterNode] Final condition: {condition_py}")
            
            # Create safe namespace for evaluation  
            namespace = {
                'item': item,
                'item_obj': item,
                'index': index,
                'context': context,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'True': True,
                'False': False,
                'None': None
            }
            
            # Add item properties to namespace if item is a dict
            if isinstance(item, dict):
                namespace.update(item)
            
            # Evaluate the condition
            result = eval(condition_py, {"__builtins__": {}}, namespace)
            return bool(result)
            
        except Exception:
            # If evaluation fails, return False (don't include item)
            return False
    
    def generate_code(self, language: str = "python") -> str:
        condition = self.config.get('condition')
        filters = self.config.get('filters', [])
        
        if condition:
            # Convert JavaScript condition to Python
            condition_py = condition.replace('===', '==').replace('!==', '!=')
            
            return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Filter by condition"""
    items = input_data.get('items', [])
    filtered = []
    rejected = []
    
    for item in items:
        try:
            # Evaluate condition
            if {condition_py}:
                filtered.append(item)
            else:
                rejected.append(item)
        except:
            rejected.append(item)
    
    return {{'filtered': filtered, 'rejected': rejected}}
'''
        else:
            # Use structured filters
            return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Filter by rules"""
    items = input_data.get('items', [])
    filters = {json.dumps(filters)}
    filtered = []
    rejected = []
    
    def check_filter(item, filter_rule):
        field = filter_rule['field']
        operator = filter_rule['operator']
        value = filter_rule['value']
        
        item_value = item.get(field) if isinstance(item, dict) else getattr(item, field, None)
        
        if operator == 'equals':
            return item_value == value
        elif operator == 'not_equals':
            return item_value != value
        elif operator == 'contains':
            return value in str(item_value)
        elif operator == 'greater_than':
            return item_value > value
        elif operator == 'less_than':
            return item_value < value
        elif operator == 'in':
            return item_value in value
        elif operator == 'not_in':
            return item_value not in value
        return False
    
    for item in items:
        if all(check_filter(item, f) for f in filters):
            filtered.append(item)
        else:
            rejected.append(item)
    
    return {{'filtered': filtered, 'rejected': rejected}}
'''


class AggregateNode(BaseNode):
    """Aggregate data using various operations"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="aggregate",
            name="Aggregate",
            category=NodeCategory.TRANSFORM,
            description="Aggregate data using sum, count, average, etc.",
            icon="🔄",
            inputs=[
                NodePort(
                    id="items",
                    name="Items",
                    type="array",
                    required=True,
                    description="Data to aggregate"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Aggregation results"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "operations": {
                            "type": "array",
                            "title": "Aggregation Operations",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string", "title": "Result Name"},
                                    "operation": {
                                        "type": "string",
                                        "enum": ["count", "sum", "average", "min", "max", "group_by"]
                                    },
                                    "field": {"type": "string", "title": "Field to Aggregate"},
                                    "group_by": {"type": "string", "title": "Group By Field"}
                                }
                            }
                        }
                    },
                    "required": ["operations"]
                },
                examples=[
                    {
                        "operations": [
                            {"name": "total_count", "operation": "count"},
                            {"name": "total_value", "operation": "sum", "field": "value"},
                            {"name": "avg_value", "operation": "average", "field": "value"}
                        ]
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Aggregate data using various operations"""
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            items_input = inputs.get('items', [])
            
            print(f"[AggregateNode] Inputs: {inputs}")
            print(f"[AggregateNode] Items input: {items_input}")
            print(f"[AggregateNode] Operations: {self.config.get('operations', [])}")
            
            # Handle different input formats
            if isinstance(items_input, dict):
                if 'completed' in items_input:
                    # Handle loop node output - extract items from metadata
                    items = []
                    for item_data in items_input['completed']:
                        if isinstance(item_data, dict) and 'item' in item_data:
                            items.append(item_data['item'])
                        else:
                            items.append(item_data)
                elif 'items' in items_input:
                    items = items_input['items']
                elif 'data' in items_input:
                    items = items_input['data']
                else:
                    # Convert dict values to list
                    items = list(items_input.values())
            elif isinstance(items_input, list):
                items = items_input
            else:
                # Single item - convert to list
                items = [items_input] if items_input is not None else []
            
            # Get configuration
            operations = self.config.get('operations', [])
            
            if not operations:
                # Default operation - count
                operations = [{"name": "count", "operation": "count"}]
            
            results = {}
            
            for op in operations:
                # Support both 'name' and 'output_field' for compatibility
                op_name = op.get('output_field', op.get('name', op.get('operation', 'result')))
                operation = op.get('operation', 'count')
                field = op.get('field')
                group_by = op.get('group_by')
                
                try:
                    if operation == 'count':
                        results[op_name] = len(items)
                    
                    elif operation == 'sum':
                        total = 0
                        for item in items:
                            value = self._get_field_value(item, field)
                            if isinstance(value, (int, float)):
                                total += value
                        results[op_name] = total
                    
                    elif operation == 'average':
                        values = []
                        for item in items:
                            value = self._get_field_value(item, field)
                            if isinstance(value, (int, float)):
                                values.append(value)
                        results[op_name] = sum(values) / len(values) if values else 0
                    
                    elif operation == 'min':
                        values = []
                        for item in items:
                            value = self._get_field_value(item, field)
                            if isinstance(value, (int, float)):
                                values.append(value)
                        results[op_name] = min(values) if values else None
                    
                    elif operation == 'max':
                        values = []
                        for item in items:
                            value = self._get_field_value(item, field)
                            if isinstance(value, (int, float)):
                                values.append(value)
                        results[op_name] = max(values) if values else None
                    
                    elif operation == 'group_by':
                        groups = {}
                        for item in items:
                            group_key = self._get_field_value(item, group_by)
                            group_key_str = str(group_key) if group_key is not None else 'null'
                            
                            if group_key_str not in groups:
                                groups[group_key_str] = []
                            groups[group_key_str].append(item)
                        
                        # Count items in each group
                        group_counts = {k: len(v) for k, v in groups.items()}
                        results[op_name] = {
                            'groups': groups,
                            'counts': group_counts,
                            'total_groups': len(groups)
                        }
                    
                    else:
                        results[op_name] = f"Unknown operation: {operation}"
                        
                except Exception as e:
                    results[op_name] = f"Error: {str(e)}"
            
            return {
                'result': results,
                'total_items': len(items),
                'operations_completed': len(operations)
            }
            
        except Exception as e:
            return {
                'result': {},
                'error': f'Aggregation failed: {str(e)}',
                'total_items': 0
            }
    
    def _get_field_value(self, item: any, field: str) -> any:
        """Get field value from item, supporting nested access"""
        if not field:
            return item
        
        try:
            if isinstance(item, dict):
                # Support nested field access with dot notation
                if '.' in field:
                    value = item
                    for key in field.split('.'):
                        if isinstance(value, dict) and key in value:
                            value = value[key]
                        else:
                            return None
                    return value
                else:
                    return item.get(field)
            elif hasattr(item, field):
                return getattr(item, field)
            else:
                return None
        except (KeyError, AttributeError, TypeError):
            return None
    
    def generate_code(self, language: str = "python") -> str:
        operations = self.config.get('operations', [])
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Aggregate data"""
    from statistics import mean
    from collections import defaultdict
    
    items = input_data.get('items', [])
    operations = {json.dumps(operations)}
    result = {{}}
    
    for op in operations:
        op_name = op['name']
        op_type = op['operation']
        field = op.get('field')
        
        if op_type == 'count':
            result[op_name] = len(items)
        
        elif op_type == 'sum' and field:
            values = [item.get(field, 0) if isinstance(item, dict) else 0 for item in items]
            result[op_name] = sum(values)
        
        elif op_type == 'average' and field:
            values = [item.get(field, 0) if isinstance(item, dict) else 0 for item in items]
            result[op_name] = mean(values) if values else 0
        
        elif op_type == 'min' and field:
            values = [item.get(field, float('inf')) if isinstance(item, dict) else float('inf') for item in items]
            result[op_name] = min(values) if values else None
        
        elif op_type == 'max' and field:
            values = [item.get(field, float('-inf')) if isinstance(item, dict) else float('-inf') for item in items]
            result[op_name] = max(values) if values else None
        
        elif op_type == 'group_by':
            group_field = op.get('group_by')
            if group_field:
                groups = defaultdict(list)
                for item in items:
                    if isinstance(item, dict):
                        key = item.get(group_field, 'unknown')
                        groups[key].append(item)
                result[op_name] = dict(groups)
    
    return result
'''