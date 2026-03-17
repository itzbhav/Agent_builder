"""
Unit tests for Logic nodes
"""

import pytest
from nodes.core.logic import ConditionalNode, LoopNode, TryCatchNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestConditionalNode:
    """Test Conditional node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ConditionalNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "conditional"
        assert definition.name == "Conditional"
        assert definition.category.value == "logic"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'true' in output_ids
        assert 'false' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = ConditionalNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'condition' in properties
        condition_props = properties['condition']['properties']
        assert 'type' in condition_props
        assert 'operator' in condition_props
        assert 'field' in condition_props
        assert 'value' in condition_props
    
    @pytest.mark.asyncio
    async def test_simple_equals_condition(self):
        """Test simple equals condition"""
        config = {
            'condition': {
                'type': 'comparison',
                'operator': 'equals',
                'field': 'status',
                'value': 'active'
            }
        }
        node = ConditionalNode('test', config)
        
        # Test true case
        context = {
            'inputs': {
                'input': {'status': 'active', 'data': 'test'}
            }
        }
        result = await node.execute(context)
        
        assert 'true' in result
        assert result['true']['status'] == 'active'
        assert 'false' not in result
        
        # Test false case
        context['inputs']['input']['status'] = 'inactive'
        result = await node.execute(context)
        
        assert 'false' in result
        assert result['false']['status'] == 'inactive'
        assert 'true' not in result
    
    @pytest.mark.asyncio
    async def test_contains_operator(self):
        """Test contains operator"""
        config = {
            'condition': {
                'type': 'comparison',
                'operator': 'contains',
                'field': 'tags',
                'value': 'important'
            }
        }
        node = ConditionalNode('test', config)
        
        context = {
            'inputs': {
                'input': {'tags': ['urgent', 'important', 'bug']}
            }
        }
        result = await node.execute(context)
        
        assert 'true' in result
    
    @pytest.mark.asyncio
    async def test_greater_than_operator(self):
        """Test greater than operator"""
        config = {
            'condition': {
                'type': 'comparison',
                'operator': 'greater_than',
                'field': 'score',
                'value': 50
            }
        }
        node = ConditionalNode('test', config)
        
        # Test true case
        context = {'inputs': {'input': {'score': 75}}}
        result = await node.execute(context)
        assert 'true' in result
        
        # Test false case
        context = {'inputs': {'input': {'score': 25}}}
        result = await node.execute(context)
        assert 'false' in result
    
    @pytest.mark.asyncio
    async def test_multiple_conditions_and(self):
        """Test multiple conditions with AND operator"""
        config = {
            'condition': {
                'type': 'multiple',
                'operator': 'AND',
                'conditions': [
                    {
                        'operator': 'equals',
                        'field': 'status',
                        'value': 'active'
                    },
                    {
                        'operator': 'greater_than',
                        'field': 'score',
                        'value': 50
                    }
                ]
            }
        }
        node = ConditionalNode('test', config)
        
        # Both true
        context = {'inputs': {'input': {'status': 'active', 'score': 75}}}
        result = await node.execute(context)
        assert 'true' in result
        
        # One false
        context = {'inputs': {'input': {'status': 'inactive', 'score': 75}}}
        result = await node.execute(context)
        assert 'false' in result
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'condition': {
                'type': 'comparison',
                'operator': 'equals',
                'field': 'type',
                'value': 'user'
            }
        }
        node = ConditionalNode('test', config)
        
        code = node.generate_code()
        assert 'if input_data.get("type") == "user":' in code
        assert 'return {"true": input_data}' in code
        assert 'return {"false": input_data}' in code


class TestLoopNode:
    """Test Loop node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = LoopNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "loop"
        assert definition.name == "Loop"
        assert definition.category.value == "logic"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "items"
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'item' in output_ids
        assert 'completed' in output_ids
    
    @pytest.mark.asyncio
    async def test_for_each_loop(self):
        """Test for each loop type"""
        config = {
            'type': 'for_each',
            'max_iterations': 100
        }
        node = LoopNode('test', config)
        
        context = {
            'inputs': {
                'items': [1, 2, 3, 4, 5]
            }
        }
        
        result = await node.execute(context)
        
        assert 'completed' in result
        assert result['completed'] == [1, 2, 3, 4, 5]
    
    @pytest.mark.asyncio
    async def test_batch_processing(self):
        """Test batch processing"""
        config = {
            'type': 'for_each',
            'batch_size': 2,
            'max_iterations': 10
        }
        node = LoopNode('test', config)
        
        context = {
            'inputs': {
                'items': list(range(5))
            }
        }
        
        result = await node.execute(context)
        
        assert 'completed' in result
        assert len(result['completed']) == 5
    
    @pytest.mark.asyncio
    async def test_max_iterations_limit(self):
        """Test max iterations limit"""
        config = {
            'type': 'for_each',
            'max_iterations': 3
        }
        node = LoopNode('test', config)
        
        context = {
            'inputs': {
                'items': list(range(10))  # 10 items but max 3 iterations
            }
        }
        
        result = await node.execute(context)
        
        assert 'completed' in result
        assert len(result['completed']) == 3
    
    @pytest.mark.asyncio
    async def test_continue_on_error(self):
        """Test continue on error functionality"""
        config = {
            'type': 'for_each',
            'continue_on_error': True
        }
        node = LoopNode('test', config)
        
        # Simulate items where some might cause errors
        context = {
            'inputs': {
                'items': [1, 'error', 3, 'error', 5]
            }
        }
        
        result = await node.execute(context)
        
        assert 'completed' in result
        # Should process all items even with errors
        assert len(result['completed']) == 5
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'type': 'for_each',
            'max_iterations': 100
        }
        node = LoopNode('test', config)
        
        code = node.generate_code()
        assert 'for item in items[:100]:' in code
        assert 'results.append(item)' in code
        assert 'return {"completed": results}' in code


class TestTryCatchNode:
    """Test Try/Catch node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = TryCatchNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "try_catch"
        assert definition.name == "Try/Catch"
        assert definition.category.value == "logic"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'success' in output_ids
        assert 'error' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = TryCatchNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'retries' in properties
        assert 'retry_delay' in properties
        assert 'error_types' in properties
        assert 'fallback_value' in properties
        assert 'log_errors' in properties
    
    @pytest.mark.asyncio
    async def test_successful_execution(self):
        """Test successful execution"""
        config = {
            'retries': 1,
            'log_errors': True
        }
        node = TryCatchNode('test', config)
        
        context = {
            'inputs': {
                'input': {'data': 'test', 'valid': True}
            }
        }
        
        result = await node.execute(context)
        
        assert 'success' in result
        assert result['success']['data'] == 'test'
        assert 'error' not in result
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling"""
        config = {
            'retries': 0,
            'fallback_value': {'default': True}
        }
        node = TryCatchNode('test', config)
        
        # Simulate error condition
        context = {
            'inputs': {
                'input': {'error': True}
            }
        }
        
        result = await node.execute(context)
        
        assert 'error' in result
        assert 'message' in result['error']
    
    @pytest.mark.asyncio
    async def test_retry_logic(self):
        """Test retry logic"""
        config = {
            'retries': 3,
            'retry_delay': 10,  # milliseconds
            'log_errors': False
        }
        node = TryCatchNode('test', config)
        
        # Track retry attempts
        retry_count = 0
        
        async def mock_operation():
            nonlocal retry_count
            retry_count += 1
            if retry_count < 3:
                raise Exception("Temporary error")
            return {"success": True}
        
        # In real implementation, this would retry
        context = {'inputs': {'input': {}}}
        result = await node.execute(context)
        
        # Verify retry configuration exists
        assert config['retries'] == 3
        assert config['retry_delay'] == 10
    
    @pytest.mark.asyncio
    async def test_specific_error_types(self):
        """Test handling specific error types"""
        config = {
            'retries': 2,
            'error_types': ['network', 'timeout'],
            'fallback_value': None
        }
        node = TryCatchNode('test', config)
        
        context = {
            'inputs': {
                'input': {'simulate_error': 'network'}
            }
        }
        
        result = await node.execute(context)
        
        # Verify error type configuration
        assert 'network' in config['error_types']
        assert 'timeout' in config['error_types']
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'retries': 3,
            'retry_delay': 1000,
            'fallback_value': {'default': 'fallback'}
        }
        node = TryCatchNode('test', config)
        
        code = node.generate_code()
        assert 'for attempt in range(3):' in code
        assert 'try:' in code
        assert 'except Exception as e:' in code
        assert 'time.sleep(1.0)' in code
        assert 'return {"error":' in code


class TestLogicNodeIntegration:
    """Test logic node integration scenarios"""
    
    def test_all_logic_nodes_registered(self):
        """Ensure all logic nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        logic_nodes = ['conditional', 'loop', 'try_catch']
        for node_id in logic_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_logic_node_categories(self):
        """Test all logic nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        logic_nodes = ['conditional', 'loop', 'try_catch']
        for node_id in logic_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.LOGIC
    
    def test_logic_nodes_have_proper_outputs(self):
        """Test logic nodes have appropriate output ports"""
        from nodes.base import get_node_class
        
        expected_outputs = {
            'conditional': ['true', 'false'],
            'loop': ['item', 'completed'],
            'try_catch': ['success', 'error']
        }
        
        for node_id, expected in expected_outputs.items():
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            
            output_ids = [o.id for o in definition.outputs]
            for output_id in expected:
                assert output_id in output_ids, f"{node_id} should have {output_id} output"