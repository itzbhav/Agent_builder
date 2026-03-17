"""
Generic API Integration Node
============================
Generic REST API integration for connecting to any API service.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class GenericAPINode(BaseNode):
    """Generic API integration node"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="generic_api",
            name="Generic API",
            category=NodeCategory.INTEGRATION,
            description="Connect to any REST API",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the API call"
                )
            ],
            outputs=[
                NodePort(
                    id="response",
                    name="Response",
                    type="object",
                    description="API response"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error if request fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "integration_name": {
                            "type": "string",
                            "title": "Integration Name",
                            "description": "Name of the configured integration"
                        },
                        "action": {
                            "type": "string",
                            "title": "Action",
                            "description": "Action to perform on the integration"
                        },
                        "parameters": {
                            "type": "object",
                            "title": "Parameters",
                            "description": "Parameters for the action"
                        }
                    },
                    "required": ["integration_name", "action"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute generic API call"""
        import aiohttp
        import json as json_lib
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            trigger_data = inputs.get('trigger', {})
            
            # Get configuration
            base_url = self.config.get('base_url', '')
            endpoint = self.config.get('endpoint', '')
            method = self.config.get('method', 'GET').upper()
            headers = self.config.get('headers', {})
            params = self.config.get('params', {})
            body = self.config.get('body', {})
            auth_config = self.config.get('auth', {})
            
            # Build full URL
            url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}" if endpoint else base_url
            
            # Variable substitution using trigger data
            if isinstance(trigger_data, dict):
                # Replace variables in URL
                for key, value in trigger_data.items():
                    url = url.replace(f'{{{{{key}}}}}', str(value))
                
                # Replace variables in headers
                for header_key, header_value in headers.items():
                    if isinstance(header_value, str):
                        for key, value in trigger_data.items():
                            headers[header_key] = header_value.replace(f'{{{{{key}}}}}', str(value))
                
                # Replace variables in params
                for param_key, param_value in params.items():
                    if isinstance(param_value, str):
                        for key, value in trigger_data.items():
                            params[param_key] = param_value.replace(f'{{{{{key}}}}}', str(value))
                
                # Replace variables in body
                if isinstance(body, dict):
                    for body_key, body_value in body.items():
                        if isinstance(body_value, str):
                            for key, value in trigger_data.items():
                                body[body_key] = body_value.replace(f'{{{{{key}}}}}', str(value))
            
            # Handle authentication
            if auth_config.get('type') == 'bearer':
                token = auth_config.get('token', '')
                if isinstance(trigger_data, dict):
                    for key, value in trigger_data.items():
                        token = token.replace(f'{{{{{key}}}}}', str(value))
                headers['Authorization'] = f'Bearer {token}'
            elif auth_config.get('type') == 'api_key':
                api_key = auth_config.get('api_key', '')
                key_header = auth_config.get('header_name', 'X-API-Key')
                if isinstance(trigger_data, dict):
                    for key, value in trigger_data.items():
                        api_key = api_key.replace(f'{{{{{key}}}}}', str(value))
                headers[key_header] = api_key
            elif auth_config.get('type') == 'basic':
                username = auth_config.get('username', '')
                password = auth_config.get('password', '')
                import base64
                credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
                headers['Authorization'] = f'Basic {credentials}'
            
            # Make API request
            async with aiohttp.ClientSession() as session:
                kwargs = {
                    'headers': headers,
                    'params': params if params else None,
                    'timeout': aiohttp.ClientTimeout(total=30)
                }
                
                # Add body for methods that support it
                if method in ['POST', 'PUT', 'PATCH'] and body:
                    if headers.get('Content-Type', '').startswith('application/json'):
                        kwargs['json'] = body
                    else:
                        kwargs['data'] = body
                
                async with session.request(method, url, **kwargs) as response:
                    # Get response data
                    content_type = response.headers.get('Content-Type', '')
                    
                    if 'application/json' in content_type:
                        try:
                            response_data = await response.json()
                        except:
                            response_data = await response.text()
                    else:
                        response_data = await response.text()
                    
                    # Return success response
                    if response.status < 400:
                        return {
                            'response': {
                                'status': response.status,
                                'headers': dict(response.headers),
                                'data': response_data,
                                'url': str(response.url),
                                'method': method
                            }
                        }
                    else:
                        # Return error response
                        return {
                            'error': {
                                'status': response.status,
                                'message': f'API request failed: HTTP {response.status}',
                                'data': response_data,
                                'url': str(response.url),
                                'method': method
                            }
                        }
                        
        except aiohttp.ClientError as e:
            return {
                'error': {
                    'status': 0,
                    'message': f'Connection error: {str(e)}',
                    'data': None,
                    'url': url if 'url' in locals() else None
                }
            }
        except Exception as e:
            return {
                'error': {
                    'status': 0,
                    'message': f'API request failed: {str(e)}',
                    'data': None,
                    'url': url if 'url' in locals() else None
                }
            }
    
    def generate_code(self, language: str = "python") -> str:
        integration_name = self.config.get('integration_name', 'unknown')
        action = self.config.get('action', 'execute')
        parameters = self.config.get('parameters', {})
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute integration action"""
    integration = context.get('integrations', {{}}).get('{integration_name}')
    
    if not integration:
        return {{'success': False, 'error': 'Integration {integration_name} not found'}}
    
    try:
        # Merge input data with configured parameters
        params = {{**{json.dumps(parameters)}, **input_data}}
        
        result = await integration.execute('{action}', params)
        return {{'success': True, 'response': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''