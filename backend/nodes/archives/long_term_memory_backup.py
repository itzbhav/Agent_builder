"""
Long-Term Memory Node
=====================
Persistent memory storage with semantic search capabilities using vector databases.
"""

from typing import Dict, Any, List, Optional, Tuple
import json
import hashlib
from datetime import datetime, timedelta
import asyncio
from abc import ABC, abstractmethod
import numpy as np
import logging
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class VectorStore(ABC):
    """Abstract base class for vector storage backends"""
    
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]):
        """Initialize the vector store"""
        pass
    
    @abstractmethod
    async def add(self, text: str, metadata: Dict[str, Any], embedding: Optional[List[float]] = None) -> str:
        """Add a document to the store"""
        pass
    
    @abstractmethod
    async def search(self, query: str, limit: int = 5, threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        pass
    
    @abstractmethod
    async def delete(self, doc_id: str) -> bool:
        """Delete a document"""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all documents"""
        pass


class LocalVectorStore(VectorStore):
    """Simple local vector store implementation"""
    
    def __init__(self):
        self.documents = {}
        self.embeddings = {}
        self.faiss_index = None
        self.use_faiss = False
    
    async def initialize(self, config: Dict[str, Any]):
        """Initialize local store"""
        self.max_documents = config.get('max_memories', 1000)
        self.logger = logging.getLogger(f"ltm.localstore")
        
        # Try to initialize FAISS if available
        try:
            import faiss
            import numpy as np
            
            # Default embedding dimension (will be updated on first add)
            self.dimension = 384
            self.faiss_index = faiss.IndexFlatIP(self.dimension)  # Inner product for cosine similarity
            self.use_faiss = True
            self.logger.info(f"FAISS initialized with dimension {self.dimension}")
        except ImportError as e:
            self.use_faiss = False
            self.logger.warning(f"FAISS not available, using in-memory storage: {e}")
    
    async def add(self, text: str, metadata: Dict[str, Any], embedding: Optional[List[float]] = None) -> str:
        """Add document to local store"""
        # Generate ID
        doc_id = hashlib.md5(f"{text}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]
        
        if hasattr(self, 'logger'):
            self.logger.debug(f"Adding document {doc_id}: '{text[:50]}...'")
        
        # Store document
        self.documents[doc_id] = {
            'id': doc_id,
            'content': text,
            'metadata': metadata,
            'created_at': datetime.utcnow(),
            'access_count': 0,
            'index_position': len(self.documents)  # Track position in FAISS index
        }
        
        # Generate or use provided embedding
        if not embedding:
            embedding = await self._generate_embedding(text)
        
        # Store embedding
        if self.use_faiss:
            try:
                import faiss
                import numpy as np
                
                # Check dimension and recreate index if needed
                if len(embedding) != self.dimension:
                    self.dimension = len(embedding)
                    # Recreate index with new dimension
                    old_index = self.faiss_index
                    self.faiss_index = faiss.IndexFlatIP(self.dimension)
                    
                    # Re-add existing embeddings if any
                    if old_index and old_index.ntotal > 0:
                        # Need to rebuild from stored embeddings
                        for doc in self.documents.values():
                            if doc['id'] != doc_id and doc['id'] in self.embeddings:
                                vec = np.array(self.embeddings[doc['id']], dtype='float32').reshape(1, -1)
                                faiss.normalize_L2(vec)
                                self.faiss_index.add(vec)
                
                # Add new embedding to FAISS
                embedding_vec = np.array(embedding, dtype='float32').reshape(1, -1)
                faiss.normalize_L2(embedding_vec)  # Normalize for cosine similarity
                self.faiss_index.add(embedding_vec)
                
                # Store embedding for reference
                self.embeddings[doc_id] = embedding
                
                if hasattr(self, 'logger'):
                    self.logger.debug(f"Document {doc_id} added to FAISS index")
            except Exception as e:
                if hasattr(self, 'logger'):
                    self.logger.warning(f"Failed to add to FAISS, using fallback: {e}")
                # Fallback to regular storage
                self.embeddings[doc_id] = embedding
        else:
            self.embeddings[doc_id] = embedding
        
        # Manage capacity
        if len(self.documents) > self.max_documents:
            # Remove oldest documents
            sorted_docs = sorted(self.documents.items(), key=lambda x: x[1]['created_at'])
            for doc_id, _ in sorted_docs[:len(self.documents) - self.max_documents]:
                del self.documents[doc_id]
                del self.embeddings[doc_id]
        
        return doc_id
    
    async def search(self, query: str, limit: int = 5, threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Search using FAISS or fallback to simple matching"""
        if hasattr(self, 'logger'):
            self.logger.debug(f"Searching for: '{query[:50]}...', limit={limit}, threshold={threshold}")
        
        if self.use_faiss and self.faiss_index and self.faiss_index.ntotal > 0:
            try:
                import faiss
                import numpy as np
                
                # Generate query embedding
                query_embedding = await self._generate_embedding(query)
                query_vec = np.array(query_embedding, dtype='float32').reshape(1, -1)
                faiss.normalize_L2(query_vec)
                
                # Search in FAISS
                scores, indices = self.faiss_index.search(query_vec, min(limit, self.faiss_index.ntotal))
                
                results = []
                # Map indices to documents
                doc_list = list(self.documents.values())
                
                for score, idx in zip(scores[0], indices[0]):
                    if idx != -1 and score >= threshold:
                        # Find document by index position
                        for doc_id, doc in self.documents.items():
                            if doc.get('index_position') == idx:
                                doc['access_count'] += 1
                                results.append({
                                    'id': doc_id,
                                    'content': doc['content'],
                                    'metadata': doc['metadata'],
                                    'similarity': float(score),
                                    'created_at': doc['created_at'].isoformat()
                                })
                                break
                
                if hasattr(self, 'logger'):
                    self.logger.debug(f"FAISS search returned {len(results)} results")
                return results
            except Exception as e:
                if hasattr(self, 'logger'):
                    self.logger.warning(f"FAISS search failed, using fallback: {e}")
                # Fallback to simple search
                pass
        
        # Fallback: Simple text matching
        query_lower = query.lower()
        results = []
        
        for doc_id, doc in self.documents.items():
            # Simple similarity based on keyword matching
            content_lower = doc['content'].lower()
            words_in_common = len(set(query_lower.split()) & set(content_lower.split()))
            similarity = words_in_common / max(len(query_lower.split()), 1)
            
            if similarity >= threshold * 0.1:  # Adjusted threshold for simple matching
                doc['access_count'] += 1
                results.append({
                    'id': doc_id,
                    'content': doc['content'],
                    'metadata': doc['metadata'],
                    'similarity': similarity,
                    'created_at': doc['created_at'].isoformat()
                })
        
        # Sort by similarity and return top results
        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:limit]
    
    async def delete(self, doc_id: str) -> bool:
        """Delete a document"""
        if doc_id in self.documents:
            del self.documents[doc_id]
            del self.embeddings[doc_id]
            return True
        return False
    
    async def clear(self) -> bool:
        """Clear all documents"""
        self.documents.clear()
        self.embeddings.clear()
        return True
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate an embedding vector using sentence-transformers or fallback"""
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np
            
            # Create or get cached model
            if not hasattr(self, '_embedding_model'):
                self._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            # Generate embedding
            embedding = self._embedding_model.encode(text, convert_to_numpy=True)
            
            # Normalize and return
            norm = np.linalg.norm(embedding)
            return (embedding / norm).tolist()
        except ImportError:
            # Fallback to simulated embedding
            return self._simulate_embedding(text)
    
    def _simulate_embedding(self, text: str) -> List[float]:
        """Simulate an embedding vector (placeholder)"""
        # In real implementation, would use actual embedding model
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        # Generate deterministic pseudo-random vector
        import random
        random.seed(hash_val)
        return [random.random() for _ in range(384)]  # Typical embedding size


class LongTermMemoryNode(BaseNode):
    """
    Long-term memory node for persistent storage and retrieval of information across sessions.
    Supports vector databases for semantic search and memory consolidation.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.vector_stores = {}  # memory_key -> vector_store
    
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
    
    async def _get_or_create_store(self, memory_key: str, config: Dict[str, Any]) -> VectorStore:
        """Get existing or create new vector store"""
        if memory_key not in self.vector_stores:
            backend = config.get('backend', 'local')
            self.logger.info(f"Creating new vector store with backend: {backend}")
            
            if backend == 'local' or backend == 'faiss':
                store = LocalVectorStore()  # LocalVectorStore now auto-uses FAISS if available
            # elif backend == 'pinecone':
            #     store = PineconeVectorStore()  # Would implement these
            # elif backend == 'weaviate':
            #     store = WeaviateVectorStore()
            # elif backend == 'chroma':
            #     store = ChromaVectorStore()
            else:
                # Fallback to local
                store = LocalVectorStore()
            
            await store.initialize(config)
            self.vector_stores[memory_key] = store
            self.logger.info(f"Vector store initialized for key: {memory_key}")
        else:
            self.logger.debug(f"Using existing vector store for key: {memory_key}")
        
        return self.vector_stores[memory_key]
    
    async def _store_memory(self, content: str, metadata: Dict[str, Any], 
                          store: VectorStore, config: Dict[str, Any]) -> Dict[str, Any]:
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
        
        # Check for consolidation if enabled
        if config.get('auto_consolidate', True):
            consolidation_threshold = config.get('consolidation_threshold', 0.85)
            similar_memories = await store.search(content, limit=1, threshold=consolidation_threshold)
            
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
    
    async def _search_memories(self, query: str, store: VectorStore, 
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
        
        memories = await store.search(query, limit=max_results, threshold=similarity_threshold)
        self.logger.info(f"Search returned {len(memories)} memories")
        
        return {
            'result': {
                'success': True,
                'query': query,
                'found': len(memories)
            },
            'memories': memories
        }
    
    async def _delete_memory(self, memory_id: str, store: VectorStore) -> Dict[str, Any]:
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
    
    async def _clear_memories(self, store: VectorStore) -> Dict[str, Any]:
        """Clear all memories"""
        success = await store.clear()
        
        return {
            'result': {
                'success': success,
                'message': 'All memories cleared' if success else 'Failed to clear memories'
            },
            'memories': []
        }
    
    async def _get_stats(self, store: VectorStore) -> Dict[str, Any]:
        """Get memory statistics"""
        # For local store, we can access documents directly
        if isinstance(store, LocalVectorStore):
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