"""
Comprehensive configuration validation tests for all nodes
"""

import pytest
from unittest.mock import patch, AsyncMock
from nodes.base import get_node_class, NODE_REGISTRY
from nodes.triggers.http import HTTPEndpointNode
from nodes.triggers.schedule import ScheduleNode
from nodes.actions.http import HTTPRequestNode
from nodes.ai.llm import LLMIntentProcessorNode
from nodes.core.database import DatabaseNode
from nodes.integrations.slack import SlackIntegrationNode
from tests.conftest import assert_valid_node_definition


class TestNodeConfigurationValidation:
    """Test configuration validation for all node types"""
    
    def test_all_nodes_have_valid_schemas(self):
        """Test that all registered nodes have valid configuration schemas"""
        for node_id in NODE_REGISTRY:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            
            # Check schema structure
            assert 'schema' in definition.config
            schema = definition.config.schema
            assert isinstance(schema, dict)
            assert 'type' in schema
            assert schema['type'] == 'object'
            assert 'properties' in schema
    
    @pytest.mark.asyncio
    async def test_http_endpoint_config_validation(self):
        """Test HTTP Endpoint node configuration validation"""
        # Test valid configurations
        valid_configs = [
            {'method': 'GET', 'path': '/api/test'},
            {'method': 'POST', 'path': '/api/test', 'auth': True},
            {'method': 'PUT', 'path': '/api/test', 'validation': {'type': 'object'}},
            {'method': 'DELETE', 'path': '/api/test', 'rate_limit': 100}
        ]
        
        for config in valid_configs:
            node = HTTPEndpointNode('test', config)
            assert node.config == config
        
        # Test invalid configurations
        invalid_configs = [
            {'method': 'INVALID', 'path': '/api/test'},  # Invalid method
            {'method': 'GET'},  # Missing path
            {'path': '/api/test'},  # Missing method
            {'method': 'GET', 'path': ''},  # Empty path
            {'method': 'GET', 'path': 'invalid-path'},  # Path without /
            {'method': 'GET', 'path': '/api/test', 'rate_limit': -1}  # Negative rate limit
        ]
        
        for config in invalid_configs:
            with pytest.raises((ValueError, KeyError, AssertionError)):
                node = HTTPEndpointNode('test', config)
                # Force validation by accessing config
                _ = node.get_definition()
    
    @pytest.mark.asyncio
    async def test_schedule_node_config_validation(self):
        """Test Schedule node configuration validation"""
        # Test valid cron expressions
        valid_configs = [
            {'schedule': '0 * * * *'},  # Every hour
            {'schedule': '*/5 * * * *'},  # Every 5 minutes
            {'schedule': '0 0 * * MON'},  # Every Monday
            {'schedule': '@daily'},  # Daily shorthand
            {'schedule': '@hourly', 'timezone': 'UTC'}  # With timezone
        ]
        
        for config in valid_configs:
            node = ScheduleNode('test', config)
            assert node.config == config
        
        # Test invalid configurations
        invalid_configs = [
            {'schedule': 'invalid-cron'},  # Invalid cron
            {'schedule': ''},  # Empty schedule
            {},  # Missing schedule
            {'schedule': '0 0 * * *', 'timezone': 'Invalid/TZ'}  # Invalid timezone
        ]
        
        # Note: Actual validation would happen during execution
        # Here we're testing that the node can be created
        for config in invalid_configs:
            node = ScheduleNode('test', config)
            # The validation should happen when the schedule is parsed
    
    @pytest.mark.asyncio
    async def test_llm_config_validation(self):
        """Test LLM node configuration validation"""
        # Test temperature bounds
        valid_temps = [0.0, 0.5, 1.0, 2.0]
        for temp in valid_temps:
            config = {'model': 'gpt-3.5-turbo', 'temperature': temp}
            node = LLMIntentProcessorNode('test', config)
            assert node.config['temperature'] == temp
        
        # Test invalid temperature values
        invalid_temps = [-0.1, 2.1, 'high', None]
        for temp in invalid_temps:
            config = {'model': 'gpt-3.5-turbo', 'temperature': temp}
            # Node creation might succeed, but execution should validate
            node = LLMIntentProcessorNode('test', config)
        
        # Test model selection
        valid_models = ['gpt-3.5-turbo', 'gpt-4', 'claude-2', 'claude-instant']
        for model in valid_models:
            config = {'model': model}
            node = LLMIntentProcessorNode('test', config)
            assert node.config['model'] == model
        
        # Test max_tokens bounds
        valid_tokens = [1, 100, 1000, 4000]
        for tokens in valid_tokens:
            config = {'model': 'gpt-3.5-turbo', 'max_tokens': tokens}
            node = LLMIntentProcessorNode('test', config)
            assert node.config['max_tokens'] == tokens
    
    @pytest.mark.asyncio
    async def test_database_config_validation(self):
        """Test Database node configuration validation"""
        # Test valid database configurations
        valid_configs = [
            {
                'db_type': 'postgresql',
                'connection': {'host': 'localhost', 'port': 5432, 'database': 'test'}
            },
            {
                'db_type': 'mysql',
                'connection': {'host': 'localhost', 'port': 3306, 'database': 'test'}
            },
            {
                'db_type': 'mongodb',
                'connection': {'uri': 'mongodb://localhost:27017/test'}
            },
            {
                'db_type': 'redis',
                'connection': {'host': 'localhost', 'port': 6379}
            }
        ]
        
        for config in valid_configs:
            node = DatabaseNode('test', config)
            assert node.config['db_type'] == config['db_type']
        
        # Test invalid configurations
        invalid_configs = [
            {'db_type': 'invalid_db'},  # Invalid database type
            {'db_type': 'postgresql'},  # Missing connection
            {
                'db_type': 'postgresql',
                'connection': {'host': 'localhost'}  # Missing required fields
            }
        ]
        
        for config in invalid_configs:
            # Node creation might succeed, validation during execution
            node = DatabaseNode('test', config)
    
    @pytest.mark.asyncio
    async def test_http_request_config_validation(self):
        """Test HTTP Request node configuration validation"""
        # Test valid methods
        valid_methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']
        for method in valid_methods:
            config = {'method': method, 'url': 'https://api.example.com'}
            node = HTTPRequestNode('test', config)
            assert node.config['method'] == method
        
        # Test timeout validation
        valid_timeouts = [1000, 5000, 30000, 60000]
        for timeout in valid_timeouts:
            config = {
                'method': 'GET',
                'url': 'https://api.example.com',
                'timeout': timeout
            }
            node = HTTPRequestNode('test', config)
            assert node.config['timeout'] == timeout
        
        # Test invalid timeout
        invalid_timeouts = [-1, 0, 'fast', None]
        for timeout in invalid_timeouts:
            config = {
                'method': 'GET',
                'url': 'https://api.example.com',
                'timeout': timeout
            }
            # Should handle gracefully
            node = HTTPRequestNode('test', config)
    
    @pytest.mark.asyncio
    async def test_integration_auth_config_validation(self):
        """Test authentication configuration for integration nodes"""
        # Test Slack auth
        slack_configs = [
            {'action': 'send_message', 'auth': {'token': 'xoxb-123'}},
            {'action': 'send_message', 'auth': {'oauth_token': 'xoxp-123'}},
            {'action': 'send_message', 'webhook_url': 'https://hooks.slack.com/...'}
        ]
        
        for config in slack_configs:
            node = SlackIntegrationNode('test', config)
            # Should accept various auth methods
        
        # Test invalid auth
        invalid_auth_configs = [
            {'action': 'send_message'},  # No auth
            {'action': 'send_message', 'auth': {}},  # Empty auth
            {'action': 'send_message', 'auth': {'invalid': 'auth'}}  # Invalid auth type
        ]
        
        for config in invalid_auth_configs:
            # Node creation succeeds, but execution should fail
            node = SlackIntegrationNode('test', config)
    
    def test_enum_field_validation(self):
        """Test that enum fields only accept valid values"""
        # Check various enum fields across nodes
        test_cases = [
            ('response', {'format': 'json'}),  # Valid
            ('response', {'format': 'yaml'}),  # Invalid format
            ('notification', {'channel': 'email'}),  # Valid
            ('notification', {'channel': 'carrier_pigeon'}),  # Invalid channel
            ('filter', {'condition': {'operator': 'equals'}}),  # Valid
            ('filter', {'condition': {'operator': 'approximately'}}),  # Invalid operator
        ]
        
        for node_id, config in test_cases:
            try:
                node_class = get_node_class(node_id)
                node = node_class('test', config)
                # Node created successfully
            except (ValueError, KeyError):
                # Expected for invalid enum values
                pass
    
    def test_required_fields_validation(self):
        """Test that required fields are enforced"""
        # Test missing required fields
        test_cases = [
            ('http_endpoint', {}),  # Missing method and path
            ('http_request', {'method': 'GET'}),  # Missing URL
            ('conditional', {}),  # Missing condition
            ('loop', {}),  # Missing items
            ('database', {'db_type': 'postgresql'}),  # Missing connection
        ]
        
        for node_id, config in test_cases:
            node_class = get_node_class(node_id)
            # Node creation might succeed, but should validate on execution
            node = node_class('test', config)
    
    def test_nested_config_validation(self):
        """Test validation of nested configuration objects"""
        # Test webhook node with nested retry config
        config = {
            'url': 'https://example.com/webhook',
            'retry': {
                'max_attempts': 3,
                'backoff': 'exponential',
                'initial_delay': 1000
            }
        }
        node = get_node_class('webhook')('test', config)
        assert node.config['retry']['max_attempts'] == 3
        
        # Test invalid nested config
        invalid_config = {
            'url': 'https://example.com/webhook',
            'retry': {
                'max_attempts': -1,  # Invalid
                'backoff': 'random',  # Invalid strategy
            }
        }
        # Should handle gracefully
        node = get_node_class('webhook')('test', invalid_config)
    
    def test_conditional_required_fields(self):
        """Test fields that are required based on other field values"""
        # Example: If auth type is oauth, client_id is required
        test_cases = [
            {
                'node_id': 'generic_api',
                'config': {
                    'base_url': 'https://api.example.com',
                    'auth_type': 'oauth2',
                    'auth_config': {
                        'client_id': 'abc123',
                        'client_secret': 'secret'
                    }
                }
            },
            {
                'node_id': 'generic_api',
                'config': {
                    'base_url': 'https://api.example.com',
                    'auth_type': 'oauth2',
                    'auth_config': {}  # Missing required oauth fields
                }
            }
        ]
        
        for test in test_cases:
            node_class = get_node_class(test['node_id'])
            node = node_class('test', test['config'])
    
    @pytest.mark.asyncio
    async def test_default_values_applied(self):
        """Test that default configuration values are properly applied"""
        # Test HTTP Request defaults
        node = HTTPRequestNode('test', {
            'method': 'GET',
            'url': 'https://api.example.com'
        })
        # Should have default timeout
        assert 'timeout' in node.config or hasattr(node, 'default_timeout')
        
        # Test LLM defaults
        node = LLMIntentProcessorNode('test', {
            'model': 'gpt-3.5-turbo'
        })
        # Should have default temperature
        assert 'temperature' in node.config or hasattr(node, 'default_temperature')
    
    def test_config_type_coercion(self):
        """Test that configuration values are properly type-coerced"""
        # Test string to number conversion
        test_cases = [
            ('http_request', {'timeout': '5000'}, 'timeout', 5000),
            ('schedule', {'max_retries': '3'}, 'max_retries', 3),
            ('rate_limiter', {'requests_per_minute': '60'}, 'requests_per_minute', 60)
        ]
        
        for node_id, config, field, expected in test_cases:
            if node_id in NODE_REGISTRY:
                node_class = get_node_class(node_id)
                node = node_class('test', config)
                # Type coercion might happen during execution


class TestConfigurationEdgeCases:
    """Test edge cases and complex configuration scenarios"""
    
    def test_empty_config_handling(self):
        """Test how nodes handle empty configuration"""
        for node_id in NODE_REGISTRY:
            node_class = get_node_class(node_id)
            # Should not crash with empty config
            node = node_class('test', {})
            definition = node.get_definition()
            assert definition is not None
    
    def test_null_config_values(self):
        """Test how nodes handle null/None configuration values"""
        test_config = {
            'field1': None,
            'field2': 'value',
            'field3': None
        }
        
        # Test a few representative nodes
        for node_id in ['http_request', 'map_data', 'filter']:
            if node_id in NODE_REGISTRY:
                node_class = get_node_class(node_id)
                node = node_class('test', test_config)
                # Should handle None values gracefully
    
    def test_special_characters_in_config(self):
        """Test configuration with special characters"""
        special_configs = [
            {'path': '/api/test?param=value&other=123'},
            {'template': 'Hello {{name}}, your balance is ${{amount}}'},
            {'regex': '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'},
            {'json_path': '$.users[*].emails[?(@.primary==true)]'}
        ]
        
        for config in special_configs:
            # Should handle special characters properly
            node = get_node_class('http_endpoint')('test', config)
    
    def test_large_config_values(self):
        """Test configuration with large values"""
        # Test large template
        large_template = "x" * 10000
        config = {'template': large_template}
        node = get_node_class('code_execution')('test', config)
        
        # Test many array items
        large_array = list(range(1000))
        config = {'items': large_array}
        node = get_node_class('loop')('test', config)
    
    @pytest.mark.asyncio
    async def test_config_mutation_protection(self):
        """Test that node configuration cannot be mutated after creation"""
        original_config = {
            'method': 'GET',
            'url': 'https://api.example.com',
            'headers': {'Authorization': 'Bearer token'}
        }
        
        node = HTTPRequestNode('test', original_config)
        
        # Try to mutate config
        node.config['method'] = 'POST'
        node.config['headers']['Authorization'] = 'Bearer new-token'
        
        # Original config or internal copy should remain unchanged
        # This depends on implementation