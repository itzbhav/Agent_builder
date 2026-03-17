"""
Core Response Nodes
===================
Response formatting and output nodes for handling workflow results.
"""

from typing import Dict, Any
import json
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ResponseNode(BaseNode):
    """Format and return response"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="response",
            name="Response",
            category=NodeCategory.OUTPUT,
            description="Format and return the final response",
            icon="⬇️",
            inputs=[
                NodePort(
                    id="data",
                    name="Data",
                    type="any",
                    required=True,
                    description="Data to return"
                )
            ],
            outputs=[],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "format": {
                            "type": "string",
                            "title": "Response Format",
                            "enum": ["json", "text", "html", "xml"],
                            "default": "json"
                        },
                        "template": {
                            "type": "string",
                            "title": "Response Template",
                            "description": "Template for formatting the response"
                        },
                        "status_code": {
                            "type": "number",
                            "title": "HTTP Status Code",
                            "default": 200
                        },
                        "headers": {
                            "type": "object",
                            "title": "Response Headers",
                            "additionalProperties": {"type": "string"}
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Format and return the final response"""
        import json
        import re
        from datetime import datetime
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            print(f"[ResponseFormatter] Inputs: {inputs}")
            # Check for data on multiple possible input ports
            data = inputs.get('data') or inputs.get('tool_result') or inputs.get('response') or inputs.get('result', {})
            print(f"[ResponseFormatter] Tool result: {data}")
            
            # Extract tool name from workflow state if available
            workflow_state = context.get('workflow_state')
            tool_name = 'unknown'
            if workflow_state and hasattr(workflow_state, 'variables'):
                tool_name = workflow_state.variables.get('_current_route', workflow_state.variables.get('_current_intent', 'unknown'))
                print(f"[ResponseFormatter] Tool name from workflow state: {tool_name}")
            
            # Special handling for tool/integration success responses
            if isinstance(data, dict) and 'success' in data and isinstance(data['success'], dict):
                success_data = data['success']
                if 'result' in success_data:
                    result = success_data['result']
                    if result.get('success'):
                        # This is a successful tool/integration operation
                        operation = result.get('operation', 'unknown')
                        print(f"[ResponseFormatter] Detected successful {operation} operation")
                        # Return the response directly - it should already be properly formatted by LLM
                        if 'response' in data:
                            formatted_data = data['response']
                        else:
                            # Generic success message
                            item_id = result.get('id', result.get('page_id', 'unknown'))
                            formatted_data = {
                                "message": f"Successfully completed {operation} (ID: {item_id[:8]}...)",
                                "success": True,
                                "operation": operation
                            }
                        
                        if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                            context['workflow_state'].variables['_final_response'] = formatted_data
                        
                        return {
                            'response': formatted_data,
                            'status_code': 200,
                            'headers': {'Content-Type': 'application/json'},
                            'format': 'json'
                        }
            
            # Get configuration
            format_type = self.config.get('format', 'json')
            template = self.config.get('template', '')
            status_code = self.config.get('status_code', 200)
            headers = self.config.get('headers', {})
            
            # Format the response based on type
            if format_type == 'json':
                # JSON response
                if template:
                    # Check if template is a reference to a stored template
                    templates = self.config.get('templates', {})
                    if template in templates:
                        template_content = templates[template]
                    else:
                        template_content = template
                    
                    # Prepare data for template - map fields appropriately
                    template_data = {}
                    if isinstance(data, dict):
                        template_data = data.copy()
                        # Map common fields for ADK standard
                        if 'response' in data and 'main_response' not in data:
                            template_data['main_response'] = data['response']
                        if 'tool_used' in data and 'tool_name' not in data:
                            template_data['tool_name'] = data['tool_used']
                    
                    # Apply template to data  
                    print(f"[ResponseFormatter] Template: {template_content}")
                    print(f"[ResponseFormatter] Template data: {template_data}")
                    response_content = self._apply_template(template_content, template_data, context)
                    print(f"[ResponseFormatter] Template applied, raw content: {response_content[:500]}")
                    try:
                        # Try to parse as JSON
                        formatted_data = json.loads(response_content)
                        print(f"[ResponseFormatter] Successfully parsed JSON response")
                    except json.JSONDecodeError as e:
                        print(f"[ResponseFormatter] JSON parse error: {e}")
                        # If not valid JSON, just return as plain text string
                        formatted_data = response_content
                else:
                    formatted_data = data
                
                # Set final response variable for workflow
                if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                    context['workflow_state'].variables['_final_response'] = formatted_data
                
                final_response = {
                    'response': formatted_data,
                    'status_code': status_code,
                    'headers': {**headers, 'Content-Type': 'application/json'},
                    'format': 'json'
                }
                print(f"[ResponseFormatter] Final response structure: {json.dumps(final_response, indent=2)[:500]}")
                return final_response
                
            elif format_type == 'text':
                # Plain text response
                if template:
                    response_content = self._apply_template(template, data, context)
                else:
                    # Convert data to text
                    response_content = str(data)
                
                # Set final response variable for workflow
                if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                    context['workflow_state'].variables['_final_response'] = response_content
                
                return {
                    'response': response_content,
                    'status_code': status_code,
                    'headers': {**headers, 'Content-Type': 'text/plain'},
                    'format': 'text'
                }
                
            elif format_type == 'html':
                # HTML response
                if template:
                    response_content = self._apply_template(template, data, context)
                else:
                    # Simple HTML wrapper
                    response_content = f'<html><body><pre>{json.dumps(data, indent=2)}</pre></body></html>'
                
                # Set final response variable for workflow
                if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                    context['workflow_state'].variables['_final_response'] = response_content
                
                return {
                    'response': response_content,
                    'status_code': status_code,
                    'headers': {**headers, 'Content-Type': 'text/html'},
                    'format': 'html'
                }
                
            elif format_type == 'xml':
                # XML response
                if template:
                    response_content = self._apply_template(template, data, context)
                else:
                    # Simple XML conversion
                    response_content = self._dict_to_xml(data)
                
                # Set final response variable for workflow
                if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                    context['workflow_state'].variables['_final_response'] = response_content
                
                return {
                    'response': response_content,
                    'status_code': status_code,
                    'headers': {**headers, 'Content-Type': 'application/xml'},
                    'format': 'xml'
                }
            
            else:
                # Default to returning data as-is
                if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                    context['workflow_state'].variables['_final_response'] = data
                return {
                    'response': data,
                    'status_code': status_code,
                    'headers': headers,
                    'format': format_type
                }
                
        except Exception as e:
            # Error fallback
            error_response = {
                'error': str(e),
                'message': 'Response formatting failed'
            }
            if 'workflow_state' in context and hasattr(context['workflow_state'], 'variables'):
                context['workflow_state'].variables['_final_response'] = error_response
            return {
                'response': error_response,
                'status_code': 500,
                'headers': {'Content-Type': 'application/json'},
                'format': 'json'
            }
    
    def _apply_template(self, template: str, data: dict, context: dict) -> str:
        """Apply template with variable substitution"""
        result = template
        
        print(f"[ResponseFormatter] _apply_template called with:")
        print(f"[ResponseFormatter] Template: {template}")
        print(f"[ResponseFormatter] Data: {data}")
        
        # Replace data variables - handle both {{var}} and {{{var}}}
        # Special case: replace {{data}} with the entire data object
        if isinstance(data, dict):
            data_json = json.dumps(data)
            result = result.replace('{{data}}', data_json)
            result = result.replace('{{{data}}}', data_json)
            
            # First handle nested object access patterns like {{object.property}}
            import re
            nested_patterns = re.findall(r'\{\{([^}]+\.[^}]+)\}\}', result)
            for pattern in nested_patterns:
                value = self._get_nested_value(data, pattern)
                if value is not None:
                    if isinstance(value, (dict, list)):
                        json_value = json.dumps(value)
                        result = result.replace(f'{{{{{pattern}}}}}', json_value)
                    elif isinstance(value, str):
                        result = result.replace(f'{{{{{pattern}}}}}', json.dumps(value))
                    else:
                        result = result.replace(f'{{{{{pattern}}}}}', str(value))
            
            # Process individual keys
            for key, value in data.items():
                # Handle boolean values specially for JSON
                if isinstance(value, bool):
                    json_value = 'true' if value else 'false'
                    result = result.replace(f'{{{{{key}}}}}', json_value)
                    result = result.replace(f'{{{key}}}', json_value)
                elif value is None:
                    result = result.replace(f'{{{{{key}}}}}', 'null')
                    result = result.replace(f'{{{key}}}', 'null')
                else:
                    # For complex objects, serialize to JSON
                    if isinstance(value, (dict, list)):
                        json_value = json.dumps(value)
                        result = result.replace(f'{{{{{key}}}}}', json_value)
                        result = result.replace(f'{{{key}}}', json_value)
                    elif isinstance(value, str):
                        # For strings, wrap in quotes for JSON if needed
                        result = result.replace(f'{{{{{key}}}}}', json.dumps(value))
                        result = result.replace(f'{{{key}}}', value)
                    else:
                        result = result.replace(f'{{{{{key}}}}}', str(value))
                        result = result.replace(f'{{{key}}}', str(value))
        
        # Replace context variables
        for key, value in context.items():
            if isinstance(value, (str, int, float, bool)):
                if isinstance(value, bool):
                    json_value = 'true' if value else 'false'
                    result = result.replace(f'{{{{context.{key}}}}}', json_value)
                    result = result.replace(f'{{context.{key}}}', json_value)
                else:
                    result = result.replace(f'{{{{context.{key}}}}}', str(value))
                    result = result.replace(f'{{context.{key}}}', str(value))
        
        # Replace special variables
        result = result.replace('{{timestamp}}', datetime.now().isoformat())
        result = result.replace('{{date}}', datetime.now().date().isoformat())
        
        # Handle Handlebars-style conditionals (basic support)
        # Remove {{#if ...}} blocks for now
        import re
        result = re.sub(r'\{\{#if.*?\}\}.*?\{\{else\}\}(.*?)\{\{/if\}\}', r'\1', result, flags=re.DOTALL)
        result = re.sub(r'\{\{#if.*?\}\}.*?\{\{/if\}\}', '', result, flags=re.DOTALL)
        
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
    
    def _dict_to_xml(self, data: dict, root_tag: str = 'response') -> str:
        """Convert dictionary to simple XML"""
        def dict_to_xml_recursive(d, tag):
            if isinstance(d, dict):
                xml = f'<{tag}>'
                for key, value in d.items():
                    xml += dict_to_xml_recursive(value, key)
                xml += f'</{tag}>'
                return xml
            elif isinstance(d, list):
                xml = f'<{tag}>'
                for item in d:
                    xml += dict_to_xml_recursive(item, 'item')
                xml += f'</{tag}>'
                return xml
            else:
                return f'<{tag}>{str(d)}</{tag}>'
        
        return f'<?xml version="1.0" encoding="UTF-8"?>{dict_to_xml_recursive(data, root_tag)}'
    
    def generate_code(self, language: str = "python") -> str:
        format_type = self.config.get('format', 'json')
        template = self.config.get('template', '')
        status_code = self.config.get('status_code', 200)
        headers = self.config.get('headers', {})
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Format response"""
    format_type = '{format_type}'
    status_code = {status_code}
    headers = {json.dumps(headers)}
    
    if format_type == 'json':
        return {{
            'response': input_data,
            'status_code': status_code,
            'headers': {{**headers, 'Content-Type': 'application/json'}}
        }}
    elif format_type == 'text':
        template = {json.dumps(template)}
        if template:
            # Simple template replacement
            response_text = template
            if isinstance(input_data, dict):
                for key, value in input_data.items():
                    response_text = response_text.replace(f'{{{{data.{key}}}}}', str(value))
        else:
            response_text = str(input_data)
        
        return {{
            'response': response_text,
            'status_code': status_code,
            'headers': {{**headers, 'Content-Type': 'text/plain'}}
        }}
    elif format_type == 'html':
        return {{
            'response': f'<html><body>{{input_data}}</body></html>',
            'status_code': status_code,
            'headers': {{**headers, 'Content-Type': 'text/html'}}
        }}
    else:
        return {{
            'response': input_data,
            'status_code': status_code,
            'headers': headers
        }}
'''


class ResponseFormatterNode(BaseNode):
    """Format tool responses into user-friendly messages"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="response_formatter",
            name="Response Formatter",
            category=NodeCategory.OUTPUT,
            description="Format tool responses into user-friendly messages",
            icon="⬇️",
            inputs=[
                NodePort(
                    id="tool_result",
                    name="Tool Result",
                    type="any",
                    required=True,
                    description="Result from tool execution"
                ),
                NodePort(
                    id="tool_name",
                    name="Tool Name",
                    type="string",
                    required=True,
                    description="Name of the tool that was executed"
                )
            ],
            outputs=[
                NodePort(
                    id="formatted_response",
                    name="Formatted Response",
                    type="string",
                    description="User-friendly response message"
                ),
                NodePort(
                    id="rich_response",
                    name="Rich Response",
                    type="object",
                    description="Structured response with metadata"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "response_templates": {
                            "type": "object",
                            "title": "Response Templates",
                            "description": "Templates for formatting responses by tool",
                            "additionalProperties": {
                                "type": "object",
                                "properties": {
                                    "success": {"type": "string"},
                                    "error": {"type": "string"},
                                    "format_type": {"type": "string", "enum": ["text", "table", "list", "json"]}
                                }
                            }
                        },
                        "default_success_template": {
                            "type": "string",
                            "title": "Default Success Template",
                            "default": "✅ Successfully executed {{tool_name}}",
                            "description": "Default template for successful operations"
                        },
                        "default_error_template": {
                            "type": "string",
                            "title": "Default Error Template", 
                            "default": "❌ Error in {{tool_name}}: {{error}}",
                            "description": "Default template for errors"
                        },
                        "include_metadata": {
                            "type": "boolean",
                            "title": "Include Metadata",
                            "default": True,
                            "description": "Include execution metadata in response"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the response formatter node with intelligent input prioritization"""
        inputs = context.get('inputs', {})
        tool_result = inputs.get('tool_result', {})
        
        # OPTIMIZATION: Prioritize high-quality conversation_llm responses over conversational_formatter
        # to reduce redundant LLM calls
        workflow_state = context.get('workflow_state')
        if workflow_state and hasattr(workflow_state, 'variables'):
            current_route = workflow_state.variables.get('_current_route', '')
            
            # For conversation intents, prioritize direct conversation_llm responses
            if current_route == 'conversation' and isinstance(tool_result, dict):
                # Enhanced detection: Check for high-quality conversation_llm responses
                # (higher confidence + structured response with agent_id and reasoning)
                confidence = tool_result.get('confidence', 0)
                has_agent_id = 'agent_id' in tool_result
                has_reasoning = 'reasoning' in tool_result
                has_success = 'success' in tool_result
                
                # Prioritize responses with confidence > 0.9 and structured data
                if (confidence >= 0.9 and has_agent_id and has_reasoning and 
                    'response' in tool_result):
                    print(f"[ResponseFormatter] Using prioritized high-quality conversation_llm response (confidence: {confidence})")
                    # Use the structured conversation response directly
                    return {
                        "formatted_response": tool_result['response'],
                        "rich_response": {
                            "type": "conversation",
                            "source": "conversation_llm", 
                            "agent_id": tool_result.get('agent_id'),
                            "confidence": tool_result.get('confidence'),
                            "reasoning": tool_result.get('reasoning'),
                            "suggested_actions": tool_result.get('suggested_actions', [])
                        }
                    }
                # Also accept lower confidence but still structured responses
                elif (confidence >= 0.8 and has_success and has_agent_id and 
                      'response' in tool_result):
                    print(f"[ResponseFormatter] Using structured conversation_llm response (confidence: {confidence})")
                    return {
                        "formatted_response": tool_result['response'],
                        "rich_response": {
                            "type": "conversation",
                            "source": "conversation_llm",
                            "agent_id": tool_result.get('agent_id'), 
                            "confidence": tool_result.get('confidence'),
                            "reasoning": tool_result.get('reasoning'),
                            "suggested_actions": tool_result.get('suggested_actions', [])
                        }
                    }
        
        # Try to extract tool name from multiple sources
        tool_name = inputs.get('tool_name', 'unknown')
        if tool_name == 'unknown' and isinstance(tool_result, dict):
            # Try to get from tool_result itself
            tool_name = tool_result.get('tool_used', tool_result.get('tool_name', tool_result.get('tool', 'unknown')))
        
        # If still unknown, try to get from workflow state
        if tool_name == 'unknown':
            workflow_state = context.get('workflow_state')
            if workflow_state and hasattr(workflow_state, 'nodes'):
                # Try to get the current route/intent from workflow state
                for node_id, node_exec in workflow_state.nodes.items():
                    if hasattr(node_exec, 'output') and node_exec.output and isinstance(node_exec.output, dict):
                        if 'route' in node_exec.output:
                            tool_name = node_exec.output['route']
                            break
        
        print(f"[ResponseFormatter] Inputs: {inputs}")
        print(f"[ResponseFormatter] Tool result: {tool_result}")
        print(f"[ResponseFormatter] Tool name: {tool_name}")
        
        # Handle different result formats
        if isinstance(tool_result, dict):
            # Check if it's a routed response from LLM Intent Processor
            if 'route' in tool_result:
                if tool_result.get('route') == 'intent':
                    # Check if this is a conversation response with actual message
                    if 'response' in tool_result and tool_result.get('response'):
                        # Use the actual LLM response (for conversation, explanations, etc.)
                        return {
                            "formatted_response": tool_result['response'],
                            "rich_response": {
                                "type": "llm_response",
                                "data": tool_result
                            }
                        }
                    else:
                        # Format intent detection result (for routing purposes)
                        message = f"I understood you want to: {tool_result.get('intent', 'unknown action')}"
                        if tool_result.get('parameters'):
                            message += f" with parameters: {tool_result.get('parameters')}"
                        return {
                            "formatted_response": message,
                            "rich_response": {
                                "type": "intent_detected",
                                "data": tool_result
                            }
                        }
                elif tool_result.get('route') == 'fallback':
                    return {
                        "formatted_response": "I'm sorry, I didn't understand that. Could you please rephrase?",
                        "rich_response": {
                            "type": "fallback",
                            "original_input": tool_result.get('original_input', '')
                        }
                    }
            
            # Check for success/error status
            is_success = tool_result.get('success', True)
            if not is_success:
                # ENHANCED: Better error message extraction for Smart Agent responses
                error_msg = (
                    tool_result.get('message') or      # Smart Agent final response message
                    tool_result.get('error') or        # Direct error field
                    tool_result.get('formatted_response') or  # Already formatted response
                    'Unknown error occurred'
                )
                return {
                    "formatted_response": error_msg,  # Use the full message, don't wrap with "Sorry, there was an error"
                    "rich_response": {
                        "type": "error", 
                        "error": error_msg,
                        "tool_name": tool_name,
                        "workflow_summary": tool_result.get('workflow_summary', {})
                    }
                }
            
            # Format successful result
            data = tool_result.get('data', tool_result)
            message = tool_result.get('message', f"Successfully processed your request")
            
            return {
                "formatted_response": message,
                "rich_response": {
                    "type": "success",
                    "data": data,
                    "tool_name": tool_name
                }
            }
        
        # Handle simple string results
        elif isinstance(tool_result, str):
            return {
                "formatted_response": tool_result,
                "rich_response": {
                    "type": "text",
                    "text": tool_result
                }
            }
        
        # Default response
        return {
            "formatted_response": "Request processed successfully",
            "rich_response": {
                "type": "unknown",
                "result": tool_result
            }
        }
    
    def generate_code(self, language: str = "python") -> str:
        templates = self.config.get('response_templates', {})
        default_success = self.config.get('default_success_template', '✅ Successfully executed {{tool_name}}')
        default_error = self.config.get('default_error_template', '❌ Error in {{tool_name}}: {{error}}')
        include_metadata = self.config.get('include_metadata', True)
        
        return f'''
async def {self.node_id.replace('-', '_')}(tool_result, tool_name, context):
    """Format tool response into user-friendly message"""
    import json
    from datetime import datetime
    
    response_templates = {json.dumps(templates, indent=4)}
    
    # Determine if result indicates success or error
    is_success = True
    error_message = None
    
    if isinstance(tool_result, dict):
        is_success = tool_result.get('success', True)
        error_message = tool_result.get('error')
        data = tool_result.get('data', tool_result)
    else:
        data = tool_result
    
    # Get template for this tool
    tool_template = response_templates.get(tool_name, {{}})
    
    if is_success:
        template = tool_template.get('success', '{default_success}')
        format_type = tool_template.get('format_type', 'text')
        
        # Format success response
        if format_type == 'table' and isinstance(data, list):
            # Format as table
            if data and isinstance(data[0], dict):
                headers = list(data[0].keys())
                rows = [list(item.values()) for item in data]
                formatted_data = f"\\n| {{' | '.join(headers)}} |\\n"
                formatted_data += f"|{{'-|' * len(headers)}}\\n"
                for row in rows:
                    formatted_data += f"| {{' | '.join(map(str, row))}} |\\n"
            else:
                formatted_data = str(data)
        elif format_type == 'list' and isinstance(data, list):
            formatted_data = "\\n".join(f"• {{item}}" for item in data)
        elif format_type == 'json':
            formatted_data = json.dumps(data, indent=2)
        else:
            formatted_data = str(data)
        
        # Replace template variables
        message = template.replace('{{{{tool_name}}}}', tool_name)
        message = message.replace('{{{{data}}}}', formatted_data)
        
    else:
        template = tool_template.get('error', '{default_error}')
        message = template.replace('{{{{tool_name}}}}', tool_name)
        message = message.replace('{{{{error}}}}', error_message or 'Unknown error')
    
    # Create rich response
    rich_response = {{
        'message': message,
        'success': is_success,
        'tool_name': tool_name,
        'data': data
    }}
    
    if {str(include_metadata).lower()}:
        rich_response['metadata'] = {{
            'timestamp': datetime.now().isoformat(),
            'format_type': tool_template.get('format_type', 'text')
        }}
    
    return {{
        'formatted_response': message,
        'rich_response': rich_response
    }}
'''