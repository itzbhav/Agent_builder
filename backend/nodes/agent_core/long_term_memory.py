"""
Long-Term Memory Node
=====================
Persistent memory storage with semantic search capabilities using vector databases.
Refactored to use base classes and eliminate redundancy.
"""

from typing import Dict, Any, List, Optional, Tuple
import json
import hashlib
from datetime import datetime, timedelta
import asyncio
from abc import ABC, abstractmethod
import numpy as np
import logging

# Import base classes to eliminate redundancy
from .base_memory import BaseMemoryNode, MemoryType, ImportanceLevel
from .unified_vector_store import UnifiedLocalVectorStore
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


# VectorStore abstract class moved to unified_vector_store.py to eliminate duplication
# The abstract interface is now part of the unified implementation


# LocalVectorStore class removed - now using UnifiedLocalVectorStore
# This eliminates 215 lines of duplicate vector storage code
# The unified implementation is imported from unified_vector_store.py


class LongTermMemoryNode(BaseMemoryNode):
    """
    Long-term memory node for persistent storage and retrieval of information across sessions.
    Supports vector databases for semantic search and memory consolidation.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.vector_stores = {}  # memory_key -> vector_store
    
    def _get_memory_type(self) -> MemoryType:
        """Return the type of memory this node implements"""
        return MemoryType.LONG_TERM
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="long_term_memory",
            name="Long-Term Memory",
            category=NodeCategory.AGENT_CORE,
            description="Persistent memory storage with semantic search capabilities",
            icon="🧠",
            inputs=[
                NodePort(
                    id="operation",
                    name="Operation",
                    type="string",
                    required=True,
                    description="Operation to perform (store, retrieve, search, delete, clear, stats)"
                ),
                NodePort(
                    id="content",
                    name="Content",
                    type="string",
                    required=False,
                    description="Content to store or search query"
                ),
                NodePort(
                    id="metadata",
                    name="Metadata",
                    type="object",
                    required=False,
                    description="Additional metadata for the memory item"
                ),
                NodePort(
                    id="memory_id",
                    name="Memory ID",
                    type="string",
                    required=False,
                    description="ID of specific memory to retrieve or delete"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Operation result with success status"
                ),
                NodePort(
                    id="memories",
                    name="Retrieved Memories",
                    type="array",
                    description="Retrieved memory items with similarity scores"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "memory_key": {
                            "type": "string",
                            "title": "Memory Key",
                            "description": "Unique key for this memory store",
                            "default": "default"
                        },
                        "backend": {
                            "type": "string",
                            "title": "Storage Backend",
                            "enum": ["local", "faiss", "pinecone", "weaviate", "chroma", "qdrant"],
                            "default": "local",
                            "description": "Vector database backend to use (local auto-uses FAISS if available)"
                        },
                        "embedding_model": {
                            "type": "string",
                            "title": "Embedding Model",
                            "enum": ["openai", "sentence-transformers", "custom"],
                            "default": "sentence-transformers",
                            "description": "Model to use for generating embeddings"
                        },
                        "max_memories": {
                            "type": "integer",
                            "title": "Max Memories",
                            "minimum": 10,
                            "maximum": 10000,
                            "default": 1000,
                            "description": "Maximum number of memories to store"
                        },
                        "similarity_threshold": {
                            "type": "number",
                            "title": "Similarity Threshold",
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "default": 0.7,
                            "description": "Minimum similarity score for retrieval"
                        },
                        "auto_consolidate": {
                            "type": "boolean",
                            "title": "Auto Consolidation",
                            "default": True,
                            "description": "Automatically consolidate similar memories"
                        },
                        "consolidation_threshold": {
                            "type": "number",
                            "title": "Consolidation Threshold",
                            "minimum": 0.7,
                            "maximum": 0.99,
                            "default": 0.85,
                            "description": "Similarity threshold for memory consolidation"
                        }
                    },
                    "required": ["memory_key", "backend"]
                },
                examples=[
                    {
                        "name": "Simple Local Memory",
                        "description": "Local vector store for development",
                        "config": {
                            "memory_key": "agent_memory",
                            "backend": "local",
                            "max_memories": 1000
                        }
                    },
                    {
                        "name": "Production Memory with Pinecone",
                        "description": "Scalable memory with Pinecone",
                        "config": {
                            "memory_key": "prod_agent",
                            "backend": "pinecone",
                            "embedding_model": "openai",
                            "max_memories": 5000,
                            "auto_consolidate": True
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute long-term memory operations"""
        self.logger.info(f"LTM Node {self.node_id} starting execution")
        
        inputs = context.get('inputs', {})
        config = self.config
        
        # Get operation parameters
        operation = inputs.get('operation', 'search')
        content = inputs.get('content', '')
        metadata = inputs.get('metadata', {})
        memory_id = inputs.get('memory_id')
        
        self.logger.debug(f"Operation: {operation}, Content: '{content[:50] if content else 'None'}...', Memory ID: {memory_id}")
        
        # Get or create vector store
        memory_key = config.get('memory_key', 'default')
        self.logger.debug(f"Using memory key: {memory_key}")
        vector_store = await self._get_or_create_store(memory_key, config)
        
        # Route to appropriate operation
        try:
            if operation == 'store':
                result = await self._store_memory(content, metadata, vector_store, config)
            elif operation == 'search' or operation == 'retrieve':
                result = await self._search_memories(content, vector_store, config)
            elif operation == 'delete':
                result = await self._delete_memory(memory_id, vector_store)
            elif operation == 'clear':
                result = await self._clear_memories(vector_store)
            elif operation == 'stats':
                result = await self._get_stats(vector_store)
            else:
                self.logger.warning(f"Unknown operation: {operation}")
                result = {
                    'result': {'success': False, 'error': f'Unknown operation: {operation}'},
                    'memories': []
                }
            
            self.logger.info(f"LTM operation '{operation}' completed successfully")
            return result
            
        except Exception as e:
            self.logger.error(f"LTM operation '{operation}' failed: {str(e)}", exc_info=True)
            return {
                'result': {'success': False, 'error': str(e)},
                'memories': []
            }
    
    async def _get_or_create_store(self, memory_key: str, config: Dict[str, Any]) -> UnifiedLocalVectorStore:
        """Get existing or create new vector store"""
        if memory_key not in self.vector_stores:
            backend = config.get('backend', 'local')
            self.logger.info(f"Creating new vector store with backend: {backend}")
            
            if backend == 'local' or backend == 'faiss':
                store = UnifiedLocalVectorStore(store_id=f"ltm_{memory_key}")
            # elif backend == 'pinecone':
            #     store = PineconeVectorStore()  # Would implement these
            # elif backend == 'weaviate':
            #     store = WeaviateVectorStore()
            # elif backend == 'chroma':
            #     store = ChromaVectorStore()
            else:
                # Fallback to local
                store = UnifiedLocalVectorStore(store_id=f"ltm_{memory_key}")
            
            await store.initialize(config)
            self.vector_stores[memory_key] = store
            self.logger.info(f"Vector store initialized for key: {memory_key}")
        else:
            self.logger.debug(f"Using existing vector store for key: {memory_key}")
        
        return self.vector_stores[memory_key]
    
    async def _store_memory(self, content: str, metadata: Dict[str, Any], 
                          store: UnifiedLocalVectorStore, config: Dict[str, Any]) -> Dict[str, Any]:
        """Store a memory item"""
        if not content:
            self.logger.warning("Store operation called without content")
            return {
                'result': {'success': False, 'error': 'Content is required'},
                'memories': []
            }
        
        self.logger.debug(f"Storing memory: '{content[:50]}...'")
        
        # Add timestamp if not present
        if 'timestamp' not in metadata:
            metadata['timestamp'] = datetime.utcnow().isoformat()
        
        # Calculate importance using base class method
        importance = self.calculate_importance(content, metadata, config)
        metadata['importance'] = importance
        
        # Check for consolidation if enabled
        if config.get('auto_consolidate', True):
            consolidation_threshold = config.get('consolidation_threshold', 0.85)
            similar_memories = await store.search(content, k=1, threshold=consolidation_threshold)
            
            if similar_memories:
                # Consolidate with existing memory
                existing = similar_memories[0]
                consolidated_content = f"{existing['content']}\n\nUpdate: {content}"
                consolidated_metadata = {**existing['metadata'], **metadata, 'consolidated': True}
                
                # Delete old and store consolidated
                await store.delete(existing['id'])
                memory_id = await store.add(consolidated_content, consolidated_metadata)
                
                return {
                    'result': {
                        'success': True,
                        'memory_id': memory_id,
                        'consolidated': True,
                        'original_id': existing['id']
                    },
                    'memories': []
                }
        
        # Store as new memory
        memory_id = await store.add(content, metadata)
        self.logger.info(f"Memory stored with ID: {memory_id}")
        
        return {
            'result': {
                'success': True,
                'memory_id': memory_id,
                'consolidated': False
            },
            'memories': []
        }
    
    async def _search_memories(self, query: str, store: UnifiedLocalVectorStore, 
                             config: Dict[str, Any]) -> Dict[str, Any]:
        """Search for similar memories"""
        if not query:
            self.logger.warning("Search operation called without query")
            return {
                'result': {'success': False, 'error': 'Query is required'},
                'memories': []
            }
        
        self.logger.debug(f"Searching memories for: '{query[:50]}...'")
        
        similarity_threshold = config.get('similarity_threshold', 0.7)
        max_results = min(config.get('max_results', 10), 50)
        
        # Updated to use UnifiedLocalVectorStore's search API
        memories = await store.search(query=query, k=max_results, threshold=similarity_threshold)
        
        # Use base class methods to enhance results
        memories = self.sort_by_relevance(memories, query)
        
        self.logger.info(f"Search returned {len(memories)} memories")
        
        return {
            'result': {
                'success': True,
                'query': query,
                'found': len(memories)
            },
            'memories': memories
        }
    
    async def _delete_memory(self, memory_id: str, store: UnifiedLocalVectorStore) -> Dict[str, Any]:
        """Delete a specific memory"""
        if not memory_id:
            return {
                'result': {'success': False, 'error': 'Memory ID is required'},
                'memories': []
            }
        
        success = await store.delete(memory_id)
        
        return {
            'result': {
                'success': success,
                'memory_id': memory_id,
                'message': 'Memory deleted' if success else 'Memory not found'
            },
            'memories': []
        }
    
    async def _clear_memories(self, store: UnifiedLocalVectorStore) -> Dict[str, Any]:
        """Clear all memories"""
        success = await store.clear()
        
        return {
            'result': {
                'success': success,
                'message': 'All memories cleared' if success else 'Failed to clear memories'
            },
            'memories': []
        }
    
    async def _get_stats(self, store: UnifiedLocalVectorStore) -> Dict[str, Any]:
        """Get memory statistics"""
        # For local store, we can access documents directly
        if isinstance(store, UnifiedLocalVectorStore):
            total_memories = len(store.documents)
            
            if total_memories > 0:
                # Calculate access statistics
                total_accesses = sum(doc['access_count'] for doc in store.documents.values())
                most_accessed = max(store.documents.values(), key=lambda x: x['access_count'])
                oldest = min(store.documents.values(), key=lambda x: x['created_at'])
                newest = max(store.documents.values(), key=lambda x: x['created_at'])
                
                stats = {
                    'total_memories': total_memories,
                    'total_accesses': total_accesses,
                    'avg_accesses': total_accesses / total_memories,
                    'most_accessed': {
                        'id': most_accessed['id'],
                        'content': most_accessed['content'][:100] + '...',
                        'access_count': most_accessed['access_count']
                    },
                    'oldest_memory': oldest['created_at'].isoformat(),
                    'newest_memory': newest['created_at'].isoformat()
                }
            else:
                stats = {
                    'total_memories': 0,
                    'message': 'No memories stored'
                }
        else:
            stats = {
                'message': 'Statistics not available for this backend'
            }
        
        return {
            'result': {'success': True, **stats},
            'memories': []
        }
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        memory_key = config.get('memory_key', 'default')
        backend = config.get('backend', 'local')
        
        return f'''
# Long-term memory configuration
ltm_config = {{
    "memory_key": "{memory_key}",
    "backend": "{backend}",
    "max_memories": {config.get('max_memories', 1000)},
    "similarity_threshold": {config.get('similarity_threshold', 0.7)},
    "auto_consolidate": {config.get('auto_consolidate', True)}
}}

# Store in long-term memory
store_result = await long_term_memory({{
    "operation": "store",
    "content": important_information,
    "metadata": {{
        "source": "conversation",
        "timestamp": datetime.utcnow().isoformat(),
        "importance": 0.8,
        "topics": extract_topics(important_information)
    }}
}}, {{"config": ltm_config}})

# Search long-term memory
search_result = await long_term_memory({{
    "operation": "search",
    "content": current_query,
}}, {{"config": ltm_config}})

# Use retrieved memories
if search_result["result"]["success"] and search_result["memories"]:
    relevant_context = []
    for memory in search_result["memories"]:
        if memory["similarity"] > 0.8:  # High relevance
            relevant_context.append({{
                "content": memory["content"],
                "metadata": memory["metadata"],
                "relevance": memory["similarity"]
            }})
    
    # Enhance response with long-term memory
    enhanced_response = generate_response_with_context(
        query=current_query,
        context=relevant_context,
        short_term_context=stm_context
    )
'''