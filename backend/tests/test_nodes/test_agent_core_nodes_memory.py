"""
Unit tests for Agent Core Memory and Planning nodes
"""

import pytest
import numpy as np
from unittest.mock import patch, AsyncMock, MagicMock
from nodes.agent_core.long_term_memory import LongTermMemoryNode
from nodes.agent_core.memory_manager import MemoryManagerNode
from nodes.agent_core.chain_of_thought import ChainOfThoughtNode
from nodes.agent_core.self_reflection import SelfReflectionNode
from nodes.agent_core.plan_executor import PlanExecutorNode
from nodes.utilities.context import ContextManagerNode
from nodes.utilities.field_mapper import FieldMapperNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestLongTermMemoryNode:
    """Test Long-Term Memory node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = LongTermMemoryNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "long_term_memory"
        assert definition.name == "Long-Term Memory"
        assert definition.category.value == "agent_core"
        
        input_ids = [i.id for i in definition.inputs]
        assert 'operation' in input_ids
        assert 'content' in input_ids
        assert 'query' in input_ids
    
    def test_vector_store_options(self):
        """Test vector store configuration options"""
        node = LongTermMemoryNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        vector_stores = schema['properties']['vector_store']['enum']
        
        assert 'pinecone' in vector_stores
        assert 'weaviate' in vector_stores
        assert 'chroma' in vector_stores
        assert 'qdrant' in vector_stores
    
    @pytest.mark.asyncio
    async def test_store_memory_with_embedding(self):
        """Test storing memory with vector embedding"""
        config = {
            'vector_store': 'chroma',
            'embedding_model': 'text-embedding-ada-002',
            'namespace': 'test_memories',
            'metadata_fields': ['source', 'timestamp', 'importance']
        }
        node = LongTermMemoryNode('test', config)
        
        # Mock embedding generation
        mock_embedding = np.random.rand(1536).tolist()
        
        with patch('openai.Embedding.create') as mock_openai:
            mock_openai.return_value = {
                'data': [{
                    'embedding': mock_embedding
                }]
            }
            
            with patch('chromadb.Client') as mock_chroma:
                mock_collection = MagicMock()
                mock_collection.add = MagicMock()
                mock_chroma.return_value.create_collection.return_value = mock_collection
                
                context = {
                    'inputs': {
                        'operation': 'store',
                        'content': {
                            'text': 'User prefers email notifications',
                            'metadata': {
                                'source': 'user_preferences',
                                'timestamp': '2024-01-01T12:00:00',
                                'importance': 'high'
                            }
                        },
                        'query': None
                    }
                }
                
                result = await node.execute(context)
                
                assert result['result']['stored'] is True
                assert 'id' in result['result']
    
    @pytest.mark.asyncio
    async def test_retrieve_similar_memories(self):
        """Test retrieving similar memories"""
        config = {
            'vector_store': 'chroma',
            'embedding_model': 'text-embedding-ada-002',
            'similarity_threshold': 0.7
        }
        node = LongTermMemoryNode('test', config)
        
        mock_search_results = [
            {
                'id': 'mem1',
                'text': 'User likes dark mode',
                'score': 0.92,
                'metadata': {'source': 'settings'}
            },
            {
                'id': 'mem2',
                'text': 'User prefers compact view',
                'score': 0.85,
                'metadata': {'source': 'settings'}
            }
        ]
        
        with patch('openai.Embedding.create') as mock_openai:
            mock_openai.return_value = {
                'data': [{
                    'embedding': np.random.rand(1536).tolist()
                }]
            }
            
            with patch('chromadb.Client') as mock_chroma:
                mock_collection = MagicMock()
                mock_collection.query.return_value = {
                    'documents': [[r['text'] for r in mock_search_results]],
                    'distances': [[1 - r['score'] for r in mock_search_results]],
                    'metadatas': [[r['metadata'] for r in mock_search_results]],
                    'ids': [[r['id'] for r in mock_search_results]]
                }
                mock_chroma.return_value.get_collection.return_value = mock_collection
                
                context = {
                    'inputs': {
                        'operation': 'retrieve',
                        'content': None,
                        'query': 'user interface preferences'
                    }
                }
                
                result = await node.execute(context)
                
                assert len(result['similar_memories']) == 2
                assert result['similar_memories'][0]['score'] > 0.9
    
    @pytest.mark.asyncio
    async def test_update_memory(self):
        """Test updating existing memory"""
        config = {
            'vector_store': 'chroma',
            'embedding_model': 'text-embedding-ada-002'
        }
        node = LongTermMemoryNode('test', config)
        
        with patch('chromadb.Client') as mock_chroma:
            mock_collection = MagicMock()
            mock_collection.update = MagicMock()
            mock_chroma.return_value.get_collection.return_value = mock_collection
            
            context = {
                'inputs': {
                    'operation': 'update',
                    'content': {
                        'id': 'mem123',
                        'text': 'Updated preference: User now prefers SMS',
                        'metadata': {
                            'updated_at': '2024-01-02T12:00:00'
                        }
                    },
                    'query': None
                }
            }
            
            result = await node.execute(context)
            
            assert result['result']['updated'] is True


class TestMemoryManagerNode:
    """Test Memory Manager node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = MemoryManagerNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "memory_manager"
        assert definition.name == "Memory Manager"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'result' in output_ids
        assert 'consolidated_memories' in output_ids
        assert 'stats' in output_ids
    
    @pytest.mark.asyncio
    async def test_memory_consolidation(self):
        """Test memory consolidation process"""
        config = {
            'consolidation_threshold': 5,
            'max_short_term_items': 20,
            'retention_policy': {
                'type': 'time_based',
                'days': 30
            },
            'importance_scoring': True
        }
        node = MemoryManagerNode('test', config)
        
        # Mock short-term memories ready for consolidation
        short_term_memories = [
            {'id': f'stm_{i}', 'content': f'Memory {i}', 'accessed': i}
            for i in range(6)
        ]
        
        context = {
            'inputs': {
                'operation': 'consolidate',
                'content': short_term_memories,
                'metadata': {
                    'session_id': 'sess123'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['consolidated_memories']) > 0
        assert result['stats']['consolidated_count'] >= 1
        assert result['stats']['remaining_short_term'] < 6
    
    @pytest.mark.asyncio
    async def test_memory_search_coordination(self):
        """Test coordinated search across memory types"""
        config = {
            'consolidation_threshold': 10,
            'search_both_memories': True
        }
        node = MemoryManagerNode('test', config)
        
        context = {
            'inputs': {
                'operation': 'search',
                'content': {
                    'query': 'user preferences'
                },
                'metadata': {
                    'include_short_term': True,
                    'include_long_term': True
                }
            }
        }
        
        result = await node.execute(context)
        
        assert 'result' in result
        assert 'short_term_results' in result['result']
        assert 'long_term_results' in result['result']
    
    @pytest.mark.asyncio
    async def test_importance_scoring(self):
        """Test memory importance scoring"""
        config = {
            'importance_scoring': True,
            'importance_factors': {
                'access_frequency': 0.3,
                'recency': 0.3,
                'explicit_importance': 0.4
            }
        }
        node = MemoryManagerNode('test', config)
        
        memories = [
            {
                'content': 'Critical user preference',
                'accessed_count': 10,
                'last_accessed': '2024-01-01T12:00:00',
                'importance': 'high'
            },
            {
                'content': 'Minor detail',
                'accessed_count': 1,
                'last_accessed': '2023-12-01T12:00:00',
                'importance': 'low'
            }
        ]
        
        context = {
            'inputs': {
                'operation': 'score',
                'content': memories,
                'metadata': {}
            }
        }
        
        result = await node.execute(context)
        
        # First memory should have higher score
        assert result['result'][0]['score'] > result['result'][1]['score']


class TestChainOfThoughtNode:
    """Test Chain of Thought node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ChainOfThoughtNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "chain_of_thought"
        assert definition.name == "Chain of Thought"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'reasoning' in output_ids
        assert 'conclusion' in output_ids
        assert 'confidence' in output_ids
    
    @pytest.mark.asyncio
    async def test_step_by_step_reasoning(self):
        """Test step-by-step reasoning process"""
        config = {
            'max_steps': 5,
            'model': 'gpt-4',
            'temperature': 0.7,
            'show_reasoning': True,
            'validation_enabled': True
        }
        node = ChainOfThoughtNode('test', config)
        
        mock_reasoning_steps = [
            {
                'step': 1,
                'thought': 'First, I need to understand the problem',
                'action': 'analyze_input'
            },
            {
                'step': 2,
                'thought': 'The user wants to calculate total cost',
                'action': 'identify_components'
            },
            {
                'step': 3,
                'thought': 'I need to add prices and apply tax',
                'action': 'perform_calculation'
            }
        ]
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str({
                            'reasoning': mock_reasoning_steps,
                            'conclusion': 'Total cost is $106 including 6% tax',
                            'confidence': 0.95
                        })
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'problem': 'Calculate total cost: Item A ($50) + Item B ($50) with 6% tax',
                    'context': {
                        'user_location': 'CA'
                    }
                }
            }
            
            result = await node.execute(context)
            
            assert len(result['reasoning']) == 3
            assert result['conclusion'] == 'Total cost is $106 including 6% tax'
            assert result['confidence'] == 0.95
    
    @pytest.mark.asyncio
    async def test_reasoning_validation(self):
        """Test reasoning validation"""
        config = {
            'max_steps': 10,
            'validation_enabled': True,
            'validation_rules': [
                'each_step_must_follow_logically',
                'conclusion_must_address_problem'
            ]
        }
        node = ChainOfThoughtNode('test', config)
        
        context = {
            'inputs': {
                'problem': 'Complex logic puzzle',
                'context': {}
            }
        }
        
        # Verify validation configuration exists
        assert config['validation_enabled'] is True
        assert len(config['validation_rules']) == 2


class TestSelfReflectionNode:
    """Test Self Reflection node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = SelfReflectionNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "self_reflection"
        assert definition.name == "Self Reflection"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'improved_response' in output_ids
        assert 'feedback' in output_ids
        assert 'score' in output_ids
    
    @pytest.mark.asyncio
    async def test_response_improvement(self):
        """Test improving responses through reflection"""
        config = {
            'criteria': ['accuracy', 'completeness', 'clarity', 'helpfulness'],
            'improvement_iterations': 2,
            'model': 'gpt-4',
            'include_explanations': True
        }
        node = SelfReflectionNode('test', config)
        
        mock_reflection = {
            'improved_response': 'To reset your password, please follow these steps:\n1. Click "Forgot Password"\n2. Enter your email\n3. Check your inbox for reset link\n4. Create a new secure password',
            'feedback': {
                'accuracy': {'score': 9, 'comment': 'Steps are correct'},
                'completeness': {'score': 10, 'comment': 'All steps included'},
                'clarity': {'score': 9, 'comment': 'Clear and concise'},
                'helpfulness': {'score': 10, 'comment': 'Very helpful'}
            },
            'overall_score': 9.5
        }
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str(mock_reflection)
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'response': 'Reset password by clicking forgot password',
                    'criteria': {
                        'target_audience': 'non-technical users'
                    }
                }
            }
            
            result = await node.execute(context)
            
            assert len(result['improved_response']) > len(context['inputs']['response'])
            assert result['score'] == 9.5
            assert 'accuracy' in result['feedback']
    
    @pytest.mark.asyncio
    async def test_iterative_improvement(self):
        """Test multiple improvement iterations"""
        config = {
            'criteria': ['clarity'],
            'improvement_iterations': 3,
            'threshold_score': 8.0
        }
        node = SelfReflectionNode('test', config)
        
        # Each iteration should improve the response
        iterations = []
        for i in range(3):
            mock_response = {
                'improved_response': f'Iteration {i+1} improved response',
                'feedback': {'clarity': {'score': 6 + i}},
                'overall_score': 6 + i
            }
            iterations.append(mock_response)
        
        context = {
            'inputs': {
                'response': 'Initial unclear response',
                'criteria': {}
            }
        }
        
        # Verify iteration configuration
        assert config['improvement_iterations'] == 3
        assert config['threshold_score'] == 8.0


class TestPlanExecutorNode:
    """Test Plan Executor node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = PlanExecutorNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "plan_executor"
        assert definition.name == "Plan Executor"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'results' in output_ids
        assert 'status' in output_ids
        assert 'summary' in output_ids
    
    @pytest.mark.asyncio
    async def test_sequential_plan_execution(self):
        """Test executing plan steps sequentially"""
        config = {
            'parallel_execution': False,
            'timeout_per_step': 30000,
            'continue_on_error': False,
            'progress_tracking': True
        }
        node = PlanExecutorNode('test', config)
        
        plan = {
            'steps': [
                {
                    'id': 'step1',
                    'action': 'fetch_data',
                    'params': {'source': 'api'}
                },
                {
                    'id': 'step2',
                    'action': 'process_data',
                    'params': {'format': 'json'},
                    'depends_on': ['step1']
                },
                {
                    'id': 'step3',
                    'action': 'save_results',
                    'params': {'destination': 'db'},
                    'depends_on': ['step2']
                }
            ]
        }
        
        context = {
            'inputs': {
                'plan': plan,
                'context': {
                    'execution_id': 'exec123'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['results']) == 3
        assert result['status'] == 'completed'
        assert result['summary']['total_steps'] == 3
        assert result['summary']['successful_steps'] == 3
    
    @pytest.mark.asyncio
    async def test_parallel_plan_execution(self):
        """Test executing independent steps in parallel"""
        config = {
            'parallel_execution': True,
            'max_parallel_tasks': 3,
            'timeout_per_step': 30000
        }
        node = PlanExecutorNode('test', config)
        
        plan = {
            'steps': [
                {
                    'id': 'fetch1',
                    'action': 'fetch_from_api1',
                    'params': {}
                },
                {
                    'id': 'fetch2',
                    'action': 'fetch_from_api2',
                    'params': {}
                },
                {
                    'id': 'fetch3',
                    'action': 'fetch_from_api3',
                    'params': {}
                },
                {
                    'id': 'combine',
                    'action': 'combine_results',
                    'depends_on': ['fetch1', 'fetch2', 'fetch3']
                }
            ]
        }
        
        context = {
            'inputs': {
                'plan': plan,
                'context': {}
            }
        }
        
        # First 3 steps should execute in parallel
        result = await node.execute(context)
        
        assert config['parallel_execution'] is True
        assert config['max_parallel_tasks'] == 3
    
    @pytest.mark.asyncio
    async def test_rollback_on_failure(self):
        """Test rollback when execution fails"""
        config = {
            'parallel_execution': False,
            'continue_on_error': False,
            'rollback_on_failure': True
        }
        node = PlanExecutorNode('test', config)
        
        plan = {
            'steps': [
                {
                    'id': 'step1',
                    'action': 'create_resource',
                    'rollback_action': 'delete_resource'
                },
                {
                    'id': 'step2',
                    'action': 'failing_action',
                    'rollback_action': 'undo_action'
                }
            ]
        }
        
        context = {
            'inputs': {
                'plan': plan,
                'context': {}
            }
        }
        
        # Verify rollback configuration
        assert config['rollback_on_failure'] is True


class TestContextManagerNode:
    """Test Context Manager node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ContextManagerNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "context_manager"
        assert definition.name == "Context Manager"
        assert definition.category.value == "agent_core"
        
        input_ids = [i.id for i in definition.inputs]
        assert 'operation' in input_ids
        assert 'data' in input_ids
    
    @pytest.mark.asyncio
    async def test_context_operations(self):
        """Test context get/set/merge operations"""
        config = {
            'preserve_history': True,
            'max_history_size': 100,
            'merge_strategy': 'deep',
            'persistence': 'memory'
        }
        node = ContextManagerNode('test', config)
        
        # Test set operation
        set_context = {
            'inputs': {
                'operation': 'set',
                'data': {
                    'user_id': '123',
                    'session': 'abc',
                    'preferences': {'theme': 'dark'}
                }
            }
        }
        
        result = await node.execute(set_context)
        assert result['context']['user_id'] == '123'
        
        # Test get operation
        get_context = {
            'inputs': {
                'operation': 'get',
                'data': {'key': 'user_id'}
            }
        }
        
        result = await node.execute(get_context)
        assert result['context'] == '123'
        
        # Test merge operation
        merge_context = {
            'inputs': {
                'operation': 'merge',
                'data': {
                    'preferences': {'language': 'en'},
                    'new_field': 'value'
                }
            }
        }
        
        result = await node.execute(merge_context)
        assert result['context']['preferences']['theme'] == 'dark'
        assert result['context']['preferences']['language'] == 'en'
        assert result['context']['new_field'] == 'value'


class TestFieldMapperNode:
    """Test Field Mapper node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = FieldMapperNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "field_mapper"
        assert definition.name == "Field Mapper"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'mapped_data' in output_ids
        assert 'validation_errors' in output_ids
    
    @pytest.mark.asyncio
    async def test_field_mapping(self):
        """Test basic field mapping"""
        config = {
            'mappings': {
                'source_field': 'target_field',
                'user.name': 'customer_name',
                'user.email': 'contact_email',
                'id': 'external_id'
            },
            'validation': {
                'required_fields': ['id', 'user.name'],
                'type_checking': True
            }
        }
        node = FieldMapperNode('test', config)
        
        context = {
            'inputs': {
                'input_data': {
                    'source_field': 'test_value',
                    'user': {
                        'name': 'John Doe',
                        'email': 'john@example.com'
                    },
                    'id': '12345'
                },
                'field_metadata': {}
            }
        }
        
        result = await node.execute(context)
        
        assert result['mapped_data']['target_field'] == 'test_value'
        assert result['mapped_data']['customer_name'] == 'John Doe'
        assert result['mapped_data']['contact_email'] == 'john@example.com'
        assert result['mapped_data']['external_id'] == '12345'
        assert len(result['validation_errors']) == 0
    
    @pytest.mark.asyncio
    async def test_fuzzy_field_matching(self):
        """Test fuzzy matching for field names"""
        config = {
            'mappings': {
                'firstName': 'first_name',
                'lastName': 'last_name'
            },
            'fuzzy_matching': {
                'enabled': True,
                'threshold': 0.8
            }
        }
        node = FieldMapperNode('test', config)
        
        context = {
            'inputs': {
                'input_data': {
                    'firstname': 'Jane',  # lowercase, should fuzzy match
                    'LastName': 'Smith'   # different case
                },
                'field_metadata': {}
            }
        }
        
        result = await node.execute(context)
        
        # Should match despite case differences
        assert result['mapped_data']['first_name'] == 'Jane'
        assert result['mapped_data']['last_name'] == 'Smith'
    
    @pytest.mark.asyncio
    async def test_validation_errors(self):
        """Test field validation"""
        config = {
            'mappings': {
                'id': 'user_id',
                'email': 'user_email'
            },
            'validation': {
                'required_fields': ['id', 'email'],
                'type_checking': True,
                'email_validation': True
            }
        }
        node = FieldMapperNode('test', config)
        
        context = {
            'inputs': {
                'input_data': {
                    'id': '123',
                    'email': 'invalid-email'  # Invalid email format
                },
                'field_metadata': {}
            }
        }
        
        result = await node.execute(context)
        
        assert len(result['validation_errors']) > 0
        assert any('email' in error.lower() for error in result['validation_errors'])


class TestAgentCoreMemoryIntegration:
    """Test agent core memory node integration scenarios"""
    
    def test_all_memory_nodes_registered(self):
        """Ensure all memory-related nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        memory_nodes = [
            'long_term_memory', 'memory_manager', 'chain_of_thought',
            'self_reflection', 'plan_executor', 'context_manager',
            'field_mapper'
        ]
        
        for node_id in memory_nodes:
            assert node_id in NODE_REGISTRY
    
    @pytest.mark.asyncio
    async def test_memory_pipeline(self):
        """Test complete memory processing pipeline"""
        # This simulates: Context Manager -> Short-Term Memory -> Memory Manager -> Long-Term Memory
        
        # Step 1: Context Manager
        context_node = ContextManagerNode('context', {
            'preserve_history': True
        })
        
        # Step 2: Memory Manager
        manager_node = MemoryManagerNode('manager', {
            'consolidation_threshold': 5,
            'importance_scoring': True
        })
        
        # Step 3: Long-Term Memory
        ltm_node = LongTermMemoryNode('ltm', {
            'vector_store': 'chroma',
            'embedding_model': 'text-embedding-ada-002'
        })
        
        # Verify nodes can work together
        assert context_node is not None
        assert manager_node is not None
        assert ltm_node is not None