"""
Core HTTP Nodes
===============
HTTP-related nodes for triggering workflows and making external API calls.
"""

from typing import Dict, Any
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class HTTPEndpointNode(BaseNode):
    """Creates an HTTP endpoint that triggers the workflow"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="http_endpoint",
            name="HTTP Endpoint",
            category=NodeCategory.ACTION,
            description="Creates an HTTP endpoint that triggers the workflow",
            icon="▶️",
            inputs=[],
            outputs=[
                NodePort(
                    id="request",
                    name="Request",
                    type="object",
                    description="Incoming HTTP request data"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "title": "Endpoint Path",
                            "description": "API endpoint path (e.g., /process)",
                            "default": "/process"
                        },
                        "method": {
                            "type": "string",
                            "title": "HTTP Method",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "default": "POST"
                        },
                        "auth": {
                            "type": "object",
                            "title": "Authentication",
                            "properties": {
                                "type": {
                                    "type": "string",
                                    "enum": ["none", "api_key", "bearer", "basic"],
                                    "default": "none"
                                },
                                "config": {
                                    "type": "object"
                                }
                            }
                        }
                    },
                    "required": ["path", "method"]
                },
                defaults={
                    "path": "/process",
                    "method": "POST",
                    "auth": {"type": "none"}
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """During workflow execution, this would handle the incoming request"""
        import json
        
        # Get trigger data
        trigger_data = context.get('trigger_data', {})
        
        print(f"[HTTPEndpointNode] Context: {context.keys()}")
        print(f"[HTTPEndpointNode] Trigger data: {trigger_data}")
        
        # For test mode, extract and parse the user input
        user_input = trigger_data.get('user_input', '')
        parsed_data = {}
        
        # Try to parse JSON if user_input is a string
        if isinstance(user_input, str) and user_input.strip():
            try:
                parsed_data = json.loads(user_input)
                print(f"[HTTPEndpointNode] Parsed JSON data: {parsed_data}")
            except json.JSONDecodeError as e:
                self.logger.warning(f"JSON parse error: {e}, treating as raw text")
                parsed_data = {'message': user_input, 'raw_input': user_input}
        elif isinstance(user_input, dict):
            parsed_data = user_input
        
        # Return port-specific outputs with parsed data
        return {
            'request': parsed_data,
            'body': trigger_data,
            'params': trigger_data.get('params', {}),
            'headers': trigger_data.get('headers', {}),
            'parsed_data': parsed_data
        }
    
    def generate_code(self, language: str = "python") -> str:
        """Generate Flask endpoint code"""
        path = self.config.get('path', '/process')
        method = self.config.get('method', 'POST')
        
        return f'''
@app.route("{path}", methods=["{method}"])
async def {self.node_id.replace('-', '_')}():
    """Auto-generated endpoint from node {self.node_id}"""
    data = request.get_json() if request.method == "POST" else request.args.to_dict()
    
    # Execute workflow with trigger data
    result = await agent.process_request(data)
    
    return jsonify(result)
'''


class HTTPRequestNode(BaseNode):
    """Makes HTTP requests to external APIs"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="http_request",
            name="HTTP Request",
            category=NodeCategory.ACTION,
            description="Makes HTTP requests to external APIs",
            icon="▶️",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger to execute the request"
                )
            ],
            outputs=[
                NodePort(
                    id="response",
                    name="Response",
                    type="object",
                    description="HTTP response data"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error output if request fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "title": "URL",
                            "description": "Request URL (supports {{variables}})"
                        },
                        "method": {
                            "type": "string",
                            "title": "Method",
                            "enum": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "default": "GET"
                        },
                        "headers": {
                            "type": "object",
                            "title": "Headers",
                            "additionalProperties": {"type": "string"}
                        },
                        "body": {
                            "type": "object",
                            "title": "Request Body"
                        },
                        "auth": {
                            "type": "object",
                            "title": "Authentication",
                            "properties": {
                                "type": {
                                    "type": "string",
                                    "enum": ["none", "bearer", "api_key", "basic"]
                                }
                            }
                        }
                    },
                    "required": ["url", "method"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute HTTP request with actual API call"""
        import aiohttp
        import json as json_lib
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            input_data = inputs.get('trigger', {})
            
            # Get configuration
            url = self.config.get('url', '')
            method = self.config.get('method', 'GET').upper()
            headers = self.config.get('headers', {})
            body = self.config.get('body', {})
            auth_config = self.config.get('auth', {})
            
            # Variable substitution in URL using input data
            if '{{' in url and '}}' in url:
                for key, value in input_data.items():
                    url = url.replace(f'{{{{{key}}}}}', str(value))
            
            # Variable substitution in headers
            for key, value in headers.items():
                if isinstance(value, str) and '{{' in value and '}}' in value:
                    for input_key, input_value in input_data.items():
                        headers[key] = value.replace(f'{{{{{input_key}}}}}', str(input_value))
            
            # Variable substitution in body
            if isinstance(body, dict):
                for key, value in body.items():
                    if isinstance(value, str) and '{{' in value and '}}' in value:
                        for input_key, input_value in input_data.items():
                            body[key] = value.replace(f'{{{{{input_key}}}}}', str(input_value))
            
            # Handle authentication
            if auth_config.get('type') == 'bearer':
                token = auth_config.get('token', '')
                if '{{' in token and '}}' in token:
                    for key, value in input_data.items():
                        token = token.replace(f'{{{{{key}}}}}', str(value))
                headers['Authorization'] = f'Bearer {token}'
            elif auth_config.get('type') == 'api_key':
                api_key = auth_config.get('api_key', '')
                key_header = auth_config.get('header_name', 'X-API-Key')
                if '{{' in api_key and '}}' in api_key:
                    for key, value in input_data.items():
                        api_key = api_key.replace(f'{{{{{key}}}}}', str(value))
                headers[key_header] = api_key
            
            # Make HTTP request
            async with aiohttp.ClientSession() as session:
                kwargs = {
                    'headers': headers,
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
                                'data': response_data
                            }
                        }
                    else:
                        # Return error response
                        return {
                            'error': {
                                'status': response.status,
                                'message': f'HTTP {response.status}: {response.reason}',
                                'data': response_data
                            }
                        }
                        
        except aiohttp.ClientError as e:
            return {
                'error': {
                    'status': 0,
                    'message': f'Connection error: {str(e)}',
                    'data': None
                }
            }
        except Exception as e:
            return {
                'error': {
                    'status': 0,
                    'message': f'Request failed: {str(e)}',
                    'data': None
                }
            }
    
    def generate_code(self, language: str = "python") -> str:
        import json
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """HTTP Request: {self.config.get('url')}"""
    
    # Use HTTP integration
    http_client = context.get('integrations', {{}}).get('http')
    if not http_client:
        http_client = HTTPIntegration({{
            'base_url': '{'/'.join(self.config.get('url', '').split('/', 3)[0:3])}',
            'headers': {json.dumps(self.config.get('headers', {}))}
        }})
        await http_client.initialize()
    
    # Variable substitution
    response = await http_client.request(
        '{self.config.get('method', 'GET')}',
        '{self.config.get('url', '')}',
        data=input_data,
        headers={json.dumps(self.config.get('headers', {}))},
        json={json.dumps(self.config.get('body', {}))}
    )
    
    return response
'''