"""
Integration Framework
=====================
Base classes and common integrations for external services.
"""

from typing import Dict, Any, Optional, List
import aiohttp
import asyncio
from abc import ABC, abstractmethod
import json
import logging
from urllib.parse import urljoin
import asyncpg
import motor.motor_asyncio
from datetime import datetime


class Integration(ABC):
    """Base class for all integrations"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @abstractmethod
    async def initialize(self):
        """Initialize the integration (e.g., test connection)"""
        pass
    
    @abstractmethod
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute an action on this integration"""
        pass
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - cleanup"""
        pass


class HTTPIntegration(Integration):
    """
    Generic HTTP/REST API integration.
    Can be configured for any REST API.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get('base_url', '').rstrip('/')
        self.headers = config.get('headers', {})
        self.auth_config = config.get('auth', {})
        self.timeout = config.get('timeout', 30)
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def initialize(self):
        """Initialize HTTP session"""
        # Set up authentication headers
        auth_type = self.auth_config.get('type', 'none')
        
        if auth_type == 'bearer':
            token = self.auth_config.get('token', '')
            self.headers['Authorization'] = f'Bearer {token}'
        elif auth_type == 'api_key':
            key_name = self.auth_config.get('header_name', 'X-API-Key')
            key_value = self.auth_config.get('api_key', '')
            self.headers[key_name] = key_value
        elif auth_type == 'basic':
            import base64
            username = self.auth_config.get('username', '')
            password = self.auth_config.get('password', '')
            credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
            self.headers['Authorization'] = f'Basic {credentials}'
        
        # Create session
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=self.timeout)
        )
        
        # Test connection if configured
        if self.config.get('test_on_init', False):
            test_endpoint = self.config.get('test_endpoint', '/')
            try:
                async with self.session.get(urljoin(self.base_url, test_endpoint)) as response:
                    if response.status >= 400:
                        raise Exception(f"Connection test failed: {response.status}")
                self.logger.info("HTTP integration initialized successfully")
            except Exception as e:
                await self.session.close()
                raise Exception(f"Failed to initialize HTTP integration: {e}")
    
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute HTTP request based on action configuration"""
        if not self.session:
            raise Exception("HTTP integration not initialized")
        
        # Get endpoint configuration
        endpoints = self.config.get('endpoints', {})
        endpoint_config = endpoints.get(action)
        
        if not endpoint_config:
            # Try to execute as raw request if no endpoint config
            if 'url' in params and 'method' in params:
                return await self._execute_raw_request(params)
            else:
                raise ValueError(f"Unknown action: {action}")
        
        # Build request from endpoint configuration
        method = endpoint_config.get('method', 'GET').upper()
        path = endpoint_config.get('path', '/')
        
        # Substitute path parameters
        for key, value in params.items():
            path = path.replace(f'{{{key}}}', str(value))
        
        url = urljoin(self.base_url, path)
        
        # Prepare request parameters
        request_params = {
            'url': url,
            'method': method
        }
        
        # Add query parameters
        if 'query' in endpoint_config:
            query_params = {}
            for param_name, param_config in endpoint_config['query'].items():
                if param_name in params:
                    query_params[param_name] = params[param_name]
            if query_params:
                request_params['params'] = query_params
        
        # Add body
        if method in ['POST', 'PUT', 'PATCH']:
            body_config = endpoint_config.get('body', {})
            if body_config:
                body = {}
                for field_name, field_config in body_config.items():
                    if field_name in params:
                        body[field_name] = params[field_name]
                request_params['json'] = body
            elif 'body' in params:
                request_params['json'] = params['body']
        
        # Execute request
        async with self.session.request(**request_params) as response:
            response_data = {
                'status': response.status,
                'headers': dict(response.headers)
            }
            
            try:
                response_data['data'] = await response.json()
            except:
                response_data['data'] = await response.text()
            
            # Check for errors
            if response.status >= 400:
                self.logger.error(f"HTTP request failed: {response.status} - {response_data['data']}")
                raise Exception(f"HTTP request failed: {response.status}")
            
            # Extract response based on configuration
            response_mapping = endpoint_config.get('response', {})
            if response_mapping:
                return self._extract_response(response_data['data'], response_mapping)
            else:
                return response_data['data']
    
    async def _execute_raw_request(self, params: Dict[str, Any]) -> Any:
        """Execute raw HTTP request"""
        method = params.get('method', 'GET').upper()
        url = params.get('url')
        headers = params.get('headers', {})
        
        request_params = {
            'method': method,
            'url': url,
            'headers': {**self.headers, **headers}
        }
        
        if 'params' in params:
            request_params['params'] = params['params']
        
        if 'json' in params:
            request_params['json'] = params['json']
        elif 'data' in params:
            request_params['data'] = params['data']
        
        async with self.session.request(**request_params) as response:
            try:
                return await response.json()
            except:
                return await response.text()
    
    def _extract_response(self, data: Any, mapping: Dict[str, str]) -> Any:
        """Extract data from response based on mapping"""
        result = {}
        for output_key, path in mapping.items():
            # Simple JSON path extraction (can be enhanced)
            value = data
            for part in path.split('.'):
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    break
            result[output_key] = value
        return result
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup session"""
        if self.session:
            await self.session.close()


class DatabaseIntegration(Integration):
    """
    Generic database integration supporting multiple database types.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.db_type = config.get('type', 'postgresql')
        self.connection_string = config.get('connection_string')
        self.connection = None
        
    async def initialize(self):
        """Initialize database connection"""
        if self.db_type == 'postgresql':
            self.connection = await asyncpg.connect(self.connection_string)
        elif self.db_type == 'mongodb':
            client = motor.motor_asyncio.AsyncIOMotorClient(self.connection_string)
            self.connection = client.get_default_database()
        else:
            raise ValueError(f"Unsupported database type: {self.db_type}")
        
        self.logger.info(f"Database integration initialized: {self.db_type}")
    
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute database operation"""
        operations = self.config.get('operations', {})
        operation_config = operations.get(action)
        
        if not operation_config:
            # Try to execute as raw query if no operation config
            if 'query' in params:
                return await self._execute_raw_query(params)
            else:
                raise ValueError(f"Unknown action: {action}")
        
        query_type = operation_config.get('type', 'query')
        
        if self.db_type == 'postgresql':
            return await self._execute_postgresql(operation_config, params)
        elif self.db_type == 'mongodb':
            return await self._execute_mongodb(operation_config, params)
    
    async def _execute_postgresql(self, config: Dict[str, Any], params: Dict[str, Any]) -> Any:
        """Execute PostgreSQL operation"""
        query = config.get('query', '')
        
        # Substitute parameters
        for key, value in params.items():
            query = query.replace(f':{key}', f"'{value}'" if isinstance(value, str) else str(value))
        
        if config.get('type') == 'query':
            rows = await self.connection.fetch(query)
            return [dict(row) for row in rows]
        else:
            result = await self.connection.execute(query)
            return {'affected_rows': result}
    
    async def _execute_mongodb(self, config: Dict[str, Any], params: Dict[str, Any]) -> Any:
        """Execute MongoDB operation"""
        collection_name = config.get('collection')
        operation = config.get('operation', 'find')
        
        collection = self.connection[collection_name]
        
        if operation == 'find':
            filter_query = config.get('filter', {})
            # Substitute parameters in filter
            for key, value in params.items():
                filter_query = json.loads(
                    json.dumps(filter_query).replace(f'${key}', json.dumps(value))
                )
            
            cursor = collection.find(filter_query)
            return await cursor.to_list(length=config.get('limit', 100))
        
        elif operation == 'insert':
            document = params.get('document', params)
            result = await collection.insert_one(document)
            return {'inserted_id': str(result.inserted_id)}
        
        elif operation == 'update':
            filter_query = config.get('filter', {})
            update_query = config.get('update', {})
            result = await collection.update_many(filter_query, update_query)
            return {
                'matched_count': result.matched_count,
                'modified_count': result.modified_count
            }
    
    async def _execute_raw_query(self, params: Dict[str, Any]) -> Any:
        """Execute raw query"""
        query = params.get('query')
        
        if self.db_type == 'postgresql':
            if query.strip().upper().startswith('SELECT'):
                rows = await self.connection.fetch(query)
                return [dict(row) for row in rows]
            else:
                result = await self.connection.execute(query)
                return {'result': result}
        
        elif self.db_type == 'mongodb':
            # For MongoDB, expect a structured query
            collection = params.get('collection')
            operation = params.get('operation')
            
            if not collection or not operation:
                raise ValueError("MongoDB raw query requires 'collection' and 'operation'")
            
            return await self._execute_mongodb(
                {'collection': collection, 'operation': operation},
                params
            )
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup connection"""
        if self.connection:
            if self.db_type == 'postgresql':
                await self.connection.close()
            # MongoDB client cleanup is handled by motor


class WebhookIntegration(Integration):
    """
    Integration for sending webhooks to external services.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def initialize(self):
        """Initialize webhook client"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.get('timeout', 30))
        )
    
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Send webhook"""
        webhooks = self.config.get('webhooks', {})
        webhook_config = webhooks.get(action)
        
        if not webhook_config:
            if 'url' in params:
                # Direct webhook send
                webhook_config = params
            else:
                raise ValueError(f"Unknown webhook action: {action}")
        
        url = webhook_config.get('url')
        method = webhook_config.get('method', 'POST').upper()
        headers = webhook_config.get('headers', {})
        
        # Build payload
        payload = params.get('payload', params)
        
        # Add timestamp and action
        if webhook_config.get('include_metadata', True):
            payload = {
                'action': action,
                'timestamp': datetime.now().isoformat(),
                'data': payload
            }
        
        async with self.session.request(
            method=method,
            url=url,
            headers=headers,
            json=payload
        ) as response:
            return {
                'status': response.status,
                'response': await response.text()
            }
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup session"""
        if self.session:
            await self.session.close()


# Factory function to create integrations
def create_integration(integration_type: str, config: Dict[str, Any]) -> Integration:
    """Factory function to create integration instances"""
    integration_classes = {
        'http': HTTPIntegration,
        'database': DatabaseIntegration,
        'webhook': WebhookIntegration
    }
    
    integration_class = integration_classes.get(integration_type)
    if not integration_class:
        raise ValueError(f"Unknown integration type: {integration_type}")
    
    return integration_class(config)