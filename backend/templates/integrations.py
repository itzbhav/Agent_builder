"""
Integration Templates for Generated Agents
==========================================
This file is copied to generated agents to provide integration functionality.
"""

from typing import Dict, Any, Optional, List
import aiohttp
import asyncio
from abc import ABC, abstractmethod
import json
import logging
from urllib.parse import urljoin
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


class HTTPIntegration(Integration):
    """
    Generic HTTP/REST API integration.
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
        
        # Create session
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=self.timeout)
        )
    
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute HTTP request"""
        if not self.session:
            await self.initialize()
        
        method = params.get('method', 'GET').upper()
        url = params.get('url', '')
        
        # Make URL absolute if needed
        if not url.startswith('http'):
            url = urljoin(self.base_url, url)
        
        request_params = {
            'method': method,
            'url': url
        }
        
        if 'params' in params:
            request_params['params'] = params['params']
        
        if 'json' in params:
            request_params['json'] = params['json']
        elif 'data' in params:
            request_params['data'] = params['data']
        
        if 'headers' in params:
            request_params['headers'] = {**self.headers, **params['headers']}
        
        async with self.session.request(**request_params) as response:
            try:
                return await response.json()
            except:
                return await response.text()
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup session"""
        if self.session:
            await self.session.close()


class DatabaseIntegration(Integration):
    """
    Generic database integration (simplified for generated agents).
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.db_type = config.get('type', 'postgresql')
        self.connection_string = config.get('connection_string')
        
    async def initialize(self):
        """Initialize database connection"""
        # In production, would initialize actual DB connection
        self.logger.info(f"Database integration initialized: {self.db_type}")
    
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute database operation"""
        # Simplified implementation
        self.logger.info(f"Database {action}: {params}")
        return {"message": "Database operation placeholder"}


class WebhookIntegration(Integration):
    """
    Integration for sending webhooks.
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
        if not self.session:
            await self.initialize()
        
        url = params.get('url')
        payload = params.get('payload', {})
        
        async with self.session.post(url, json=payload) as response:
            return {
                'status': response.status,
                'response': await response.text()
            }
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup session"""
        if self.session:
            await self.session.close()


# Factory function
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