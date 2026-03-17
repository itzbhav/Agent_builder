"""
Unit tests for Action nodes
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from nodes.core.http import HTTPRequestNode
from nodes.automation.code_execution import CodeExecutionNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestHTTPRequestNode:
    """Test HTTP Request node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = HTTPRequestNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "http_request"
        assert definition.name == "HTTP Request"
        assert definition.category.value == "action"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "trigger"
        assert definition.inputs[0].required is True
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'response' in output_ids
        assert 'error' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = HTTPRequestNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        assert schema['type'] == 'object'
        assert 'url' in schema['properties']
        assert 'method' in schema['properties']
        assert 'headers' in schema['properties']
        assert 'body' in schema['properties']
        assert 'auth' in schema['properties']
        
        # Check method enum
        methods = schema['properties']['method']['enum']
        assert set(methods) == {'GET', 'POST', 'PUT', 'DELETE', 'PATCH'}
    
    @pytest.mark.asyncio
    async def test_execute_get_request(self, mock_http_response):
        """Test GET request execution"""
        config = {
            'url': 'https://api.example.com/users',
            'method': 'GET',
            'headers': {'Accept': 'application/json'}
        }
        node = HTTPRequestNode('test', config)
        
        mock_response = mock_http_response(200, {'users': [{'id': 1, 'name': 'Test'}]})
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.request = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'response' in result
            assert result['response']['status'] == 200
            assert result['response']['data']['users'][0]['name'] == 'Test'
    
    @pytest.mark.asyncio
    async def test_execute_post_with_body(self, mock_http_response):
        """Test POST request with body"""
        config = {
            'url': 'https://api.example.com/users',
            'method': 'POST',
            'headers': {'Content-Type': 'application/json'},
            'body': {'name': 'New User', 'email': 'user@example.com'}
        }
        node = HTTPRequestNode('test', config)
        
        mock_response = mock_http_response(201, {'id': 123, 'name': 'New User'})
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.request = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'response' in result
            assert result['response']['status'] == 201
    
    @pytest.mark.asyncio
    async def test_variable_substitution(self, mock_http_response):
        """Test variable substitution in URL and headers"""
        config = {
            'url': 'https://api.example.com/users/{{user_id}}',
            'method': 'GET',
            'headers': {
                'Authorization': 'Bearer {{token}}'
            }
        }
        node = HTTPRequestNode('test', config)
        
        mock_response = mock_http_response(200, {'id': 42})
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_request = AsyncMock(return_value=mock_response)
            mock_session.return_value.__aenter__.return_value.request = mock_request
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {
                'inputs': {
                    'trigger': {
                        'user_id': '42',
                        'token': 'secret123'
                    }
                }
            }
            result = await node.execute(context)
            
            # Verify URL substitution
            call_args = mock_request.call_args
            assert call_args[0][1] == 'https://api.example.com/users/42'
            
            # Verify header substitution
            headers = call_args[1]['headers']
            assert headers['Authorization'] == 'Bearer secret123'
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling for failed requests"""
        config = {
            'url': 'https://api.example.com/error',
            'method': 'GET'
        }
        node = HTTPRequestNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.request.side_effect = Exception("Connection error")
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'error' in result
            assert result['error']['status'] == 0
            assert 'Connection error' in result['error']['message']
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'url': 'https://api.example.com/data',
            'method': 'POST',
            'headers': {'X-API-Key': '{{api_key}}'}
        }
        node = HTTPRequestNode('test', config)
        
        code = node.generate_code()
        assert 'HTTPIntegration' in code
        assert 'https://api.example.com' in code
        assert 'POST' in code
        assert 'X-API-Key' in code


class TestCodeExecutionNode:
    """Test Code Execution node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = CodeExecutionNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "code_execution"
        assert definition.name == "Code Execution"
        assert definition.category.value == "action"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'output' in output_ids
        assert 'error' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = CodeExecutionNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'language' in properties
        assert properties['language']['enum'] == ['python', 'javascript']
        assert 'code' in properties
        assert 'timeout' in properties
        assert 'sandbox' in properties
    
    @pytest.mark.asyncio
    async def test_execute_python_code(self):
        """Test Python code execution"""
        config = {
            'language': 'python',
            'code': '''
result = input_data.get('value', 0) * 2
return {"doubled": result}
'''
        }
        node = CodeExecutionNode('test', config)
        
        context = {
            'inputs': {
                'input': {'value': 21}
            }
        }
        
        # Mock exec to avoid actual code execution in tests
        with patch('builtins.exec') as mock_exec:
            # Simulate the code execution
            def exec_side_effect(code, globals_dict):
                globals_dict['result'] = {"doubled": 42}
            
            mock_exec.side_effect = exec_side_effect
            
            result = await node.execute(context)
            
            assert 'output' in result
            assert result['output']['doubled'] == 42
    
    @pytest.mark.asyncio
    async def test_execute_with_imports(self):
        """Test code execution with imports"""
        config = {
            'language': 'python',
            'code': '''
import json
data = {"test": True}
return json.dumps(data)
''',
            'imports': ['json']
        }
        node = CodeExecutionNode('test', config)
        
        context = {'inputs': {'input': {}}}
        
        with patch('builtins.exec') as mock_exec:
            def exec_side_effect(code, globals_dict):
                import json
                globals_dict['result'] = json.dumps({"test": True})
            
            mock_exec.side_effect = exec_side_effect
            
            result = await node.execute(context)
            
            assert 'output' in result
            assert result['output'] == '{"test": true}'
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling in code execution"""
        config = {
            'language': 'python',
            'code': 'raise ValueError("Test error")'
        }
        node = CodeExecutionNode('test', config)
        
        context = {'inputs': {'input': {}}}
        
        result = await node.execute(context)
        
        assert 'error' in result
        assert 'Test error' in result['error']['message']
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self):
        """Test timeout handling"""
        config = {
            'language': 'python',
            'code': '''
import time
time.sleep(10)
return "Should timeout"
''',
            'timeout': 100  # 100ms timeout
        }
        node = CodeExecutionNode('test', config)
        
        context = {'inputs': {'input': {}}}
        
        # In real implementation, this would timeout
        # For testing, we'll mock the timeout behavior
        with patch('asyncio.wait_for', side_effect=TimeoutError()):
            result = await node.execute(context)
            
            assert 'error' in result
            assert 'timeout' in result['error']['message'].lower()
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'language': 'python',
            'code': 'return input_data["value"] * 2'
        }
        node = CodeExecutionNode('test', config)
        
        code = node.generate_code()
        assert 'def test(input_data, context):' in code
        assert 'return input_data["value"] * 2' in code
    
    def test_sandbox_config(self):
        """Test sandbox configuration"""
        config = {
            'language': 'python',
            'code': 'return "test"',
            'sandbox': True
        }
        node = CodeExecutionNode('test', config)
        definition = node.get_definition()
        
        # Verify sandbox option exists in schema
        assert 'sandbox' in definition.config.schema['properties']
        assert definition.config.schema['properties']['sandbox']['type'] == 'boolean'


class TestActionNodeIntegration:
    """Test action node integration scenarios"""
    
    def test_all_action_nodes_registered(self):
        """Ensure all action nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        action_nodes = ['http_request', 'code_execution']
        for node_id in action_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_action_node_categories(self):
        """Test all action nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        action_nodes = ['http_request', 'code_execution']
        for node_id in action_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.ACTION
    
    @pytest.mark.asyncio
    async def test_action_nodes_have_error_output(self):
        """Test all action nodes have error output for proper error handling"""
        from nodes.base import get_node_class
        
        action_nodes = ['http_request', 'code_execution']
        for node_id in action_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            
            output_ids = [o.id for o in definition.outputs]
            assert 'error' in output_ids, f"{node_id} should have error output"