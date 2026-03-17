"""
Error Context Node
==================
Enriches error information with workflow context for better error handling.
"""

from typing import Dict, Any, Optional
import json
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ErrorContextNode(BaseNode):
    """Enriches error information with workflow context"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="error_context",
            name="Error Context",
            category=NodeCategory.UTILITY,
            description="Enriches error information with workflow context for better handling",
            icon="▶️",
            inputs=[
                NodePort(
                    id="error",
                    name="Error",
                    type="any",
                    required=True,
                    description="Error object from failed node"
                ),
                NodePort(
                    id="original_input",
                    name="Original Input",
                    type="any",
                    required=False,
                    description="The original user input that caused the error"
                )
            ],
            outputs=[
                NodePort(
                    id="enriched_error",
                    name="Enriched Error",
                    type="object",
                    description="Error with added context information"
                ),
                NodePort(
                    id="error_response",
                    name="Error Response",
                    type="object",
                    description="Formatted error response for user"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "include_trace": {
                            "type": "boolean",
                            "title": "Include Stack Trace",
                            "default": False,
                            "description": "Include detailed stack trace in error response"
                        },
                        "error_templates": {
                            "type": "object",
                            "title": "Error Message Templates",
                            "description": "Custom error messages by error type",
                            "additionalProperties": {"type": "string"},
                            "default": {
                                "validation_error": "The request couldn't be processed due to invalid data: {{message}}",
                                "api_error": "There was an error communicating with the external service: {{message}}",
                                "permission_error": "You don't have permission to perform this action: {{message}}",
                                "not_found": "The requested resource was not found: {{message}}",
                                "rate_limit": "Too many requests. Please try again later.",
                                "unknown": "An unexpected error occurred: {{message}}"
                            }
                        },
                        "extract_api_errors": {
                            "type": "boolean",
                            "title": "Extract API Error Details",
                            "default": True,
                            "description": "Parse and extract details from API error responses"
                        },
                        "user_friendly_mode": {
                            "type": "boolean",
                            "title": "User Friendly Messages",
                            "default": True,
                            "description": "Convert technical errors to user-friendly messages"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Process input - handle both success and error cases"""
        inputs = context.get('inputs', {})
        error_input = inputs.get('error', {})
        original_input = inputs.get('original_input', '')
        
        # Get workflow state for additional context
        workflow_state = context.get('workflow_state')
        
        # Extract current route/intent from workflow state
        current_route = 'unknown'
        current_intent = 'unknown'
        if workflow_state and hasattr(workflow_state, 'nodes'):
            for node_id, node_exec in workflow_state.nodes.items():
                if hasattr(node_exec, 'output') and node_exec.output and isinstance(node_exec.output, dict):
                    if 'route' in node_exec.output:
                        current_route = node_exec.output['route']
                    if 'intent' in node_exec.output:
                        current_intent = node_exec.output.get('intent', current_route)
        
        # Check if this is actually a success response, not an error
        if self._is_success_response(error_input):
            return self._handle_success_response(error_input, original_input, current_route, current_intent, workflow_state)
        
        # Parse error information
        error_info = self._parse_error(error_input)
        
        # Extract API error details if configured
        if self.config.get('extract_api_errors', True) and error_info['type'] == 'api_error':
            api_details = self._extract_api_error_details(error_info['message'])
            if api_details:
                error_info.update(api_details)
        
        # Determine error category
        error_category = self._categorize_error(error_info)
        
        # Create enriched error object
        enriched_error = {
            'error_type': error_category,
            'original_error': error_info,
            'context': {
                'workflow_id': workflow_state.workflow_id if workflow_state and hasattr(workflow_state, 'workflow_id') else 'unknown',
                'node_id': self.node_id,
                'timestamp': datetime.now().isoformat(),
                'current_route': current_route,
                'current_intent': current_intent,
                'original_input': original_input
            },
            'metadata': {
                'retry_possible': error_category not in ['validation_error', 'permission_error'],
                'user_action_required': error_category in ['validation_error', 'permission_error', 'not_found']
            }
        }
        
        # Include trace if configured
        if self.config.get('include_trace', False) and 'trace' in error_info:
            enriched_error['stack_trace'] = error_info['trace']
        
        # Create user-friendly error response
        error_response = self._create_error_response(error_info, error_category, current_intent, workflow_state)
        
        return {
            'enriched_error': enriched_error,
            'error_response': error_response
        }
    
    def _parse_error(self, error_input: Any) -> Dict[str, Any]:
        """Parse error from various formats"""
        if isinstance(error_input, dict):
            # Check for common error fields
            if 'error' in error_input:
                return {
                    'message': str(error_input.get('error')),
                    'type': error_input.get('type', 'unknown'),
                    'code': error_input.get('code', error_input.get('status_code')),
                    'raw': error_input
                }
            elif 'message' in error_input:
                return {
                    'message': error_input['message'],
                    'type': error_input.get('type', 'unknown'),
                    'code': error_input.get('code'),
                    'raw': error_input
                }
            else:
                # Treat entire dict as error info
                return {
                    'message': json.dumps(error_input),
                    'type': 'unknown',
                    'raw': error_input
                }
        else:
            # Convert to string
            return {
                'message': str(error_input),
                'type': 'unknown',
                'raw': error_input
            }
    
    def _extract_api_error_details(self, error_message: str) -> Optional[Dict[str, Any]]:
        """Extract details from API error messages"""
        details = {}
        
        # Try to parse JSON error response
        try:
            # Look for JSON in the error message
            import re
            json_match = re.search(r'\{.*\}', error_message, re.DOTALL)
            if json_match:
                error_json = json.loads(json_match.group())
                
                # Common API error fields
                details['api_error_code'] = error_json.get('code', error_json.get('error_code'))
                details['api_error_message'] = error_json.get('message', error_json.get('error'))
                details['api_error_type'] = error_json.get('type', error_json.get('object'))
                details['api_request_id'] = error_json.get('request_id')
                
                # Notion-specific error handling
                if 'validation_error' in str(details.get('api_error_code', '')):
                    details['type'] = 'validation_error'
                elif details.get('api_error_code') == 'rate_limited':
                    details['type'] = 'rate_limit'
                elif details.get('api_error_code') == 'unauthorized':
                    details['type'] = 'permission_error'
                
                return details
        except:
            pass
        
        return None
    
    def _categorize_error(self, error_info: Dict[str, Any]) -> str:
        """Categorize error into standard types"""
        error_message = error_info.get('message', '').lower()
        error_type = error_info.get('type', '').lower()
        error_code = error_info.get('code', 0)
        
        # Check for specific error patterns
        if 'validation' in error_message or 'invalid' in error_message or error_code == 400:
            return 'validation_error'
        elif 'permission' in error_message or 'unauthorized' in error_message or error_code in [401, 403]:
            return 'permission_error'
        elif 'not found' in error_message or error_code == 404:
            return 'not_found'
        elif 'rate limit' in error_message or error_code == 429:
            return 'rate_limit'
        elif 'api' in error_type or 'request failed' in error_message:
            return 'api_error'
        else:
            return 'unknown'
    
    def _create_error_response(self, error_info: Dict[str, Any], error_category: str, intent: str, workflow_state: Any = None) -> Dict[str, Any]:
        """Create user-friendly error response"""
        templates = self.config.get('error_templates', {})
        template = templates.get(error_category, templates.get('unknown', 'An error occurred: {{message}}'))
        
        # Replace template variables
        error_message = error_info.get('api_error_message', error_info.get('message', 'Unknown error'))
        
        # Make message more user-friendly if configured
        if self.config.get('user_friendly_mode', True):
            error_message = self._make_user_friendly(error_message, error_category)
        
        formatted_message = template.replace('{{message}}', error_message)
        
        # Create response in standard format
        agent_id = 'agent'
        if workflow_state and hasattr(workflow_state, 'variables'):
            agent_id = workflow_state.variables.get('agent_id', 'agent')
        
        return {
            'response': formatted_message,
            'success': False,
            'agent_id': agent_id,
            'tool_used': intent,
            'confidence': 1.0,
            'error': {
                'type': error_category,
                'message': error_message,
                'user_action': self._get_user_action(error_category, error_info)
            }
        }
    
    def _make_user_friendly(self, message: str, category: str) -> str:
        """Convert technical errors to user-friendly messages"""
        import re
        # Remove technical details
        message = re.sub(r'body\.[\w\.]+', 'The request', message)
        message = re.sub(r'should be a valid \w+', 'is invalid', message)
        message = re.sub(r'instead was `[^`]+`', '', message)
        
        # Simplify common patterns
        replacements = {
            'body failed validation': 'The request format is incorrect',
            'should be defined': 'is required',
            'undefined': 'missing',
            'Fix one:': 'Please check:',
            '\\n': '. '
        }
        
        for old, new in replacements.items():
            message = message.replace(old, new)
        
        return message.strip()
    
    def _get_user_action(self, category: str, error_info: Dict[str, Any]) -> str:
        """Get suggested user action based on error category"""
        actions = {
            'validation_error': 'Please check your input and try again.',
            'permission_error': 'Please check your permissions or authentication.',
            'not_found': 'Please verify the resource exists and try again.',
            'rate_limit': 'Please wait a moment and try again.',
            'api_error': 'Please try again. If the problem persists, contact support.',
            'unknown': 'Please try again or contact support if the issue continues.'
        }
        return actions.get(category, actions['unknown'])
    
    def _is_success_response(self, response: Any) -> bool:
        """Check if the response indicates success rather than an error"""
        if isinstance(response, dict):
            # Check for explicit success indicators
            if response.get('success') is True:
                return True
            
            # Check for common success patterns
            if response.get('status') == 'success':
                return True
                
            # Check for operation completion indicators
            if response.get('operation') in ['create_page', 'update_page', 'query_database', 'search']:
                return True
                
            # Check for presence of success data (page_id, results, etc.)
            success_indicators = ['page_id', 'results', 'data', 'url', 'created_time', 'last_edited_time']
            if any(key in response for key in success_indicators):
                # Make sure it's not an error with these fields
                if not response.get('error') and response.get('success', True) is not False:
                    return True
                    
            # Check for nested success in common result structures
            if 'result' in response:
                nested_result = response['result']
                if isinstance(nested_result, dict):
                    if nested_result.get('success') is True:
                        return True
                    if any(key in nested_result for key in success_indicators):
                        if not nested_result.get('error'):
                            return True
        
        return False
    
    def _handle_success_response(self, response: Dict[str, Any], original_input: str, current_route: str, current_intent: str, workflow_state: Any) -> Dict[str, Any]:
        """Handle successful operation response"""
        
        # Create a success summary based on the operation
        operation = response.get('operation', current_intent)
        success_message = self._create_success_message(response, operation, original_input)
        
        # Get agent ID (generic - from workflow variables)
        agent_id = 'agent'
        if workflow_state and hasattr(workflow_state, 'variables'):
            agent_id = workflow_state.variables.get('agent_id', 'agent')
        
        # Create enriched success response that will be passed to next nodes
        enriched_response = {
            'success_type': operation,
            'original_response': response,
            'context': {
                'workflow_id': workflow_state.workflow_id if workflow_state and hasattr(workflow_state, 'workflow_id') else 'unknown',
                'node_id': self.node_id,
                'timestamp': datetime.now().isoformat(),
                'current_route': current_route,
                'current_intent': current_intent,
                'original_input': original_input
            },
            'result_data': response,
            'metadata': {
                'operation_successful': True,
                'user_action_required': False
            }
        }
        
        # Create user-friendly success response
        success_response = {
            'response': success_message,
            'success': True,
            'agent_id': agent_id,
            'tool_used': operation,
            'confidence': 1.0,
            'execution_time': datetime.now().isoformat(),
            'results': response
        }
        
        # Mark this as a successful operation to influence routing
        if workflow_state:
            workflow_state.variables['_operation_success'] = True
            workflow_state.variables['_success_response'] = success_response
        
        return {
            'enriched_error': enriched_response,  # Keep same output name for compatibility
            'error_response': success_response    # Keep same output name for compatibility
        }
    
    def _create_success_message(self, response: Dict[str, Any], operation: str, original_input: str) -> str:
        """Create user-friendly success message based on operation type"""
        
        # Ensure operation is a string
        if not isinstance(operation, str):
            operation = str(operation) if operation else 'unknown'
        
        # Ensure original_input is a string
        if not isinstance(original_input, str):
            original_input = str(original_input) if original_input else ''
        
        # GENERIC SUCCESS MESSAGE GENERATION
        # Don't hardcode specific operations - work with any workflow
        
        # Try to extract meaningful info from the response
        result_url = response.get('url', '')
        result_id = response.get('id') or response.get('page_id') or response.get('record_id') or ''
        results_count = len(response.get('results', []))
        result_data = response.get('data') or response.get('result')
        
        # Build a generic but informative success message
        operation_display = operation.replace('_', ' ').title() if operation != 'unknown' else 'Operation'
        
        # Determine the action type from operation name (generic approach)
        if any(keyword in operation.lower() for keyword in ['create', 'add', 'new', 'generate']):
            if result_url:
                return f"✅ Successfully completed {operation_display}! View at: {result_url}"
            elif result_id:
                return f"✅ Successfully completed {operation_display}! ID: {result_id}"
            else:
                return f"✅ Successfully completed {operation_display}!"
                
        elif any(keyword in operation.lower() for keyword in ['update', 'edit', 'modify', 'change']):
            return f"✅ Successfully completed {operation_display}!"
            
        elif any(keyword in operation.lower() for keyword in ['search', 'find', 'query', 'list', 'get']):
            if results_count > 0:
                return f"✅ {operation_display} completed successfully. Found {results_count} results."
            elif result_data:
                return f"✅ {operation_display} completed successfully."
            else:
                return f"✅ {operation_display} completed. No results found."
                
        elif any(keyword in operation.lower() for keyword in ['delete', 'remove']):
            return f"✅ Successfully completed {operation_display}!"
            
        else:
            # Generic success for unknown operation types
            if result_url:
                return f"✅ {operation_display} completed successfully! View at: {result_url}"
            elif results_count > 0:
                return f"✅ {operation_display} completed successfully with {results_count} results."
            else:
                return f"✅ {operation_display} completed successfully!"
    
    def _extract_task_name(self, input_text: str) -> str:
        """Extract task name from user input"""
        import re
        
        # Look for quoted task names
        quoted_match = re.search(r'"([^"]+)"', input_text)
        if quoted_match:
            return quoted_match.group(1)
        
        # Look for 'called' pattern
        called_match = re.search(r'called\s+"?([^"]+)"?', input_text, re.IGNORECASE)
        if called_match:
            return called_match.group(1).strip('"')
        
        # Look for task after 'task'
        task_match = re.search(r'task\s+(.+)', input_text, re.IGNORECASE)
        if task_match:
            return task_match.group(1).strip('"')
        
        return "New Task"
    
    def generate_code(self, language: str = "python") -> str:
        return f'''
async def {self.node_id.replace('-', '_')}(error_input, original_input, context):
    """Enrich error with context"""
    # Parse error
    if isinstance(error_input, dict) and 'error' in error_input:
        error_message = str(error_input['error'])
        error_type = error_input.get('type', 'unknown')
    else:
        error_message = str(error_input)
        error_type = 'unknown'
    
    # Create enriched error
    return {{
        'enriched_error': {{
            'message': error_message,
            'type': error_type,
            'context': {{
                'original_input': original_input,
                'timestamp': datetime.now().isoformat()
            }}
        }},
        'error_response': {{
            'response': f"I encountered an error: {{error_message}}",
            'success': False,
            'tool_used': context.get('current_intent', 'unknown')
        }}
    }}
'''