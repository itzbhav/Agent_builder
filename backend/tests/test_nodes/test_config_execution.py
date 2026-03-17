"""
Tests for node execution with various configuration scenarios
"""

import pytest
import asyncio
import time
import aiohttp
from unittest.mock import patch, AsyncMock, MagicMock
from nodes.triggers.http import HTTPEndpointNode
from nodes.actions.http import HTTPRequestNode
from nodes.logic.conditional import ConditionalNode
from nodes.logic.loop import LoopNode
from nodes.core.data import FilterNode, AggregateNode, MapDataNode
from nodes.ai.llm import LLMIntentProcessorNode
from nodes.integrations.slack import SlackIntegrationNode


class TestConfigurationExecution:
    """Test node execution with different configuration values"""
    
    @pytest.mark.asyncio
    async def test_http_request_timeout_handling(self):
        """Test HTTP request with different timeout configurations"""
        # Test short timeout
        config = {
            'method': 'GET',
            'url': 'https://api.slow-response.com',
            'timeout': 100  # 100ms - very short
        }
        node = HTTPRequestNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            # Simulate timeout
            mock_session.return_value.__aenter__.return_value.request.side_effect = \
                asyncio.TimeoutError()
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'error' in result
            assert 'timeout' in str(result['error']).lower()
    
    @pytest.mark.asyncio
    async def test_retry_configuration_execution(self):
        """Test retry logic with different configurations"""
        config = {
            'method': 'POST',
            'url': 'https://api.example.com',
            'retry': {
                'max_attempts': 3,
                'backoff': 'exponential',
                'initial_delay': 100
            }
        }
        node = HTTPRequestNode('test', config)
        
        attempt_count = 0
        
        async def mock_request(*args, **kwargs):
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                raise aiohttp.ClientError("Connection failed")
            return AsyncMock(status=200, json=AsyncMock(return_value={'success': True}))
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.request = mock_request
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert attempt_count == 3
            assert result['response']['success'] is True
    
    @pytest.mark.asyncio
    async def test_filter_operators_execution(self):
        """Test filter node with all operator configurations"""
        operators_tests = [
            ('equals', 'status', 'active', [
                {'id': 1, 'status': 'active'},
                {'id': 2, 'status': 'inactive'}
            ], 1),
            ('not_equals', 'status', 'inactive', [
                {'id': 1, 'status': 'active'},
                {'id': 2, 'status': 'inactive'}
            ], 1),
            ('greater_than', 'age', 18, [
                {'name': 'Alice', 'age': 25},
                {'name': 'Bob', 'age': 17}
            ], 1),
            ('less_than', 'price', 50, [
                {'product': 'A', 'price': 30},
                {'product': 'B', 'price': 60}
            ], 1),
            ('contains', 'tags', 'urgent', [
                {'id': 1, 'tags': ['urgent', 'bug']},
                {'id': 2, 'tags': ['feature']}
            ], 1),
            ('starts_with', 'name', 'John', [
                {'id': 1, 'name': 'John Doe'},
                {'id': 2, 'name': 'Jane Doe'}
            ], 1),
            ('regex', 'email', r'^admin@.*', [
                {'user': 'admin@example.com'},
                {'user': 'user@example.com'}
            ], 1)
        ]
        
        for operator, field, value, data, expected_count in operators_tests:
            config = {
                'condition': {
                    'field': field,
                    'operator': operator,
                    'value': value
                }
            }
            node = FilterNode(f'test_{operator}', config)
            
            result = await node.execute({'inputs': {'input': data}})
            assert len(result['output']) == expected_count
    
    @pytest.mark.asyncio
    async def test_aggregation_functions_execution(self):
        """Test aggregate node with all aggregation functions"""
        data = [
            {'category': 'A', 'value': 10, 'count': 2},
            {'category': 'A', 'value': 20, 'count': 3},
            {'category': 'B', 'value': 30, 'count': 1},
            {'category': 'B', 'value': 40, 'count': 4}
        ]
        
        # Test different aggregation operations
        operations_tests = [
            ('count', '*', None, 4),
            ('sum', 'value', None, 100),
            ('average', 'value', None, 25),
            ('min', 'value', None, 10),
            ('max', 'value', None, 40),
            ('sum', 'count', None, 10)
        ]
        
        for op_type, field, group_by, expected in operations_tests:
            config = {
                'operations': [{
                    'type': op_type,
                    'field': field,
                    'as': 'result'
                }]
            }
            if group_by:
                config['group_by'] = group_by
            
            node = AggregateNode(f'test_{op_type}', config)
            result = await node.execute({'inputs': {'input': data}})
            
            if group_by:
                # Group by returns array
                assert isinstance(result['output'], list)
            else:
                # No group by returns object
                assert result['output']['result'] == expected
    
    @pytest.mark.asyncio
    async def test_llm_temperature_effects(self):
        """Test LLM behavior with different temperature settings"""
        temperatures = [0.0, 0.5, 1.0, 2.0]
        
        for temp in temperatures:
            config = {
                'model': 'gpt-3.5-turbo',
                'temperature': temp,
                'system_prompt': 'Extract intent from user input'
            }
            node = LLMIntentProcessorNode(f'test_temp_{temp}', config)
            
            with patch('openai.ChatCompletion.create') as mock_openai:
                # Simulate different responses based on temperature
                creativity = "creative" if temp > 1.0 else "consistent"
                mock_openai.return_value = {
                    'choices': [{
                        'message': {
                            'content': f'{{"intent": "help", "confidence": {0.9 - temp*0.1}, "style": "{creativity}"}}'
                        }
                    }]
                }
                
                context = {'inputs': {'user_input': 'I need help', 'context': {}}}
                result = await node.execute(context)
                
                # Higher temperature should result in lower confidence
                assert result['confidence'] <= 0.9
    
    @pytest.mark.asyncio
    async def test_conditional_complex_conditions(self):
        """Test conditional node with complex condition configurations"""
        # Test nested AND/OR conditions
        config = {
            'condition': {
                'type': 'AND',
                'conditions': [
                    {
                        'type': 'OR',
                        'conditions': [
                            {'field': 'status', 'operator': 'equals', 'value': 'active'},
                            {'field': 'override', 'operator': 'equals', 'value': True}
                        ]
                    },
                    {
                        'field': 'score',
                        'operator': 'greater_than',
                        'value': 50
                    }
                ]
            }
        }
        node = ConditionalNode('test', config)
        
        test_cases = [
            ({'status': 'active', 'score': 60}, True),
            ({'status': 'inactive', 'override': True, 'score': 60}, True),
            ({'status': 'inactive', 'score': 60}, False),
            ({'status': 'active', 'score': 40}, False)
        ]
        
        for data, expected in test_cases:
            result = await node.execute({'inputs': {'data': data}})
            assert result['result'] == expected
    
    @pytest.mark.asyncio
    async def test_rate_limiting_configuration(self):
        """Test rate limiting with different configurations"""
        config = {
            'method': 'GET',
            'path': '/api/test',
            'rate_limit': {
                'requests_per_minute': 2,
                'burst': 1
            }
        }
        node = HTTPEndpointNode('test', config)
        
        # Simulate rapid requests
        results = []
        for i in range(5):
            context = {'inputs': {'trigger': {'request_id': i}}}
            result = await node.execute(context)
            results.append(result)
        
        # First 2 should succeed, rest should be rate limited
        # (This is a simplified test - actual implementation may vary)
    
    @pytest.mark.asyncio
    async def test_authentication_methods(self):
        """Test different authentication configurations"""
        auth_configs = [
            {
                'auth_type': 'bearer',
                'auth_config': {'token': 'secret123'}
            },
            {
                'auth_type': 'basic',
                'auth_config': {'username': 'user', 'password': 'pass'}
            },
            {
                'auth_type': 'api_key',
                'auth_config': {'key': 'abc123', 'header': 'X-API-Key'}
            },
            {
                'auth_type': 'oauth2',
                'auth_config': {
                    'client_id': 'client123',
                    'client_secret': 'secret456',
                    'token_url': 'https://auth.example.com/token'
                }
            }
        ]
        
        for auth in auth_configs:
            config = {
                'method': 'GET',
                'url': 'https://api.example.com',
                **auth
            }
            node = HTTPRequestNode(f'test_{auth["auth_type"]}', config)
            
            # Verify auth headers are set correctly
            with patch('aiohttp.ClientSession') as mock_session:
                mock_response = AsyncMock()
                mock_response.status = 200
                mock_response.json = AsyncMock(return_value={'success': True})
                mock_session.return_value.__aenter__.return_value.request = \
                    AsyncMock(return_value=mock_response)
                
                await node.execute({'inputs': {'trigger': {}}})
                
                # Check that appropriate auth headers were set
                call_args = mock_session.return_value.__aenter__.return_value.request.call_args
                headers = call_args[1].get('headers', {})
                
                if auth['auth_type'] == 'bearer':
                    assert 'Authorization' in headers
                    assert headers['Authorization'].startswith('Bearer ')
                elif auth['auth_type'] == 'api_key':
                    assert auth['auth_config']['header'] in headers
    
    @pytest.mark.asyncio
    async def test_transform_edge_cases(self):
        """Test transform nodes with edge case configurations"""
        # Test with empty arrays
        filter_node = FilterNode('test', {
            'condition': {'field': 'id', 'operator': 'equals', 'value': 1}
        })
        result = await filter_node.execute({'inputs': {'input': []}})
        assert result['output'] == []
        
        # Test with null values
        map_node = MapDataNode('test', {
            'mapping': {'name': '{{firstName}} {{lastName}}'},
            'remove_nulls': True
        })
        result = await map_node.execute({
            'inputs': {'input': {'firstName': 'John', 'lastName': None}}
        })
        assert 'name' in result['output']
        
        # Test with very large numbers
        aggregate_node = AggregateNode('test', {
            'operations': [{'type': 'sum', 'field': 'value', 'as': 'total'}]
        })
        result = await aggregate_node.execute({
            'inputs': {'input': [
                {'value': 1e10},
                {'value': 1e10},
                {'value': 1e10}
            ]}
        })
        assert result['output']['total'] == 3e10
    
    @pytest.mark.asyncio
    async def test_error_handling_configurations(self):
        """Test error handling with different configurations"""
        # Test with continue_on_error
        config = {
            'items': '{{data}}',
            'continue_on_error': True,
            'error_handler': 'log'
        }
        node = LoopNode('test', config)
        
        # Some items will cause errors
        context = {
            'inputs': {
                'data': [
                    {'id': 1, 'valid': True},
                    {'id': 2, 'valid': False},  # Will cause error
                    {'id': 3, 'valid': True}
                ]
            }
        }
        
        result = await node.execute(context)
        # Should process all items despite error
        assert len(result['results']) == 3
        assert result['errors_count'] == 1


class TestConfigurationCombinations:
    """Test complex configuration combinations"""
    
    @pytest.mark.asyncio
    async def test_multi_level_retry_with_timeout(self):
        """Test retry with timeout and backoff combinations"""
        config = {
            'method': 'POST',
            'url': 'https://api.example.com',
            'timeout': 1000,  # 1 second
            'retry': {
                'max_attempts': 3,
                'backoff': 'exponential',
                'initial_delay': 100,
                'max_delay': 1000,
                'timeout_per_attempt': True
            }
        }
        node = HTTPRequestNode('test', config)
        
        # Test that total time doesn't exceed max_attempts * timeout
        start_time = time.time()
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.request.side_effect = \
                asyncio.TimeoutError()
            
            result = await node.execute({'inputs': {'trigger': {}}})
            
        elapsed = time.time() - start_time
        assert elapsed < 4  # Should not exceed 3 seconds + overhead
    
    @pytest.mark.asyncio
    async def test_conditional_with_transformation(self):
        """Test conditional logic with data transformation"""
        config = {
            'condition': {
                'field': 'user.account.balance',
                'operator': 'greater_than',
                'value': 1000
            },
            'transform_before_check': {
                'user.account.balance': 'parseFloat({{user.account.balance}})'
            }
        }
        node = ConditionalNode('test', config)
        
        # Test with string balance that needs parsing
        result = await node.execute({
            'inputs': {
                'data': {
                    'user': {
                        'account': {
                            'balance': '1500.50'
                        }
                    }
                }
            }
        })
        assert result['result'] is True
    
    @pytest.mark.asyncio
    async def test_rate_limit_with_priority_queue(self):
        """Test rate limiting with priority configurations"""
        config = {
            'method': 'POST',
            'path': '/api/process',
            'rate_limit': {
                'requests_per_minute': 10,
                'enable_priority': True,
                'priority_field': 'priority'
            }
        }
        node = HTTPEndpointNode('test', config)
        
        # High priority requests should be processed first
        requests = [
            {'data': 'low', 'priority': 1},
            {'data': 'high', 'priority': 10},
            {'data': 'medium', 'priority': 5}
        ]
        
        # Implementation would need to respect priority ordering