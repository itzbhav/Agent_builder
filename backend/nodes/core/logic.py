"""
Core Logic Nodes
================
Logic control flow nodes for conditional branching, looping, and error handling.
"""

from typing import Dict, Any
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ConditionalNode(BaseNode):
    """Conditional branching based on expressions"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="conditional",
            name="Conditional",
            category=NodeCategory.LOGIC,
            description="Branch execution based on conditions",
            icon="🔀",
            inputs=[
                NodePort(
                    id="input",
                    name="Input",
                    type="any",
                    required=True,
                    description="Input data to evaluate"
                )
            ],
            outputs=[
                NodePort(
                    id="true",
                    name="True",
                    type="any",
                    description="Output when condition is true"
                ),
                NodePort(
                    id="false",
                    name="False",
                    type="any",
                    description="Output when condition is false"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "condition": {
                            "type": "string",
                            "title": "Condition",
                            "description": "JavaScript expression to evaluate (e.g., input.value > 10)"
                        },
                        "conditions": {
                            "type": "array",
                            "title": "Multiple Conditions",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "expression": {"type": "string"},
                                    "operator": {"type": "string", "enum": ["AND", "OR"]},
                                    "output": {"type": "string"}
                                }
                            }
                        }
                    },
                    "required": ["condition"]
                },
                examples=[
                    {
                        "condition": "input.status === 'active'",
                        "description": "Check if status is active"
                    },
                    {
                        "conditions": [
                            {"expression": "input.value > 100", "operator": "AND"},
                            {"expression": "input.type === 'premium'", "operator": "AND"}
                        ]
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Evaluate condition and return appropriate branch"""
        import re
        import json
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            input_data = inputs.get('input', {})
            
            # Get condition configuration
            condition_expr = self.config.get('condition', 'true')
            conditions = self.config.get('conditions', [])
            
            # If we have multiple conditions, evaluate them
            if conditions:
                result = True
                current_operator = 'AND'
                
                for cond in conditions:
                    expr = cond.get('expression', 'true')
                    operator = cond.get('operator', 'AND')
                    
                    # Convert JS-style expressions to Python
                    expr_py = self._convert_js_to_python(expr)
                    
                    # Evaluate this condition
                    cond_result = self._evaluate_condition(expr_py, input_data, context)
                    
                    # Apply operator logic
                    if current_operator == 'AND':
                        result = result and cond_result
                    elif current_operator == 'OR':
                        result = result or cond_result
                    
                    current_operator = operator
            else:
                # Single condition evaluation
                condition_py = self._convert_js_to_python(condition_expr)
                result = self._evaluate_condition(condition_py, input_data, context)
            
            # Return appropriate output based on result
            if result:
                return {
                    'true': input_data,
                    'branch': 'true',
                    'data': input_data,
                    'condition_result': True
                }
            else:
                return {
                    'false': input_data,
                    'branch': 'false', 
                    'data': input_data,
                    'condition_result': False
                }
                
        except Exception as e:
            # If evaluation fails, default to false branch
            return {
                'false': input_data,
                'branch': 'false',
                'data': input_data,
                'condition_result': False,
                'error': f'Condition evaluation failed: {str(e)}'
            }
    
    def _convert_js_to_python(self, js_expr: str) -> str:
        """Convert JavaScript-style expressions to Python"""
        # Basic conversions
        py_expr = js_expr.replace('===', '==').replace('!==', '!=')
        py_expr = py_expr.replace('&&', ' and ').replace('||', ' or ')
        py_expr = py_expr.replace('!', ' not ')
        
        # Handle input references
        py_expr = py_expr.replace('input.', 'input_data.get("').replace('.', '", {}).get("')
        
        # Close the .get() calls (simple approach)
        open_gets = py_expr.count('.get("') - py_expr.count('")')
        py_expr += '")' * open_gets
        
        return py_expr
    
    def _evaluate_condition(self, condition: str, input_data: dict, context: dict) -> bool:
        """Safely evaluate a condition expression"""
        try:
            # Create safe namespace for evaluation
            namespace = {
                'input_data': input_data,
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
            
            # Evaluate the condition
            result = eval(condition, {"__builtins__": {}}, namespace)
            return bool(result)
            
        except Exception:
            # If evaluation fails, return False
            return False
    
    def generate_code(self, language: str = "python") -> str:
        condition = self.config.get('condition', 'True')
        # Convert JavaScript-style condition to Python
        condition_py = condition.replace('===', '==').replace('!==', '!=')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Conditional branching"""
    try:
        # Evaluate condition
        input = input_data
        condition_result = {condition_py}
        
        if condition_result:
            return {{'branch': 'true', 'data': input_data}}
        else:
            return {{'branch': 'false', 'data': input_data}}
    except Exception as e:
        return {{'branch': 'false', 'error': str(e)}}
'''


class LoopNode(BaseNode):
    """Iterate over arrays or repeat operations"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="loop",
            name="Loop",
            category=NodeCategory.LOGIC,
            description="Iterate over arrays or repeat operations",
            icon="🔀",
            inputs=[
                NodePort(
                    id="items",
                    name="Items",
                    type="array",
                    required=True,
                    description="Array to iterate over"
                )
            ],
            outputs=[
                NodePort(
                    id="item",
                    name="Current Item",
                    type="any",
                    description="Current item in the loop"
                ),
                NodePort(
                    id="completed",
                    name="Completed",
                    type="array",
                    description="All processed items"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "mode": {
                            "type": "string",
                            "title": "Loop Mode",
                            "enum": ["foreach", "while", "times"],
                            "default": "foreach"
                        },
                        "limit": {
                            "type": "number",
                            "title": "Maximum Iterations",
                            "default": 1000
                        },
                        "parallel": {
                            "type": "boolean",
                            "title": "Process in Parallel",
                            "default": False
                        },
                        "batch_size": {
                            "type": "number",
                            "title": "Batch Size (for parallel)",
                            "default": 10
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute loop iteration over items"""
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            items_input = inputs.get('items', [])
            
            print(f"[LoopNode] Inputs: {inputs}")
            print(f"[LoopNode] Items input: {items_input}")
            print(f"[LoopNode] Config: {self.config}")
            
            # Handle different input formats
            if isinstance(items_input, dict):
                if 'data' in items_input:
                    items = items_input['data']
                elif 'items' in items_input:
                    items = items_input['items']
                else:
                    # Convert dict to list of key-value pairs
                    items = [{'key': k, 'value': v} for k, v in items_input.items()]
            elif isinstance(items_input, list):
                items = items_input
            else:
                # Single item - convert to list
                items = [items_input] if items_input is not None else []
            
            # Get configuration (support both 'mode' and 'loop_type' for compatibility)
            mode = self.config.get('loop_type', self.config.get('mode', 'foreach'))
            limit = self.config.get('max_iterations', self.config.get('limit', 1000))
            parallel = self.config.get('parallel', False)
            
            # Limit items to prevent infinite loops
            if len(items) > limit:
                items = items[:limit]
            
            results = []
            
            if mode == 'foreach':
                # Process each item in the array
                for index, item in enumerate(items):
                    if index >= limit:
                        break
                        
                    # Create item output with metadata
                    item_result = {
                        'item': item,
                        'index': index,
                        'total': len(items),
                        'is_first': index == 0,
                        'is_last': index == len(items) - 1
                    }
                    results.append(item_result)
                
                # Return completed items and current processing status
                return {
                    'completed': results,
                    'item': results[0] if results else None,
                    'total_processed': len(results),
                    'total_items': len(items),
                    'has_more': len(items) > limit,
                    'loop_complete': True
                }
                
            elif mode == 'times':
                # Repeat N times (items should be a number in this case)
                count = items[0] if isinstance(items, list) and len(items) > 0 else len(items)
                if not isinstance(count, (int, float)):
                    count = int(count) if str(count).isdigit() else 1
                
                count = min(count, limit)  # Apply limit
                
                for i in range(count):
                    item_result = {
                        'item': i,
                        'index': i,
                        'total': count,
                        'is_first': i == 0,
                        'is_last': i == count - 1
                    }
                    results.append(item_result)
                
                return {
                    'completed': results,
                    'item': results[0] if results else None,
                    'total_processed': len(results),
                    'total_items': count,
                    'loop_complete': True
                }
                
            elif mode == 'while':
                # While loop (simplified - just process items until condition would be false)
                # In a real implementation, this would need condition evaluation
                for index, item in enumerate(items):
                    if index >= limit:
                        break
                        
                    # For now, process all items (condition evaluation would go here)
                    item_result = {
                        'item': item,
                        'index': index,
                        'total': len(items),
                        'is_first': index == 0,
                        'is_last': index == len(items) - 1
                    }
                    results.append(item_result)
                
                return {
                    'completed': results,
                    'item': results[0] if results else None,
                    'total_processed': len(results),
                    'total_items': len(items),
                    'loop_complete': True
                }
            
            else:
                return {
                    'completed': [],
                    'error': f'Unknown loop mode: {mode}',
                    'loop_complete': False
                }
                
        except Exception as e:
            return {
                'completed': [],
                'error': f'Loop execution failed: {str(e)}',
                'loop_complete': False
            }
    
    def generate_code(self, language: str = "python") -> str:
        mode = self.config.get('mode', 'foreach')
        parallel = self.config.get('parallel', False)
        
        if parallel:
            return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Parallel loop execution"""
    import asyncio
    
    items = input_data.get('items', [])
    results = []
    
    async def process_item(item, index):
        # Process each item
        result = await context['process_loop_item'](item, index)
        return result
    
    # Process in parallel
    tasks = [process_item(item, i) for i, item in enumerate(items)]
    results = await asyncio.gather(*tasks)
    
    return {{'completed': results, 'count': len(results)}}
'''
        else:
            return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Sequential loop execution"""
    items = input_data.get('items', [])
    results = []
    
    for i, item in enumerate(items):
        # Process each item
        result = await context['process_loop_item'](item, i)
        results.append(result)
    
    return {{'completed': results, 'count': len(results)}}
'''


class TryCatchNode(BaseNode):
    """Error handling with try/catch logic"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="try_catch",
            name="Try/Catch",
            category=NodeCategory.LOGIC,
            description="Handle errors gracefully",
            icon="🔀",
            inputs=[
                NodePort(
                    id="input",
                    name="Input",
                    type="any",
                    required=True,
                    description="Input to process"
                )
            ],
            outputs=[
                NodePort(
                    id="success",
                    name="Success",
                    type="any",
                    description="Output on success"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error information"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "retry": {
                            "type": "object",
                            "title": "Retry Configuration",
                            "properties": {
                                "enabled": {"type": "boolean", "default": False},
                                "max_attempts": {"type": "number", "default": 3},
                                "delay": {"type": "number", "default": 1000}
                            }
                        },
                        "error_handling": {
                            "type": "string",
                            "title": "Error Handling",
                            "enum": ["continue", "throw", "default_value"],
                            "default": "continue"
                        },
                        "default_value": {
                            "type": "any",
                            "title": "Default Value on Error"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute with error handling and retry logic"""
        import asyncio
        import traceback
        from datetime import datetime
        import json
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        input_data = inputs.get('input', {}) or inputs.get('trigger', {})
        
        # Get configuration from workflow node config
        retry_attempts = self.config.get('retry_attempts', 1)
        on_error = self.config.get('on_error', 'continue')
        error_response_template = self.config.get('error_response_template', None)
        
        # Check if this is already an error object from another node
        if isinstance(input_data, dict) and input_data.get('error'):
            # This is an error from a previous node
            error_message = input_data.get('error', 'Unknown error')
            error_type = 'NodeExecutionError'
            
            # Extract additional context from workflow state
            workflow_state = context.get('workflow_state')
            current_route = 'unknown'
            if workflow_state:
                # Try to get the current route/intent from workflow state
                for node_id, node_exec in workflow_state.nodes.items():
                    if node_exec.output and isinstance(node_exec.output, dict):
                        if 'route' in node_exec.output:
                            current_route = node_exec.output['route']
                            break
            
            # Format error response using template if provided
            if error_response_template:
                # Replace template variables
                formatted_response = error_response_template.replace('{{error_message}}', str(error_message))
                formatted_response = formatted_response.replace('{{error_type}}', error_type)
                formatted_response = formatted_response.replace('{{timestamp}}', datetime.now().isoformat())
                
                try:
                    # Parse the template as JSON to return structured data
                    error_output = json.loads(formatted_response)
                    # Add route information
                    error_output['tool_used'] = current_route
                except:
                    # If template is not valid JSON, return as message
                    error_output = {
                        'response': formatted_response,
                        'success': False,
                        'agent_id': 'notion_agent_v1',
                        'tool_used': current_route,
                        'confidence': 1.0
                    }
            else:
                # Default error format
                error_output = {
                    'response': f"I encountered an error while processing your request: {error_message}",
                    'success': False,
                    'agent_id': 'notion_agent_v1',
                    'tool_used': current_route,
                    'error': {
                        'type': error_type,
                        'message': str(error_message),
                        'timestamp': datetime.now().isoformat()
                    }
                }
            
            # Return through error port
            return {
                'error': error_output,
                'success': error_output,  # Also put on success port for compatibility
                'status': 'error',
                'execution_time': datetime.now().isoformat()
            }
        
        # Otherwise, handle as a try-catch for future operations
        # For now, just pass through since we're handling errors after they occur
        return {
            'success': input_data,
            'status': 'success',
            'execution_time': datetime.now().isoformat()
        }
    
    def generate_code(self, language: str = "python") -> str:
        import json
        retry_config = self.config.get('retry', {})
        error_handling = self.config.get('error_handling', 'continue')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Try/Catch error handling"""
    import asyncio
    import traceback
    
    retry_enabled = {retry_config.get('enabled', False)}
    max_attempts = {retry_config.get('max_attempts', 3)}
    retry_delay = {retry_config.get('delay', 1000)} / 1000  # Convert to seconds
    
    attempt = 0
    last_error = None
    
    while attempt < (max_attempts if retry_enabled else 1):
        try:
            # Execute protected code
            result = await context['execute_protected'](input_data)
            return {{'success': True, 'data': result}}
        except Exception as e:
            last_error = e
            attempt += 1
            
            if retry_enabled and attempt < max_attempts:
                await asyncio.sleep(retry_delay)
                continue
            
            # Handle error based on configuration
            if '{error_handling}' == 'throw':
                raise
            elif '{error_handling}' == 'default_value':
                return {{'success': False, 'data': {json.dumps(self.config.get('default_value'))}}}
            else:
                return {{'success': False, 'error': str(e), 'traceback': traceback.format_exc()}}
'''