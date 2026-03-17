"""
Unified Vector Store Implementation
====================================
Consolidated vector storage functionality to eliminate duplication
across memory nodes.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import hashlib
import logging
from abc import ABC, abstractmethod


class UnifiedLocalVectorStore:
    """
    Unified local vector store implementation with FAISS support.
    Eliminates duplicate vector storage code across memory nodes.
    """
    
    def __init__(self, store_id: str = "default"):
        self.store_id = store_id
        self.logger = logging.getLogger(f"vectorstore.{store_id}")
        self.documents = {}
        self.embeddings = {}
        self.metadata_index = {}
        self.faiss_index = None
        self.use_faiss = False
        self.dimension = 384  # Default embedding dimension
        self.max_documents = 1000
        self.initialized = False
        
    async def initialize(self, config: Dict[str, Any] = None) -> None:
        """
        Initialize the vector store with configuration.
        
        Args:
            config: Configuration dictionary with options like max_memories, dimension
        """
        if config:
            self.max_documents = config.get('max_memories', config.get('max_documents', 1000))
            self.dimension = config.get('embedding_dimension', 384)
        
        # Try to initialize FAISS if available
        try:
            import faiss
            import numpy as np
            
            self.faiss_index = faiss.IndexFlatIP(self.dimension)
            self.use_faiss = True
            self.logger.info(f"FAISS initialized with dimension {self.dimension}")
        except ImportError:
            self.use_faiss = False
            self.logger.warning("FAISS not available, using in-memory cosine similarity")
        
        self.initialized = True
        self.logger.info(f"Vector store '{self.store_id}' initialized with max_documents={self.max_documents}")
    
    async def add(self, 
                  text: str, 
                  metadata: Optional[Dict[str, Any]] = None,
                  embedding: Optional[List[float]] = None,
                  doc_id: Optional[str] = None) -> str:
        """
        Add a document to the vector store.
        
        Args:
            text: Document text
            metadata: Optional metadata
            embedding: Optional pre-computed embedding
            doc_id: Optional document ID (will generate if not provided)
            
        Returns:
            Document ID
        """
        if not self.initialized:
            await self.initialize()
        
        # Generate or use provided ID
        if not doc_id:
            doc_id = self._generate_id(text)
        
        # Generate embedding if not provided
        if not embedding:
            embedding = await self._generate_embedding(text)
        
        # Validate embedding dimension
        if len(embedding) != self.dimension:
            self.logger.warning(f"Embedding dimension mismatch: got {len(embedding)}, expected {self.dimension}")
            # Resize embedding
            embedding = self._resize_embedding(embedding, self.dimension)
        
        # Store document
        self.documents[doc_id] = {
            'id': doc_id,
            'content': text,
            'metadata': metadata or {},
            'created_at': datetime.utcnow(),
            'access_count': 0,
            'embedding_index': len(self.documents)  # Position in FAISS index
        }
        
        # Store embedding
        self.embeddings[doc_id] = embedding
        
        # Update metadata index for filtering
        if metadata:
            for key, value in metadata.items():
                if key not in self.metadata_index:
                    self.metadata_index[key] = {}
                if value not in self.metadata_index[key]:
                    self.metadata_index[key][value] = set()
                self.metadata_index[key][value].add(doc_id)
        
        # Add to FAISS index if available
        if self.use_faiss:
            await self._add_to_faiss(embedding, doc_id)
        
        # Manage capacity
        await self._manage_capacity()
        
        self.logger.debug(f"Added document {doc_id}: '{text[:50]}...'")
        return doc_id
    
    async def search(self, 
                    query: str = None,
                    query_embedding: List[float] = None,
                    k: int = 10,
                    filter: Optional[Dict[str, Any]] = None,
                    threshold: float = 0.0) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query: Query text (will be embedded)
            query_embedding: Pre-computed query embedding
            k: Number of results to return
            filter: Metadata filters to apply
            threshold: Minimum similarity threshold
            
        Returns:
            List of search results with scores
        """
        if not self.initialized:
            await self.initialize()
        
        if not query and not query_embedding:
            # Return recent documents if no query
            return self._get_recent_documents(k, filter)
        
        # Generate query embedding if needed
        if not query_embedding and query:
            query_embedding = await self._generate_embedding(query)
        
        # Resize if needed
        if len(query_embedding) != self.dimension:
            query_embedding = self._resize_embedding(query_embedding, self.dimension)
        
        # Apply metadata filters
        candidate_ids = None
        if filter:
            candidate_ids = self._apply_filters(filter)
            if not candidate_ids:
                return []
        
        # Search using FAISS or fallback
        if self.use_faiss and self.faiss_index and self.faiss_index.ntotal > 0:
            results = await self._search_faiss(query_embedding, k, candidate_ids, threshold)
        else:
            results = await self._search_cosine(query_embedding, k, candidate_ids, threshold)
        
        # Update access counts
        for result in results:
            doc_id = result['id']
            if doc_id in self.documents:
                self.documents[doc_id]['access_count'] += 1
        
        return results
    
    async def _add_to_faiss(self, embedding: List[float], doc_id: str) -> None:
        """Add embedding to FAISS index"""
        try:
            import faiss
            import numpy as np
            
            # Check if we need to resize the index
            if self.faiss_index.d != len(embedding):
                self.logger.info(f"Resizing FAISS index from {self.faiss_index.d} to {len(embedding)} dimensions")
                self.dimension = len(embedding)
                old_index = self.faiss_index
                self.faiss_index = faiss.IndexFlatIP(self.dimension)
                
                # Re-add existing embeddings
                for existing_id, existing_emb in self.embeddings.items():
                    if existing_id != doc_id:
                        resized_emb = self._resize_embedding(existing_emb, self.dimension)
                        vec = np.array(resized_emb, dtype='float32').reshape(1, -1)
                        faiss.normalize_L2(vec)
                        self.faiss_index.add(vec)
            
            # Add new embedding
            vec = np.array(embedding, dtype='float32').reshape(1, -1)
            faiss.normalize_L2(vec)  # Normalize for cosine similarity
            self.faiss_index.add(vec)
            
        except Exception as e:
            self.logger.warning(f"Failed to add to FAISS: {e}")
    
    async def _search_faiss(self, 
                          query_embedding: List[float], 
                          k: int,
                          candidate_ids: Optional[set] = None,
                          threshold: float = 0.0) -> List[Dict[str, Any]]:
        """Search using FAISS index"""
        try:
            import faiss
            import numpy as np
            
            # Prepare query vector
            query_vec = np.array(query_embedding, dtype='float32').reshape(1, -1)
            faiss.normalize_L2(query_vec)
            
            # Search more than k to account for filtering
            search_k = min(k * 3, self.faiss_index.ntotal) if candidate_ids else k
            distances, indices = self.faiss_index.search(query_vec, search_k)
            
            results = []
            doc_list = list(self.documents.values())
            
            for dist, idx in zip(distances[0], indices[0]):
                if idx < 0 or idx >= len(doc_list):
                    continue
                
                doc = doc_list[idx]
                doc_id = doc['id']
                
                # Apply filters
                if candidate_ids and doc_id not in candidate_ids:
                    continue
                
                # Apply threshold
                similarity = float(dist)  # FAISS IndexFlatIP returns inner product as similarity
                if similarity < threshold:
                    continue
                
                results.append({
                    'id': doc_id,
                    'content': doc['content'],
                    'metadata': doc['metadata'],
                    'score': similarity,
                    'created_at': doc['created_at'].isoformat()
                })
                
                if len(results) >= k:
                    break
            
            return results
            
        except Exception as e:
            self.logger.warning(f"FAISS search failed, falling back: {e}")
            return await self._search_cosine(query_embedding, k, candidate_ids, threshold)
    
    async def _search_cosine(self, 
                           query_embedding: List[float], 
                           k: int,
                           candidate_ids: Optional[set] = None,
                           threshold: float = 0.0) -> List[Dict[str, Any]]:
        """Fallback search using cosine similarity"""
        similarities = []
        
        for doc_id, doc in self.documents.items():
            # Apply filters
            if candidate_ids and doc_id not in candidate_ids:
                continue
            
            if doc_id not in self.embeddings:
                continue
            
            doc_embedding = self.embeddings[doc_id]
            similarity = self._cosine_similarity(query_embedding, doc_embedding)
            
            if similarity >= threshold:
                similarities.append((similarity, doc_id, doc))
        
        # Sort by similarity and get top k
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        results = []
        for similarity, doc_id, doc in similarities[:k]:
            results.append({
                'id': doc_id,
                'content': doc['content'],
                'metadata': doc['metadata'],
                'score': similarity,
                'created_at': doc['created_at'].isoformat()
            })
        
        return results
    
    def _apply_filters(self, filters: Dict[str, Any]) -> set:
        """Apply metadata filters to get candidate document IDs"""
        if not filters or not self.metadata_index:
            return set(self.documents.keys())
        
        candidate_sets = []
        for key, value in filters.items():
            if key in self.metadata_index and value in self.metadata_index[key]:
                candidate_sets.append(self.metadata_index[key][value])
        
        if not candidate_sets:
            return set()
        
        # Intersection of all filter results
        result = candidate_sets[0]
        for s in candidate_sets[1:]:
            result = result.intersection(s)
        
        return result
    
    def _get_recent_documents(self, k: int, filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Get recent documents when no query is provided"""
        docs = list(self.documents.values())
        
        # Apply filters
        if filter:
            candidate_ids = self._apply_filters(filter)
            docs = [d for d in docs if d['id'] in candidate_ids]
        
        # Sort by creation time
        docs.sort(key=lambda x: x['created_at'], reverse=True)
        
        results = []
        for doc in docs[:k]:
            results.append({
                'id': doc['id'],
                'content': doc['content'],
                'metadata': doc['metadata'],
                'score': 0.0,  # No similarity score for recent docs
                'created_at': doc['created_at'].isoformat()
            })
        
        return results
    
    async def _manage_capacity(self) -> None:
        """Remove old documents if over capacity"""
        if len(self.documents) <= self.max_documents:
            return
        
        # Sort by creation time and importance
        docs_to_remove = []
        for doc_id, doc in self.documents.items():
            importance = doc.get('metadata', {}).get('importance', 0.5)
            # Keep important documents
            if importance < 0.8:
                docs_to_remove.append((doc['created_at'], importance, doc_id))
        
        # Sort by creation time (oldest first) and importance (lowest first)
        docs_to_remove.sort(key=lambda x: (x[1], x[0]))
        
        # Remove oldest/least important documents
        remove_count = len(self.documents) - self.max_documents
        for _, _, doc_id in docs_to_remove[:remove_count]:
            self._remove_document(doc_id)
    
    def _remove_document(self, doc_id: str) -> None:
        """Remove a document from all indexes"""
        if doc_id in self.documents:
            # Remove from metadata index
            doc = self.documents[doc_id]
            if 'metadata' in doc:
                for key, value in doc['metadata'].items():
                    if key in self.metadata_index and value in self.metadata_index[key]:
                        self.metadata_index[key][value].discard(doc_id)
            
            # Remove from main storage
            del self.documents[doc_id]
            
        if doc_id in self.embeddings:
            del self.embeddings[doc_id]
        
        self.logger.debug(f"Removed document {doc_id}")
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text.
        This is a placeholder - in production, use actual embedding models.
        """
        # Simple hash-based pseudo-embedding for testing
        text_hash = hashlib.sha256(text.encode()).digest()
        embedding = []
        
        for i in range(0, min(len(text_hash), 48), 3):
            if i + 2 < len(text_hash):
                value = (text_hash[i] + text_hash[i+1] + text_hash[i+2]) / 765.0
                embedding.append(value)
        
        # Pad to target dimension
        while len(embedding) < self.dimension:
            embedding.append((len(embedding) % 256) / 256.0)
        
        # Truncate if too long
        embedding = embedding[:self.dimension]
        
        return embedding
    
    def _resize_embedding(self, embedding: List[float], target_dim: int) -> List[float]:
        """Resize embedding to target dimension"""
        if len(embedding) == target_dim:
            return embedding
        elif len(embedding) < target_dim:
            # Pad with zeros
            return embedding + [0.0] * (target_dim - len(embedding))
        else:
            # Truncate
            return embedding[:target_dim]
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        import math
        
        if len(vec1) != len(vec2):
            vec2 = self._resize_embedding(vec2, len(vec1))
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _generate_id(self, text: str) -> str:
        """Generate unique ID for a document"""
        base = f"{text[:100]}:{datetime.utcnow().isoformat()}"
        return hashlib.md5(base.encode()).hexdigest()[:12]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        return {
            'store_id': self.store_id,
            'document_count': len(self.documents),
            'embedding_count': len(self.embeddings),
            'max_capacity': self.max_documents,
            'use_faiss': self.use_faiss,
            'dimension': self.dimension,
            'metadata_keys': list(self.metadata_index.keys()),
            'initialized': self.initialized
        }
    
    async def delete(self, doc_id: str) -> bool:
        """Delete a document by ID"""
        if doc_id in self.documents:
            self._remove_document(doc_id)
            self.logger.info(f"Deleted document {doc_id} from store {self.store_id}")
            return True
        return False
    
    async def clear(self) -> None:
        """Clear all documents from the store"""
        self.documents.clear()
        self.embeddings.clear()
        self.metadata_index.clear()
        
        if self.use_faiss and self.faiss_index:
            try:
                import faiss
                self.faiss_index = faiss.IndexFlatIP(self.dimension)
            except:
                pass
        
        self.logger.info(f"Cleared vector store '{self.store_id}'")