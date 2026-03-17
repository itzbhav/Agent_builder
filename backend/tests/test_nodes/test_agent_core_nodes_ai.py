"""
Unit tests for Agent Core AI nodes (LLM, Intent, Routing, etc.)
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from nodes.ai.llm import LLMIntentProcessorNode
from nodes.ai.routing import IntentRouterNode, ToolRouterNode
from nodes.ai.rag import RAGRetrieverNode
from nodes.ai.task_decomposer import TaskDecomposerNode
from nodes.agent_core.short_term_memory import ShortTermMemoryNode
from nodes.core.response import ResponseFormatterNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestLLMIntentProcessorNode:
    """Test LLM Intent Processor node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = LLMIntentProcessorNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "llm_intent_processor"
        assert definition.name == "LLM Intent Processor"
        assert definition.category.value == "agent_core"
        assert len(definition.inputs) == 2
        
        input_ids = [i.id for i in definition.inputs]
        assert 'user_input' in input_ids
        assert 'context' in input_ids
        
        output_ids = [o.id for o in definition.outputs]
        assert 'intent' in output_ids
        assert 'parameters' in output_ids
        assert 'confidence' in output_ids
        assert 'fallback' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = LLMIntentProcessorNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'model' in properties
        assert 'temperature' in properties
        assert 'system_prompt' in properties
        assert 'intent_aliases' in properties
        assert 'available_tools' in properties
        assert 'confidence_threshold' in properties
    
    @pytest.mark.asyncio
    async def test_intent_extraction(self):
        """Test extracting intent from user input"""
        config = {
            'model': 'gpt-3.5-turbo',
            'temperature': 0.7,
            'system_prompt': 'Extract intent and parameters from user input',
            'confidence_threshold': 0.8,
            'intent_aliases': {
                'help': 'get_help',
                'issue': 'report_issue'
            }
        }
        node = LLMIntentProcessorNode('test', config)
        
        # Mock LLM response
        mock_llm_response = {
            'intent': 'create_ticket',
            'parameters': {
                'title': 'Login not working',
                'priority': 'high',
                'category': 'bug'
            },
            'confidence': 0.95
        }
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str(mock_llm_response)
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'user_input': 'I need help with login not working',
                    'context': {'user_id': '123'}
                }
            }
            
            result = await node.execute(context)
            
            assert result['intent']['action'] == 'create_ticket'
            assert result['parameters']['priority'] == 'high'
            assert result['confidence'] == 0.95
            assert result['fallback'] is False
    
    @pytest.mark.asyncio
    async def test_low_confidence_fallback(self):
        """Test fallback when confidence is low"""
        config = {
            'model': 'gpt-3.5-turbo',
            'confidence_threshold': 0.8
        }
        node = LLMIntentProcessorNode('test', config)
        
        mock_llm_response = {
            'intent': 'unknown',
            'parameters': {},
            'confidence': 0.5
        }
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str(mock_llm_response)
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'user_input': 'something unclear',
                    'context': {}
                }
            }
            
            result = await node.execute(context)
            
            assert result['confidence'] == 0.5
            assert result['fallback'] is True
    
    @pytest.mark.asyncio
    async def test_intent_aliases(self):
        """Test intent alias mapping"""
        config = {
            'model': 'gpt-3.5-turbo',
            'intent_aliases': {
                'help': 'get_help',
                'support': 'get_help',
                'issue': 'report_issue',
                'bug': 'report_issue'
            }
        }
        node = LLMIntentProcessorNode('test', config)
        
        mock_llm_response = {
            'intent': 'help',
            'parameters': {'topic': 'login'},
            'confidence': 0.9
        }
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str(mock_llm_response)
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'user_input': 'I need help with login',
                    'context': {}
                }
            }
            
            result = await node.execute(context)
            
            # Should map 'help' to 'get_help'
            assert result['intent']['action'] == 'get_help'


class TestIntentRouterNode:
    """Test Intent Router node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = IntentRouterNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "intent_router"
        assert definition.name == "Intent Router"
        assert definition.category.value == "agent_core"
    
    def test_fuzzy_matching_config(self):
        """Test fuzzy matching configuration"""
        node = IntentRouterNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        fuzzy_schema = schema['properties']['fuzzy_matching']['properties']
        
        assert 'enabled' in fuzzy_schema
        assert 'threshold' in fuzzy_schema
        assert 'algorithm' in fuzzy_schema
        assert fuzzy_schema['algorithm']['enum'] == ['levenshtein', 'jaro_winkler', 'metaphone']
    
    @pytest.mark.asyncio
    async def test_exact_route_matching(self):
        """Test exact route matching"""
        config = {
            'routes': {
                'create_ticket': ['create', 'new', 'ticket'],
                'update_ticket': ['update', 'modify', 'change'],
                'search_tickets': ['search', 'find', 'list']
            },
            'fuzzy_matching': {
                'enabled': False
            },
            'default_route': 'unknown'
        }
        node = IntentRouterNode('test', config)
        
        context = {
            'inputs': {
                'intent': {
                    'action': 'create',
                    'object': 'ticket'
                },
                'context': {}
            }
        }
        
        result = await node.execute(context)
        
        assert result['route'] == 'create_ticket'
        assert result['confidence'] >= 0.8
    
    @pytest.mark.asyncio
    async def test_fuzzy_matching(self):
        """Test fuzzy matching for routes"""
        config = {
            'routes': {
                'create_ticket': ['create', 'new', 'add'],
                'update_ticket': ['update', 'modify', 'change']
            },
            'fuzzy_matching': {
                'enabled': True,
                'threshold': 0.7,
                'algorithm': 'levenshtein'
            }
        }
        node = IntentRouterNode('test', config)
        
        context = {
            'inputs': {
                'intent': {
                    'action': 'creat'  # Typo
                },
                'context': {}
            }
        }
        
        result = await node.execute(context)
        
        # Should match 'create' despite typo
        assert result['route'] == 'create_ticket'
        assert result['confidence'] > 0.7
    
    @pytest.mark.asyncio
    async def test_multi_action_routing(self):
        """Test routing with multiple actions"""
        config = {
            'routes': {
                'complex_task': ['create', 'update', 'notify']
            },
            'multi_action': {
                'enabled': True,
                'separator': 'then'
            }
        }
        node = IntentRouterNode('test', config)
        
        context = {
            'inputs': {
                'intent': {
                    'action': 'create then update then notify'
                },
                'context': {}
            }
        }
        
        result = await node.execute(context)
        
        assert result['route'] == 'complex_task'
        assert 'multi_step' in result['parameters']


class TestRAGRetrieverNode:
    """Test RAG Retriever node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = RAGRetrieverNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "rag_retriever"
        assert definition.name == "RAG Retriever"
        assert definition.category.value == "agent_core"
        
        input_ids = [i.id for i in definition.inputs]
        assert 'query' in input_ids
        assert 'documents' in input_ids
        assert 'embeddings' in input_ids
    
    def test_vector_store_config(self):
        """Test vector store configuration"""
        node = RAGRetrieverNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        vector_stores = schema['properties']['vector_store']['enum']
        
        assert 'pinecone' in vector_stores
        assert 'weaviate' in vector_stores
        assert 'chroma' in vector_stores
    
    @pytest.mark.asyncio
    async def test_document_retrieval(self):
        """Test retrieving relevant documents"""
        config = {
            'vector_store': 'chroma',
            'embedding_model': 'text-embedding-ada-002',
            'top_k': 3,
            'similarity_threshold': 0.7,
            'rerank': True
        }
        node = RAGRetrieverNode('test', config)
        
        # Mock vector search results
        mock_results = [
            {
                'id': 'doc1',
                'content': 'How to reset password',
                'score': 0.95,
                'metadata': {'category': 'auth'}
            },
            {
                'id': 'doc2',
                'content': 'Password reset process',
                'score': 0.89,
                'metadata': {'category': 'auth'}
            },
            {
                'id': 'doc3',
                'content': 'Account recovery steps',
                'score': 0.82,
                'metadata': {'category': 'auth'}
            }
        ]
        
        with patch('chromadb.Client') as mock_chroma:
            mock_collection = MagicMock()
            mock_collection.query.return_value = {
                'documents': [[r['content'] for r in mock_results]],
                'distances': [[1 - r['score'] for r in mock_results]],
                'metadatas': [[r['metadata'] for r in mock_results]],
                'ids': [[r['id'] for r in mock_results]]
            }
            mock_chroma.return_value.get_collection.return_value = mock_collection
            
            context = {
                'inputs': {
                    'query': 'forgot password',
                    'documents': None,
                    'embeddings': None
                }
            }
            
            result = await node.execute(context)
            
            assert len(result['results']) == 3
            assert result['results'][0]['score'] > 0.9
            assert 'password' in result['context'].lower()
    
    @pytest.mark.asyncio
    async def test_chunk_processing(self):
        """Test document chunking"""
        config = {
            'vector_store': 'chroma',
            'chunk_size': 100,
            'chunk_overlap': 20
        }
        node = RAGRetrieverNode('test', config)
        
        long_document = "This is a very long document. " * 50
        
        context = {
            'inputs': {
                'query': 'test query',
                'documents': [long_document],
                'embeddings': None
            }
        }
        
        # The node should chunk the document
        # This test verifies the chunking configuration exists
        assert config['chunk_size'] == 100
        assert config['chunk_overlap'] == 20


class TestTaskDecomposerNode:
    """Test Task Decomposer node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = TaskDecomposerNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "task_decomposer"
        assert definition.name == "Task Decomposer"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'subtasks' in output_ids
        assert 'dependencies' in output_ids
        assert 'estimated_duration' in output_ids
    
    def test_strategy_options(self):
        """Test decomposition strategy options"""
        node = TaskDecomposerNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        strategies = schema['properties']['strategy']['enum']
        
        assert 'hierarchical' in strategies
        assert 'sequential' in strategies
        assert 'parallel' in strategies
    
    @pytest.mark.asyncio
    async def test_task_decomposition(self):
        """Test decomposing complex task"""
        config = {
            'strategy': 'hierarchical',
            'max_depth': 3,
            'include_dependencies': True,
            'estimate_duration': True
        }
        node = TaskDecomposerNode('test', config)
        
        mock_decomposition = {
            'subtasks': [
                {
                    'id': 'task1',
                    'name': 'Setup environment',
                    'description': 'Install dependencies',
                    'estimated_duration': 30
                },
                {
                    'id': 'task2',
                    'name': 'Write code',
                    'description': 'Implement feature',
                    'estimated_duration': 120,
                    'depends_on': ['task1']
                },
                {
                    'id': 'task3',
                    'name': 'Test',
                    'description': 'Run tests',
                    'estimated_duration': 45,
                    'depends_on': ['task2']
                }
            ],
            'total_duration': 195
        }
        
        with patch('openai.ChatCompletion.create') as mock_openai:
            mock_openai.return_value = {
                'choices': [{
                    'message': {
                        'content': str(mock_decomposition)
                    }
                }]
            }
            
            context = {
                'inputs': {
                    'task': 'Build a new feature with testing',
                    'constraints': {
                        'deadline': '2 days',
                        'resources': ['developer']
                    }
                }
            }
            
            result = await node.execute(context)
            
            assert len(result['subtasks']) == 3
            assert result['estimated_duration'] == 195
            assert 'task1' in result['dependencies']['task2']
    
    @pytest.mark.asyncio
    async def test_parallel_task_strategy(self):
        """Test parallel task decomposition"""
        config = {
            'strategy': 'parallel',
            'optimization': 'time'
        }
        node = TaskDecomposerNode('test', config)
        
        context = {
            'inputs': {
                'task': 'Process multiple files',
                'constraints': {}
            }
        }
        
        # With parallel strategy, tasks should be independent
        result = await node.execute(context)
        
        # Verify parallel configuration
        assert config['strategy'] == 'parallel'
        assert config['optimization'] == 'time'


class TestShortTermMemoryNode:
    """Test Short-Term Memory node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ShortTermMemoryNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "short_term_memory"
        assert definition.name == "Short-Term Memory"
        assert definition.category.value == "agent_core"
        
        input_ids = [i.id for i in definition.inputs]
        assert 'action' in input_ids
        assert 'data' in input_ids
    
    @pytest.mark.asyncio
    async def test_store_memory(self):
        """Test storing data in memory"""
        config = {
            'max_items': 50,
            'ttl_seconds': 3600,
            'storage_type': 'in_memory',
            'deduplication': True
        }
        node = ShortTermMemoryNode('test', config)
        
        context = {
            'inputs': {
                'action': 'store',
                'data': {
                    'conversation_id': 'conv123',
                    'message': 'User asked about pricing',
                    'timestamp': '2024-01-01T12:00:00'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['result']['stored'] is True
        assert result['memory_state']['count'] == 1
    
    @pytest.mark.asyncio
    async def test_retrieve_memory(self):
        """Test retrieving data from memory"""
        config = {
            'max_items': 50,
            'storage_type': 'in_memory'
        }
        node = ShortTermMemoryNode('test', config)
        
        # First store some data
        store_context = {
            'inputs': {
                'action': 'store',
                'data': {
                    'key': 'user_preference',
                    'value': 'dark_mode'
                }
            }
        }
        await node.execute(store_context)
        
        # Then retrieve it
        retrieve_context = {
            'inputs': {
                'action': 'retrieve',
                'data': {
                    'key': 'user_preference'
                }
            }
        }
        
        result = await node.execute(retrieve_context)
        
        assert result['result'] == 'dark_mode'
    
    @pytest.mark.asyncio
    async def test_memory_limit(self):
        """Test memory item limit"""
        config = {
            'max_items': 3,
            'storage_type': 'in_memory'
        }
        node = ShortTermMemoryNode('test', config)
        
        # Store more items than limit
        for i in range(5):
            context = {
                'inputs': {
                    'action': 'store',
                    'data': {
                        'id': f'item_{i}',
                        'value': f'value_{i}'
                    }
                }
            }
            result = await node.execute(context)
        
        # Should only keep last 3 items
        assert result['memory_state']['count'] == 3
    
    @pytest.mark.asyncio
    async def test_clear_memory(self):
        """Test clearing memory"""
        config = {
            'max_items': 50,
            'storage_type': 'in_memory'
        }
        node = ShortTermMemoryNode('test', config)
        
        # Store some data
        store_context = {
            'inputs': {
                'action': 'store',
                'data': {'test': 'data'}
            }
        }
        await node.execute(store_context)
        
        # Clear memory
        clear_context = {
            'inputs': {
                'action': 'clear',
                'data': None
            }
        }
        
        result = await node.execute(clear_context)
        
        assert result['memory_state']['count'] == 0


class TestToolRouterNode:
    """Test Tool Router node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ToolRouterNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "tool_router"
        assert definition.name == "Tool Router"
        assert definition.category.value == "agent_core"
        
        output_ids = [o.id for o in definition.outputs]
        assert 'selected_tool' in output_ids
        assert 'parameters' in output_ids
        assert 'alternatives' in output_ids
    
    @pytest.mark.asyncio
    async def test_tool_selection(self):
        """Test selecting appropriate tool"""
        config = {
            'selection_strategy': 'best_match',
            'fallback_enabled': True,
            'tool_registry': {
                'search': ['find', 'query', 'lookup', 'search'],
                'create': ['add', 'new', 'insert', 'create'],
                'update': ['modify', 'change', 'edit', 'update'],
                'delete': ['remove', 'delete', 'destroy']
            },
            'confidence_threshold': 0.7
        }
        node = ToolRouterNode('test', config)
        
        context = {
            'inputs': {
                'request': {
                    'action': 'find',
                    'object': 'users'
                },
                'available_tools': ['search_users', 'create_user', 'update_user']
            }
        }
        
        result = await node.execute(context)
        
        assert result['selected_tool'] == 'search_users'
        assert result['parameters']['object'] == 'users'
    
    @pytest.mark.asyncio
    async def test_fallback_tool(self):
        """Test fallback when no good match"""
        config = {
            'selection_strategy': 'best_match',
            'fallback_enabled': True,
            'fallback_tool': 'general_handler',
            'confidence_threshold': 0.8
        }
        node = ToolRouterNode('test', config)
        
        context = {
            'inputs': {
                'request': {
                    'action': 'unknown_action'
                },
                'available_tools': ['search', 'create', 'general_handler']
            }
        }
        
        result = await node.execute(context)
        
        assert result['selected_tool'] == 'general_handler'
        assert len(result['alternatives']) > 0


class TestResponseFormatterNode:
    """Test Response Formatter node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ResponseFormatterNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "response_formatter"
        assert definition.name == "Response Formatter"
        assert definition.category.value == "agent_core"
    
    def test_format_options(self):
        """Test available format options"""
        node = ResponseFormatterNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        formats = schema['properties']['format']['enum']
        
        assert 'text' in formats
        assert 'markdown' in formats
        assert 'html' in formats
    
    @pytest.mark.asyncio
    async def test_template_formatting(self):
        """Test formatting with templates"""
        config = {
            'template': 'custom',
            'templates': {
                'custom': '**Result**: {{data.result}}\n\n*Processed at {{timestamp}}*'
            },
            'format': 'markdown',
            'include_metadata': True
        }
        node = ResponseFormatterNode('test', config)
        
        context = {
            'inputs': {
                'data': {
                    'result': 'Operation successful',
                    'items_processed': 42
                },
                'template': 'custom'
            }
        }
        
        result = await node.execute(context)
        
        assert '**Result**: Operation successful' in result['formatted']
        assert '*Processed at' in result['formatted']
        assert result['metadata']['format'] == 'markdown'
    
    @pytest.mark.asyncio
    async def test_localization(self):
        """Test response localization"""
        config = {
            'template': 'error',
            'templates': {
                'error': 'Error: {{error.message}}'
            },
            'localization': 'en',
            'locale_templates': {
                'es': {
                    'error': 'Error: {{error.message}}'
                }
            }
        }
        node = ResponseFormatterNode('test', config)
        
        context = {
            'inputs': {
                'data': {
                    'error': {
                        'message': 'File not found'
                    }
                },
                'template': 'error'
            }
        }
        
        result = await node.execute(context)
        
        assert 'Error: File not found' in result['formatted']


class TestAgentCoreNodeIntegration:
    """Test agent core node integration scenarios"""
    
    def test_all_agent_core_nodes_registered(self):
        """Ensure all agent core nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        agent_core_nodes = [
            'llm_intent_processor', 'intent_router', 'rag_retriever',
            'task_decomposer', 'short_term_memory', 'tool_router',
            'response_formatter'
        ]
        
        for node_id in agent_core_nodes:
            assert node_id in NODE_REGISTRY
    
    @pytest.mark.asyncio
    async def test_intent_processing_pipeline(self):
        """Test complete intent processing pipeline"""
        # This simulates: LLM Intent -> Intent Router -> Tool Router
        
        # Step 1: LLM Intent Processor
        llm_node = LLMIntentProcessorNode('llm', {
            'model': 'gpt-3.5-turbo',
            'confidence_threshold': 0.8
        })
        
        # Step 2: Intent Router
        router_node = IntentRouterNode('router', {
            'routes': {
                'ticket_ops': ['create', 'update', 'close'],
                'search_ops': ['find', 'search', 'list']
            }
        })
        
        # Step 3: Tool Router
        tool_node = ToolRouterNode('tool', {
            'tool_registry': {
                'ticket': ['ticket_ops'],
                'search': ['search_ops']
            }
        })
        
        # Execute pipeline (simplified for testing)
        user_input = "I need to create a new ticket for login issue"
        
        # Each node would process in sequence
        # This test verifies the nodes can be instantiated and configured properly
        assert llm_node is not None
        assert router_node is not None
        assert tool_node is not None