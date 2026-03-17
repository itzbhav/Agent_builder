"""
Notion Integration Node - Clean Version
======================================
Notion integration for AgentBuilder with real API endpoints
"""

from typing import Dict, Any, List, Optional
import json
import asyncio
import aiohttp
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig

class NotionIntegrationNode(BaseNode):
    """Notion integration node with real API endpoints"""

    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="notion_integration",
            name="Notion Integration", 
            category=NodeCategory.INTEGRATION,
            description="Interact with Notion APIs",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the Notion operation"
                ),
                NodePort(
                    id="query_data",
                    name="Query Data", 
                    type="object",
                    required=False,
                    description="Additional query parameters"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object", 
                    description="Notion API response"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error information if operation fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "api_credentials": {
                            "type": "string",
                            "title": "Notion API Token",
                            "description": "Your Notion integration token (starts with ntn_)",
                            "format": "password"
                        },
                        "operation": {
                            "type": "string",
                            "enum": [
                                "list_users",
                                "get_users", 
                                "get_pages",
                                "create_pages",
                                "update_pages",
                                "list_databases",
                                "get_databases",
                                "create_databases",
                                "update_databases",
                                "query_databases",
                                "get_blocks",
                                "get_block_children",
                                "append_block_children",
                                "update_blocks",
                                "delete_blocks"
                            ],
                            "default": "list_users",
                            "title": "Operation",
                            "description": "The Notion API operation to perform"
                        },
                        "retry_attempts": {
                            "type": "integer",
                            "title": "Retry Attempts",
                            "description": "Number of retry attempts for failed requests",
                            "minimum": 0,
                            "maximum": 5,
                            "default": 3
                        },
                        "timeout_seconds": {
                            "type": "integer",
                            "title": "Request Timeout",
                            "description": "Request timeout in seconds",
                            "minimum": 1,
                            "maximum": 300,
                            "default": 30
                        }
                    },
                    "required": ["api_credentials", "operation"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Example list_users",
                        "description": "Example Notion operation",
                        "config": {
                            "operation": "list_users"
                        }
                    }
                ],
                defaults={
                    "operation": "list_users",
                    "retry_attempts": 3,
                    "timeout_seconds": 30
                }
            )
        )

    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Notion API operation"""
        import asyncio
        import aiohttp
        from datetime import datetime

        try:
            # Get inputs
            inputs = context.get('inputs', {})
            query_data = inputs.get('query_data', {})
            
            # DEBUG: Log what we received
            print(f"[NotionIntegration] DEBUG - Received inputs: {inputs}")
            print(f"[NotionIntegration] DEBUG - query_data type: {type(query_data)}, value: {query_data}")
            
            params = query_data.get('parameters', {})
            
            # Smart operation detection from user input or config
            operation = query_data.get('tool_name')
            if not operation:
                operation = self.config.get('operation', 'list_users')
            
            print(f"[NotionIntegration] DEBUG - Selected operation: {operation}")

            # Get configuration  
            api_credentials = self.config.get('api_credentials', '')
            retry_attempts = self.config.get('retry_attempts', 3)
            timeout_seconds = self.config.get('timeout_seconds', 30)
            
            print(f"[NotionIntegration] DEBUG - Config check: credentials={'***' if api_credentials else 'MISSING'}, retries={retry_attempts}")

            # Enhanced credentials check
            if not api_credentials:
                integration_config_name = self.config.get('integration_config_name', '')
                print(f"[NotionIntegration] DEBUG - No direct credentials, checking integration_config_name: {integration_config_name}")

            # Validate inputs
            if not api_credentials:
                print(f"[NotionIntegration] DEBUG - FAILING: No API credentials found")
                return {
                    'success': False,
                    'error': 'Notion API credentials are required',
                    'operation': operation
                }
                
            print(f"[NotionIntegration] DEBUG - Starting execution: operation={operation}, params={params}")
                
            # Setup authentication headers - BEARER AUTH
            headers = {
                'Authorization': f'Bearer {api_credentials}',
                'Content-Type': 'application/json',
                'Notion-Version': '2022-06-28'
            }

            print(f"[NotionIntegration] DEBUG - Headers configured, starting retries (max {retry_attempts})")

            # Execute operation with retries
            for attempt in range(retry_attempts + 1):
                try:
                    print(f"[NotionIntegration] DEBUG - Attempt {attempt + 1}/{retry_attempts + 1}")
                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout_seconds)) as session:
                        print(f"[NotionIntegration] DEBUG - Session created, calling _execute_operation")
                        result = await self._execute_operation(session, headers, operation, query_data, params)
                        print(f"[NotionIntegration] DEBUG - Operation result: success={result.get('success', False)}")
                        
                        if result.get('success', False):
                            return {
                                'result': result,
                                'status': 'success',
                                'execution_time': datetime.now().isoformat()
                            }
                        else:
                            return {
                                'error': result,
                                'status': 'error', 
                                'execution_time': datetime.now().isoformat()
                            }

                except asyncio.TimeoutError:
                    if attempt < retry_attempts:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return {
                        'success': False,
                        'error': f'Request timeout after {timeout_seconds} seconds',
                        'operation': operation
                    }
                except Exception as e:
                    if attempt < retry_attempts:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return {
                        'success': False,
                        'error': f'Operation failed: {str(e)}',
                        'operation': operation
                    }

        except Exception as e:
            return {
                'success': False,
                'error': f'Notion integration failed: {str(e)}',
                'operation': operation if 'operation' in locals() else 'unknown'
            }

    async def _execute_operation(self, session, headers: dict, operation: str, query_data: dict, params: dict) -> dict:
        """Execute specific Notion operation"""
        base_url = 'https://api.notion.com/v1'
        
        print(f"[NotionIntegration] DEBUG - _execute_operation called with operation='{operation}'")

        if operation == 'list_users':
            return await self._list_users(session, headers, base_url, query_data, params)
        elif operation == 'get_users':
            return await self._get_users(session, headers, base_url, query_data, params)
        elif operation == 'get_pages':
            return await self._get_pages(session, headers, base_url, query_data, params)
        elif operation == 'create_pages':
            print(f"[NotionIntegration] DEBUG - Routing to _create_pages")
            return await self._create_pages(session, headers, base_url, query_data, params)
        elif operation == 'update_pages':
            return await self._update_pages(session, headers, base_url, query_data, params)
        elif operation == 'list_databases':
            return await self._list_databases(session, headers, base_url, query_data, params)
        elif operation == 'get_databases':
            return await self._get_databases(session, headers, base_url, query_data, params)
        elif operation == 'create_databases':
            return await self._create_databases(session, headers, base_url, query_data, params)
        elif operation == 'update_databases':
            return await self._update_databases(session, headers, base_url, query_data, params)
        elif operation == 'query_databases':
            return await self._query_databases(session, headers, base_url, query_data, params)
        elif operation == 'get_blocks':
            return await self._get_blocks(session, headers, base_url, query_data, params)
        elif operation == 'get_block_children':
            return await self._get_block_children(session, headers, base_url, query_data, params)
        elif operation == 'append_block_children':
            return await self._append_block_children(session, headers, base_url, query_data, params)
        elif operation == 'update_blocks':
            return await self._update_blocks(session, headers, base_url, query_data, params)
        elif operation == 'delete_blocks':
            return await self._delete_blocks(session, headers, base_url, query_data, params)
        else:
            return {
                'success': False,
                'error': f'Unsupported operation: {operation}',
                'operation': operation
            }

    # USER OPERATIONS
    async def _list_users(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute List Users operation"""
        try:
            endpoint = '/users'
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'list_users',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'list_users failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'list_users',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'list_users error: {str(e)}',
                'operation': 'list_users'
            }

    async def _get_users(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Get Users operation"""
        try:
            endpoint = '/users/{user_id}'
            
            # Handle path parameters (replace {param} with actual values)
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for get_users',
                        'operation': 'get_users',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_users',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'get_users failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_users',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_users error: {str(e)}',
                'operation': 'get_users'
            }

    # PAGE OPERATIONS
    async def _get_pages(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Get Pages operation"""
        try:
            endpoint = '/pages/{page_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for get_pages',
                        'operation': 'get_pages',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_pages',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'get_pages failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_pages',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_pages error: {str(e)}',
                'operation': 'get_pages'
            }

    async def _create_pages(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Create Pages operation"""
        try:
            endpoint = '/pages'
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_pages',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'POST'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'create_pages failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_pages',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_pages error: {str(e)}',
                'operation': 'create_pages'
            }

    async def _list_databases(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute List Databases operation"""
        try:
            endpoint = '/databases'
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'list_databases',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'list_databases failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'list_databases',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'list_databases error: {str(e)}',
                'operation': 'list_databases'
            }

    async def _get_databases(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Get Databases operation"""
        try:
            endpoint = '/databases/{database_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for get_databases',
                        'operation': 'get_databases',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_databases',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'get_databases failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_databases',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_databases error: {str(e)}',
                'operation': 'get_databases'
            }

    async def _query_databases(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Query Databases operation"""
        try:
            endpoint = '/databases/{database_id}/query'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for query_databases',
                        'operation': 'query_databases',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'query_databases',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'POST'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'query_databases failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'query_databases',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'query_databases error: {str(e)}',
                'operation': 'query_databases'
            }

    # PAGE OPERATIONS CONTINUED
    async def _create_pages(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Create Pages operation"""
        try:
            endpoint = '/pages'
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_pages',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'POST'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'create_pages failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_pages',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_pages error: {str(e)}',
                'operation': 'create_pages'
            }
    
    async def _update_pages(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Update Pages operation"""
        try:
            endpoint = '/pages/{page_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for update_pages',
                        'operation': 'update_pages',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.patch(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'update_pages',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'PATCH'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'update_pages failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'update_pages',
                        'url': url,
                        'method': 'PATCH'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'update_pages error: {str(e)}',
                'operation': 'update_pages'
            }
    
    # DATABASE OPERATIONS CONTINUED
    async def _create_databases(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Create Databases operation"""
        try:
            endpoint = '/databases'
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_databases',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'POST'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'create_databases failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_databases',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_databases error: {str(e)}',
                'operation': 'create_databases'
            }
    
    async def _update_databases(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Update Databases operation"""
        try:
            endpoint = '/databases/{database_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for update_databases',
                        'operation': 'update_databases',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.patch(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'update_databases',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'PATCH'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'update_databases failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'update_databases',
                        'url': url,
                        'method': 'PATCH'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'update_databases error: {str(e)}',
                'operation': 'update_databases'
            }

    # BLOCK OPERATIONS  
    async def _get_blocks(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Get Blocks operation"""
        try:
            endpoint = '/blocks/{block_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for get_blocks',
                        'operation': 'get_blocks',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_blocks',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'get_blocks failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_blocks',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_blocks error: {str(e)}',
                'operation': 'get_blocks'
            }
    
    async def _get_block_children(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Get Block Children operation"""
        try:
            endpoint = '/blocks/{block_id}/children'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for get_block_children',
                        'operation': 'get_block_children',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_block_children',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'GET'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'get_block_children failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_block_children',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_block_children error: {str(e)}',
                'operation': 'get_block_children'
            }
    
    async def _append_block_children(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Append Block Children operation"""
        try:
            endpoint = '/blocks/{block_id}/children'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for append_block_children',
                        'operation': 'append_block_children',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.patch(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'append_block_children',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'PATCH'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'append_block_children failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'append_block_children',
                        'url': url,
                        'method': 'PATCH'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'append_block_children error: {str(e)}',
                'operation': 'append_block_children'
            }
    
    async def _update_blocks(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Update Blocks operation"""
        try:
            endpoint = '/blocks/{block_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for update_blocks',
                        'operation': 'update_blocks',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers,
                'json': params
            }
            
            async with session.patch(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'update_blocks',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'PATCH'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'update_blocks failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'update_blocks',
                        'url': url,
                        'method': 'PATCH'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'update_blocks error: {str(e)}',
                'operation': 'update_blocks'
            }
    
    async def _delete_blocks(self, session, headers: dict, base_url: str, query_data: dict, params: dict) -> dict:
        """Execute Delete Blocks operation"""
        try:
            endpoint = '/blocks/{block_id}'
            
            # Handle path parameters
            import re
            path_params = re.findall(r'\{([^}]+)\}', endpoint)
            for param in path_params:
                if param in params:
                    value = params.pop(param)
                    endpoint = endpoint.replace(f'{{{param}}}', str(value))
                else:
                    return {
                        'success': False,
                        'error': f'Required parameter {param} not provided for delete_blocks',
                        'operation': 'delete_blocks',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            async with session.delete(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'delete_blocks',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'DELETE'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'delete_blocks failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'delete_blocks',
                        'url': url,
                        'method': 'DELETE'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'delete_blocks error: {str(e)}',
                'operation': 'delete_blocks'
            }

    def generate_code(self, language: str = "python") -> str:
        """Generate code for this node"""
        operation = self.config.get('operation', 'list_users')
        return f'''
# Notion Integration - {operation}
import aiohttp

api_token = "{self.config.get('api_credentials', 'YOUR_API_TOKEN')}"
headers = {{
    'Authorization': f'Bearer {{api_token}}',
    'Content-Type': 'application/json',
    'Notion-Version': '2022-06-28'
}}

# Execute {operation} operation
async with aiohttp.ClientSession() as session:
    # Implementation for {operation}
    pass
'''