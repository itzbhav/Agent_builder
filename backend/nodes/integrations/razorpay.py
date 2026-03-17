"""
Razorpay Integration Node
=======================
Razorpay integration for AgentBuilder
"""

from typing import Dict, Any, List, Optional
import json
import asyncio
import aiohttp
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig

class RazorpayIntegrationNode(BaseNode):
    """Razorpay integration node"""

    def get_definition(self) -> NodeDefinition:
      return NodeDefinition(
          id="razorpay_integration",
          name="Razorpay Integration", 
          category=NodeCategory.INTEGRATION,
          description="Interact with Razorpay APIs",
          icon="razorpay",
          inputs=[
              NodePort(
                  id="trigger",
                  name="Trigger",
                  type="any",
                  required=True,
                  description="Trigger the Razorpay operation"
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
                  description="Razorpay API response"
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
                          "title": "Razorpay API Credentials",
                          "description": "Your Razorpay credentials in format: key_id:secret (e.g., rzp_test_xxx:your_secret)",
                          "format": "password"
                      },
                      "operation": {
                          "type": "string",
                          "enum": [
                                                                     "create_orders",
                                                                     "get_orders",
                                                                     "get_payments",
                                                                     "list_payments",
                                                                     "create_capture",
                                                                     "create_refund",
                                                                     "get_refunds",
                                                                     "create_customers",
                                                                     "get_customers",
                                                                     "update_customers",
                                                                     "create_invoices",
                                                                     "get_invoices",
                                                                     "create_cancel",
                                                                     "create_payment_links",
                                                                     "get_payment_links",
                                                                     "create_subscriptions",
                                                                     "get_subscriptions",
                                                                     "create_plans",
                                                                     "get_plans",
                                                                     "list_settlements",
                                                                     "get_settlements",
                                                                     "create_transfers",
                                                                     "get_transfers",
                                                                     "create_virtual_accounts",
                                                                     "get_virtual_accounts",
                                                                     "create_cards",
                                                                     "get_cards"
                                 ],
                          "default": "create_orders",
                          "title": "Operation",
                          "description": "The Razorpay API operation to perform"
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
                      "name": "Example create_orders",
                      "description": "Example Razorpay operation",
                      "config": {
                          "operation": "create_orders"
                      }
                  }
              ],
              defaults={
                  "operation": "create_orders",
                  "retry_attempts": 3,
                  "timeout_seconds": 30
              }
          )
      )

    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Razorpay API operation"""
        import asyncio
        import aiohttp
        from datetime import datetime

        try:
            # Get inputs
            inputs = context.get('inputs', {})
            query_data = inputs.get('query_data', {})
            params = query_data.get('parameters', {})
            
            # Smart operation detection from user input or config
            operation = query_data.get('tool_name')
            if not operation:
                user_input = query_data.get('user_input', '').lower()
                if 'customer' in user_input:
                    operation = 'create_customers'
                elif 'order' in user_input:
                    operation = 'create_orders'
                elif 'payment' in user_input:
                    operation = 'get_payments'
                else:
                    operation = self.config.get('operation', 'create_orders')
            
            # Debug logging
            print(f"[RAZORPAY DEBUG] inputs: {inputs}")
            print(f"[RAZORPAY DEBUG] query_data: {query_data}")
            print(f"[RAZORPAY DEBUG] operation extracted: {operation}")
            print(f"[RAZORPAY DEBUG] config operation: {self.config.get('operation', 'N/A')}")
            print(f"[RAZORPAY DEBUG] params: {params}")

            # Get configuration
            api_credentials = self.config.get('api_credentials', '')
            retry_attempts = self.config.get('retry_attempts', 3)
            timeout_seconds = self.config.get('timeout_seconds', 30)
            
            # Split combined credentials (format: "key_id:secret")
            if api_credentials and ':' in api_credentials:
                # Debug: Check for whitespace or hidden characters
                print(f"[RAZORPAY DEBUG] Raw credentials length: {len(api_credentials)}")
                print(f"[RAZORPAY DEBUG] Raw credentials repr: {repr(api_credentials[:50])}...")
                
                api_key, api_secret = api_credentials.split(':', 1)
                
                # Strip any whitespace
                api_key = api_key.strip()
                api_secret = api_secret.strip()
                
                print(f"[RAZORPAY DEBUG] After split - Key: '{api_key}' (len={len(api_key)})")
                print(f"[RAZORPAY DEBUG] After split - Secret: '{api_secret[:10]}...' (len={len(api_secret)})")
            else:
                # Fallback to old format for backwards compatibility
                api_key = self.config.get('api_key', '')
                api_secret = self.config.get('api_secret', '')
                if not (api_key and api_secret):
                    return {
                        'success': False,
                        'error': 'Razorpay API credentials required. Format: key_id:secret (e.g., rzp_test_xxx:your_secret)',
                        'operation': operation
                    }






            # Setup headers with Basic Auth
            import base64
            auth_string = f"{api_key}:{api_secret}"
            print(f"[RAZORPAY DEBUG] Auth string length: {len(auth_string)}")
            print(f"[RAZORPAY DEBUG] Key ID: {api_key[:20]}... (length: {len(api_key)})")
            print(f"[RAZORPAY DEBUG] Secret: {api_secret[:5]}... (length: {len(api_secret)})")
            
            auth_bytes = auth_string.encode('ascii')
            auth_b64 = base64.b64encode(auth_bytes).decode('ascii')
            print(f"[RAZORPAY DEBUG] Base64 auth: {auth_b64[:30]}...")
            
            headers = {
                'Authorization': f'Basic {auth_b64}',
                'Content-Type': 'application/json'
            }
            print(f"[RAZORPAY DEBUG] Headers prepared: {list(headers.keys())}")

            # Execute operation with retries
            for attempt in range(retry_attempts + 1):
                try:
                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout_seconds)) as session:
                        result = await self._execute_operation(session, headers, operation, query_data,params)
                        print(result)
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
                'error': f'Razorpay integration failed: {str(e)}',
                'operation': operation if 'operation' in locals() else 'unknown'
            }

    async def _execute_operation(self, session, headers: dict, operation: str, query_data: dict, params:dict) -> dict:
        """Execute specific Razorpay operation"""
        base_url = 'https://api.razorpay.com'

        if operation == 'create_orders':
            return await self._create_orders(session, headers, base_url, query_data, params)
        elif operation == 'get_orders':
            return await self._get_orders(session, headers, base_url, query_data, params)
        elif operation == 'get_payments':
            return await self._get_payments(session, headers, base_url, query_data, params)
        elif operation == 'list_payments':
            return await self._list_payments(session, headers, base_url, query_data, params)
        elif operation == 'create_capture':
            return await self._create_capture(session, headers, base_url, query_data, params)
        elif operation == 'create_refund':
            return await self._create_refund(session, headers, base_url, query_data, params)
        elif operation == 'get_refunds':
            return await self._get_refunds(session, headers, base_url, query_data, params)
        elif operation == 'create_customers':
            return await self._create_customers(session, headers, base_url, query_data, params)
        elif operation == 'get_customers':
            return await self._get_customers(session, headers, base_url, query_data, params)
        elif operation == 'update_customers':
            return await self._update_customers(session, headers, base_url, query_data, params)
        elif operation == 'create_invoices':
            return await self._create_invoices(session, headers, base_url, query_data, params)
        elif operation == 'get_invoices':
            return await self._get_invoices(session, headers, base_url, query_data, params)
        elif operation == 'create_cancel':
            return await self._create_cancel(session, headers, base_url, query_data, params)
        elif operation == 'create_payment_links':
            return await self._create_payment_links(session, headers, base_url, query_data, params)
        elif operation == 'get_payment_links':
            return await self._get_payment_links(session, headers, base_url, query_data, params)
        elif operation == 'create_subscriptions':
            return await self._create_subscriptions(session, headers, base_url, query_data, params)
        elif operation == 'get_subscriptions':
            return await self._get_subscriptions(session, headers, base_url, query_data, params)
        elif operation == 'create_plans':
            return await self._create_plans(session, headers, base_url, query_data, params)
        elif operation == 'get_plans':
            return await self._get_plans(session, headers, base_url, query_data, params)
        elif operation == 'list_settlements':
            return await self._list_settlements(session, headers, base_url, query_data, params)
        elif operation == 'get_settlements':
            return await self._get_settlements(session, headers, base_url, query_data, params)
        elif operation == 'create_transfers':
            return await self._create_transfers(session, headers, base_url, query_data, params)
        elif operation == 'get_transfers':
            return await self._get_transfers(session, headers, base_url, query_data, params)
        elif operation == 'create_virtual_accounts':
            return await self._create_virtual_accounts(session, headers, base_url, query_data, params)
        elif operation == 'get_virtual_accounts':
            return await self._get_virtual_accounts(session, headers, base_url, query_data, params)
        elif operation == 'create_cards':
            return await self._create_cards(session, headers, base_url, query_data, params)
        elif operation == 'get_cards':
            return await self._get_cards(session, headers, base_url, query_data, params)
        else:
            return {
                'success': False,
                'error': f'Unsupported operation: {operation}',
                'operation': operation
            }

    def generate_code(self, language: str = "python") -> str:
        """Generate code for this node"""
        operation = self.config.get('operation', 'create_orders')
        return f'''
# Razorpay Integration - {operation}
import aiohttp

api_token = "{self.config.get('api_token', 'YOUR_API_TOKEN')}"
headers = {{
    'Authorization': f'Bearer {{api_token}}',
    'Content-Type': 'application/json'
}}

# Execute {operation} operation
async with aiohttp.ClientSession() as session:
    # Implementation for {operation}
    pass
'''

    async def _create_orders(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Orders operation"""
        try:
            # Use the clean params directly (already extracted in execute method)
            # No need for complex extraction - params contains clean parameters
            
            # Build endpoint URL
            endpoint = '/v1/orders'
            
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
                        'error': f'Required parameter {param} not provided for create_orders',
                        'operation': 'create_orders',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_orders',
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
                        'error': f'create_orders failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_orders',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_orders error: {str(e)}',
                'operation': 'create_orders'
            }



    async def _get_orders(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Orders operation"""
        try:
            # Use the clean params directly (already extracted in execute method)
            
            # Build endpoint URL
            endpoint = '/v1/orders/{order_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_orders',
                        'operation': 'get_orders',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_orders',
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
                        'error': f'get_orders failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_orders',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_orders error: {str(e)}',
                'operation': 'get_orders'
            }


    async def _list_payments(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute List Payments operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payments'
            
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
                        'error': f'Required parameter {param} not provided for list_payments',
                        'operation': 'list_payments',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'list_payments',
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
                        'error': f'list_payments failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'list_payments',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'list_payments error: {str(e)}',
                'operation': 'list_payments'
            }

    async def _get_payments(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Payments operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payments/{payment_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_payments',
                        'operation': 'get_payments',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_payments',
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
                        'error': f'get_payments failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_payments',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_payments error: {str(e)}',
                'operation': 'get_payments'
            }

    async def _create_capture(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Capture operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payments/{payment_id}/capture'
            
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
                        'error': f'Required parameter {param} not provided for create_capture',
                        'operation': 'create_capture',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_capture',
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
                        'error': f'create_capture failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_capture',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_capture error: {str(e)}',
                'operation': 'create_capture'
            }

    async def _create_refund(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Refund operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payments/{payment_id}/refund'
            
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
                        'error': f'Required parameter {param} not provided for create_refund',
                        'operation': 'create_refund',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_refund',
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
                        'error': f'create_refund failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_refund',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_refund error: {str(e)}',
                'operation': 'create_refund'
            }


    async def _get_refunds(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Refunds operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/refunds/{refund_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_refunds',
                        'operation': 'get_refunds',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_refunds',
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
                        'error': f'get_refunds failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_refunds',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_refunds error: {str(e)}',
                'operation': 'get_refunds'
            }

    async def _create_customers(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Customers operation"""
        try:
            # Use clean params directly
            
            
            
            # Build endpoint URL
            endpoint = '/v1/customers'
            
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
                        'error': f'Required parameter {param} not provided for create_customers',
                        'operation': 'create_customers',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_customers',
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
                        'error': f'create_customers failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_customers',
                        'url': url,
                        'method': 'POST'


                        
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_customers error: {str(e)}',
                'operation': 'create_customers'
            }

    async def _get_customers(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Customers operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/customers/{customer_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_customers',
                        'operation': 'get_customers',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_customers',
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
                        'error': f'get_customers failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_customers',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_customers error: {str(e)}',
                'operation': 'get_customers'
            }

    async def _update_customers(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Update Customers operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/customers/{customer_id}'
            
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
                        'error': f'Required parameter {param} not provided for update_customers',
                        'operation': 'update_customers',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'PUT' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'PUT' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.put(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'update_customers',
                        'data': data,
                        'status_code': response.status,
                        'url': url,
                        'method': 'PUT'
                    }
                else:
                    try:
                        error_data = await response.json()
                        error_msg = error_data.get('message', error_data.get('error', str(error_data)))
                    except:
                        error_msg = await response.text()
                    
                    return {
                        'success': False,
                        'error': f'update_customers failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'update_customers',
                        'url': url,
                        'method': 'PUT'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'update_customers error: {str(e)}',
                'operation': 'update_customers'
            }

    async def _create_invoices(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Invoices operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/invoices'
            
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
                        'error': f'Required parameter {param} not provided for create_invoices',
                        'operation': 'create_invoices',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_invoices',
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
                        'error': f'create_invoices failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_invoices',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_invoices error: {str(e)}',
                'operation': 'create_invoices'
            }

    async def _get_invoices(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Invoices operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/invoices/{invoice_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_invoices',
                        'operation': 'get_invoices',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_invoices',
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
                        'error': f'get_invoices failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_invoices',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_invoices error: {str(e)}',
                'operation': 'get_invoices'
            }

    async def _create_cancel(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Cancel operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/invoices/{invoice_id}/cancel'
            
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
                        'error': f'Required parameter {param} not provided for create_cancel',
                        'operation': 'create_cancel',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_cancel',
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
                        'error': f'create_cancel failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_cancel',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_cancel error: {str(e)}',
                'operation': 'create_cancel'
            }

    async def _create_payment_links(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Payment Links operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payment_links'
            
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
                        'error': f'Required parameter {param} not provided for create_payment_links',
                        'operation': 'create_payment_links',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_payment_links',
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
                        'error': f'create_payment_links failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_payment_links',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_payment_links error: {str(e)}',
                'operation': 'create_payment_links'
            }

    async def _get_payment_links(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Payment Links operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/payment_links/{payment_link_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_payment_links',
                        'operation': 'get_payment_links',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_payment_links',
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
                        'error': f'get_payment_links failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_payment_links',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_payment_links error: {str(e)}',
                'operation': 'get_payment_links'
            }


    async def _create_subscriptions(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Subscriptions operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/subscriptions'
            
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
                        'error': f'Required parameter {param} not provided for create_subscriptions',
                        'operation': 'create_subscriptions',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_subscriptions',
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
                        'error': f'create_subscriptions failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_subscriptions',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_subscriptions error: {str(e)}',
                'operation': 'create_subscriptions'
            }

    async def _get_subscriptions(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Subscriptions operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/subscriptions/{subscription_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_subscriptions',
                        'operation': 'get_subscriptions',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_subscriptions',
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
                        'error': f'get_subscriptions failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_subscriptions',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_subscriptions error: {str(e)}',
                'operation': 'get_subscriptions'
            }


    async def _create_plans(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Plans operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/plans'
            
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
                        'error': f'Required parameter {param} not provided for create_plans',
                        'operation': 'create_plans',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_plans',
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
                        'error': f'create_plans failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_plans',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_plans error: {str(e)}',
                'operation': 'create_plans'
            }

    async def _get_plans(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Plans operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/plans/{plan_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_plans',
                        'operation': 'get_plans',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_plans',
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
                        'error': f'get_plans failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_plans',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_plans error: {str(e)}',
                'operation': 'get_plans'
            }

    async def _list_settlements(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute List Settlements operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/settlements'
            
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
                        'error': f'Required parameter {param} not provided for list_settlements',
                        'operation': 'list_settlements',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'list_settlements',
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
                        'error': f'list_settlements failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'list_settlements',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'list_settlements error: {str(e)}',
                'operation': 'list_settlements'
            }

    async def _get_settlements(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Settlements operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/settlements/{settlement_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_settlements',
                        'operation': 'get_settlements',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_settlements',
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
                        'error': f'get_settlements failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_settlements',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_settlements error: {str(e)}',
                'operation': 'get_settlements'
            }

    async def _create_transfers(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Transfers operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/transfers'
            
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
                        'error': f'Required parameter {param} not provided for create_transfers',
                        'operation': 'create_transfers',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_transfers',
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
                        'error': f'create_transfers failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_transfers',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_transfers error: {str(e)}',
                'operation': 'create_transfers'
            }

    async def _get_transfers(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Transfers operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/transfers/{transfer_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_transfers',
                        'operation': 'get_transfers',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_transfers',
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
                        'error': f'get_transfers failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_transfers',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_transfers error: {str(e)}',
                'operation': 'get_transfers'
            }

    async def _create_virtual_accounts(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Virtual Accounts operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/virtual_accounts'
            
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
                        'error': f'Required parameter {param} not provided for create_virtual_accounts',
                        'operation': 'create_virtual_accounts',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_virtual_accounts',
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
                        'error': f'create_virtual_accounts failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_virtual_accounts',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_virtual_accounts error: {str(e)}',
                'operation': 'create_virtual_accounts'
            }

    async def _get_virtual_accounts(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Virtual Accounts operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/virtual_accounts/{virtual_account_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_virtual_accounts',
                        'operation': 'get_virtual_accounts',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_virtual_accounts',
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
                        'error': f'get_virtual_accounts failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_virtual_accounts',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_virtual_accounts error: {str(e)}',
                'operation': 'get_virtual_accounts'
            }


    async def _create_cards(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Create Cards operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/cards'
            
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
                        'error': f'Required parameter {param} not provided for create_cards',
                        'operation': 'create_cards',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'POST' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'POST' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.post(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'create_cards',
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
                        'error': f'create_cards failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'create_cards',
                        'url': url,
                        'method': 'POST'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'create_cards error: {str(e)}',
                'operation': 'create_cards'
            }

    async def _get_cards(
        self, session, headers: dict, base_url: str, query_data: dict, params: dict
    ) -> dict:
        """Execute Get Cards operation"""
        try:
            # Use clean params directly
            # params already clean from execute method
            
            # Build endpoint URL
            endpoint = '/v1/cards/{card_id}'
            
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
                        'error': f'Required parameter {param} not provided for get_cards',
                        'operation': 'get_cards',
                        'required_parameters': path_params
                    }
            
            url = f'{base_url}{endpoint}'
            
            # Make API request
            request_kwargs = {
                'url': url,
                'headers': headers
            }
            
            if 'GET' in ['POST', 'PUT', 'PATCH']:
                request_kwargs['json'] = params
            elif 'GET' == 'GET' and params:
                request_kwargs['params'] = params
            
            async with session.get(**request_kwargs) as response:
                if response.status < 400:
                    try:
                        data = await response.json()
                    except:
                        data = {'response': await response.text()}
                    
                    return {
                        'success': True,
                        'operation': 'get_cards',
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
                        'error': f'get_cards failed: {error_msg}',
                        'status_code': response.status,
                        'operation': 'get_cards',
                        'url': url,
                        'method': 'GET'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'get_cards error: {str(e)}',
                'operation': 'get_cards'
            }