"""
Unit tests for Transform nodes
"""

import pytest
from nodes.core.data import MapDataNode, FilterNode, AggregateNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestMapDataNode:
    """Test Map Data node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = MapDataNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "map_data"
        assert definition.name == "Map Data"
        assert definition.category.value == "transform"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "output"
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = MapDataNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'mapping' in properties
        assert properties['mapping']['type'] == 'object'
        assert 'defaults' in properties
        assert 'remove_nulls' in properties
    
    @pytest.mark.asyncio
    async def test_simple_mapping(self):
        """Test simple field mapping"""
        config = {
            'mapping': {
                'userId': '{{id}}',
                'userName': '{{name}}',
                'userEmail': '{{email}}'
            }
        }
        node = MapDataNode('test', config)
        
        context = {
            'inputs': {
                'input': {
                    'id': 123,
                    'name': 'John Doe',
                    'email': 'john@example.com',
                    'extra': 'ignored'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert 'output' in result
        assert result['output']['userId'] == 123
        assert result['output']['userName'] == 'John Doe'
        assert result['output']['userEmail'] == 'john@example.com'
        assert 'extra' not in result['output']
    
    @pytest.mark.asyncio
    async def test_nested_field_mapping(self):
        """Test nested field access"""
        config = {
            'mapping': {
                'email': '{{user.contact.email}}',
                'city': '{{user.address.city}}',
                'fullName': '{{user.firstName}} {{user.lastName}}'
            }
        }
        node = MapDataNode('test', config)
        
        context = {
            'inputs': {
                'input': {
                    'user': {
                        'firstName': 'Jane',
                        'lastName': 'Smith',
                        'contact': {
                            'email': 'jane@example.com'
                        },
                        'address': {
                            'city': 'New York'
                        }
                    }
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['email'] == 'jane@example.com'
        assert result['output']['city'] == 'New York'
        assert result['output']['fullName'] == 'Jane Smith'
    
    @pytest.mark.asyncio
    async def test_array_mapping(self):
        """Test mapping arrays"""
        config = {
            'mapping': {
                'items': '{{products}}',
                'count': '{{products.length}}',
                'firstItem': '{{products[0].name}}'
            }
        }
        node = MapDataNode('test', config)
        
        context = {
            'inputs': {
                'input': {
                    'products': [
                        {'name': 'Product A', 'price': 10},
                        {'name': 'Product B', 'price': 20}
                    ]
                }
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['output']['items']) == 2
        assert result['output']['count'] == 2
        assert result['output']['firstItem'] == 'Product A'
    
    @pytest.mark.asyncio
    async def test_defaults_and_null_removal(self):
        """Test default values and null removal"""
        config = {
            'mapping': {
                'name': '{{name}}',
                'status': '{{status}}',
                'optional': '{{optional}}'
            },
            'defaults': {
                'status': 'active',
                'country': 'USA'
            },
            'remove_nulls': True
        }
        node = MapDataNode('test', config)
        
        context = {
            'inputs': {
                'input': {
                    'name': 'Test User',
                    'optional': None
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['name'] == 'Test User'
        assert result['output']['status'] == 'active'  # Default applied
        assert result['output']['country'] == 'USA'    # Default added
        assert 'optional' not in result['output']       # Null removed
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'mapping': {
                'id': '{{userId}}',
                'name': '{{userName}}'
            }
        }
        node = MapDataNode('test', config)
        
        code = node.generate_code()
        assert 'def test(input_data, context):' in code
        assert 'mapping =' in code
        assert '"id": "{{userId}}"' in code
        assert 'apply_mapping' in code


class TestFilterNode:
    """Test Filter node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = FilterNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "filter"
        assert definition.name == "Filter"
        assert definition.category.value == "transform"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "output"
    
    @pytest.mark.asyncio
    async def test_simple_filter(self):
        """Test simple array filtering"""
        config = {
            'condition': {
                'field': 'status',
                'operator': 'equals',
                'value': 'active'
            }
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'name': 'User 1', 'status': 'active'},
                    {'id': 2, 'name': 'User 2', 'status': 'inactive'},
                    {'id': 3, 'name': 'User 3', 'status': 'active'}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert 'output' in result
        assert len(result['output']) == 2
        assert all(item['status'] == 'active' for item in result['output'])
    
    @pytest.mark.asyncio
    async def test_greater_than_filter(self):
        """Test filtering with greater than operator"""
        config = {
            'condition': {
                'field': 'age',
                'operator': 'greater_than',
                'value': 18
            }
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'name': 'Alice', 'age': 25},
                    {'name': 'Bob', 'age': 17},
                    {'name': 'Charlie', 'age': 30}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['output']) == 2
        assert result['output'][0]['name'] == 'Alice'
        assert result['output'][1]['name'] == 'Charlie'
    
    @pytest.mark.asyncio
    async def test_contains_filter(self):
        """Test filtering with contains operator"""
        config = {
            'condition': {
                'field': 'tags',
                'operator': 'contains',
                'value': 'important'
            }
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'tags': ['urgent', 'important']},
                    {'id': 2, 'tags': ['low-priority']},
                    {'id': 3, 'tags': ['important', 'feature']}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['output']) == 2
        assert result['output'][0]['id'] == 1
        assert result['output'][1]['id'] == 3
    
    @pytest.mark.asyncio
    async def test_multiple_conditions(self):
        """Test filtering with multiple conditions"""
        config = {
            'multiple': {
                'operator': 'AND',
                'conditions': [
                    {
                        'field': 'status',
                        'operator': 'equals',
                        'value': 'active'
                    },
                    {
                        'field': 'score',
                        'operator': 'greater_than',
                        'value': 50
                    }
                ]
            }
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'status': 'active', 'score': 75},
                    {'id': 2, 'status': 'active', 'score': 25},
                    {'id': 3, 'status': 'inactive', 'score': 90},
                    {'id': 4, 'status': 'active', 'score': 60}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['output']) == 2
        assert result['output'][0]['id'] == 1
        assert result['output'][1]['id'] == 4
    
    @pytest.mark.asyncio
    async def test_limit_results(self):
        """Test limiting filter results"""
        config = {
            'condition': {
                'field': 'type',
                'operator': 'equals',
                'value': 'user'
            },
            'limit': 2
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'type': 'user'},
                    {'id': 2, 'type': 'user'},
                    {'id': 3, 'type': 'user'},
                    {'id': 4, 'type': 'admin'}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['output']) == 2  # Limited to 2
    
    @pytest.mark.asyncio
    async def test_non_array_input(self):
        """Test handling of non-array input"""
        config = {
            'condition': {
                'field': 'active',
                'operator': 'equals',
                'value': True
            }
        }
        node = FilterNode('test', config)
        
        context = {
            'inputs': {
                'input': {'id': 1, 'active': True}  # Single object, not array
            }
        }
        
        result = await node.execute(context)
        
        # Should return empty array for non-array input
        assert 'output' in result
        assert isinstance(result['output'], list)
        assert len(result['output']) == 0


class TestAggregateNode:
    """Test Aggregate node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = AggregateNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "aggregate"
        assert definition.name == "Aggregate"
        assert definition.category.value == "transform"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "input"
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "output"
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = AggregateNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'operations' in properties
        assert properties['operations']['type'] == 'array'
        assert 'group_by' in properties
        
        # Check operation schema
        operation_schema = properties['operations']['items']['properties']
        assert 'type' in operation_schema
        assert 'field' in operation_schema
        assert 'as' in operation_schema
    
    @pytest.mark.asyncio
    async def test_count_aggregation(self):
        """Test count aggregation"""
        config = {
            'operations': [
                {
                    'type': 'count',
                    'field': '*',
                    'as': 'total_count'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'type': 'user'},
                    {'id': 2, 'type': 'admin'},
                    {'id': 3, 'type': 'user'}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['total_count'] == 3
    
    @pytest.mark.asyncio
    async def test_sum_aggregation(self):
        """Test sum aggregation"""
        config = {
            'operations': [
                {
                    'type': 'sum',
                    'field': 'amount',
                    'as': 'total_amount'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'order': 1, 'amount': 100},
                    {'order': 2, 'amount': 250},
                    {'order': 3, 'amount': 150}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['total_amount'] == 500
    
    @pytest.mark.asyncio
    async def test_average_aggregation(self):
        """Test average aggregation"""
        config = {
            'operations': [
                {
                    'type': 'average',
                    'field': 'score',
                    'as': 'avg_score'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'id': 1, 'score': 80},
                    {'id': 2, 'score': 90},
                    {'id': 3, 'score': 100}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['avg_score'] == 90
    
    @pytest.mark.asyncio
    async def test_min_max_aggregation(self):
        """Test min and max aggregation"""
        config = {
            'operations': [
                {
                    'type': 'min',
                    'field': 'price',
                    'as': 'min_price'
                },
                {
                    'type': 'max',
                    'field': 'price',
                    'as': 'max_price'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'product': 'A', 'price': 10.99},
                    {'product': 'B', 'price': 25.50},
                    {'product': 'C', 'price': 5.99}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['min_price'] == 5.99
        assert result['output']['max_price'] == 25.50
    
    @pytest.mark.asyncio
    async def test_group_by_aggregation(self):
        """Test aggregation with group by"""
        config = {
            'operations': [
                {
                    'type': 'count',
                    'field': '*',
                    'as': 'count'
                },
                {
                    'type': 'sum',
                    'field': 'amount',
                    'as': 'total'
                }
            ],
            'group_by': ['category']
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'category': 'A', 'amount': 100},
                    {'category': 'B', 'amount': 200},
                    {'category': 'A', 'amount': 150},
                    {'category': 'B', 'amount': 250}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert isinstance(result['output'], list)
        assert len(result['output']) == 2
        
        # Find group A
        group_a = next(g for g in result['output'] if g['category'] == 'A')
        assert group_a['count'] == 2
        assert group_a['total'] == 250
        
        # Find group B
        group_b = next(g for g in result['output'] if g['category'] == 'B')
        assert group_b['count'] == 2
        assert group_b['total'] == 450
    
    @pytest.mark.asyncio
    async def test_multiple_operations(self):
        """Test multiple aggregation operations"""
        config = {
            'operations': [
                {
                    'type': 'count',
                    'field': '*',
                    'as': 'total_items'
                },
                {
                    'type': 'sum',
                    'field': 'quantity',
                    'as': 'total_quantity'
                },
                {
                    'type': 'average',
                    'field': 'price',
                    'as': 'avg_price'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        context = {
            'inputs': {
                'input': [
                    {'item': 'A', 'quantity': 5, 'price': 10},
                    {'item': 'B', 'quantity': 3, 'price': 20},
                    {'item': 'C', 'quantity': 2, 'price': 15}
                ]
            }
        }
        
        result = await node.execute(context)
        
        assert result['output']['total_items'] == 3
        assert result['output']['total_quantity'] == 10
        assert result['output']['avg_price'] == 15
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'operations': [
                {
                    'type': 'sum',
                    'field': 'value',
                    'as': 'total'
                }
            ]
        }
        node = AggregateNode('test', config)
        
        code = node.generate_code()
        assert 'def test(input_data, context):' in code
        assert 'operations =' in code
        assert 'aggregate_data' in code


class TestTransformNodeIntegration:
    """Test transform node integration scenarios"""
    
    def test_all_transform_nodes_registered(self):
        """Ensure all transform nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        transform_nodes = ['map_data', 'filter', 'aggregate']
        for node_id in transform_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_transform_node_categories(self):
        """Test all transform nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        transform_nodes = ['map_data', 'filter', 'aggregate']
        for node_id in transform_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.TRANSFORM
    
    @pytest.mark.asyncio
    async def test_transform_pipeline(self):
        """Test chaining transform nodes"""
        # This simulates a common pattern: filter -> map -> aggregate
        
        # Step 1: Filter
        filter_node = FilterNode('filter', {
            'condition': {
                'field': 'status',
                'operator': 'equals',
                'value': 'active'
            }
        })
        
        # Step 2: Map
        map_node = MapDataNode('map', {
            'mapping': {
                'id': '{{userId}}',
                'total': '{{amount}}'
            }
        })
        
        # Step 3: Aggregate
        aggregate_node = AggregateNode('aggregate', {
            'operations': [
                {
                    'type': 'sum',
                    'field': 'total',
                    'as': 'grand_total'
                }
            ]
        })
        
        # Initial data
        data = [
            {'userId': 1, 'amount': 100, 'status': 'active'},
            {'userId': 2, 'amount': 200, 'status': 'inactive'},
            {'userId': 3, 'amount': 150, 'status': 'active'}
        ]
        
        # Execute pipeline
        filter_result = await filter_node.execute({'inputs': {'input': data}})
        map_result = await map_node.execute({'inputs': {'input': filter_result['output']}})
        aggregate_result = await aggregate_node.execute({'inputs': {'input': map_result['output']}})
        
        # Verify final result
        assert aggregate_result['output']['grand_total'] == 250  # 100 + 150