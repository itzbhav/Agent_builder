"""
RAG (Retrieval Augmented Generation) Nodes
==========================================
Nodes for implementing RAG systems with document retrieval and knowledge bases.
"""

from typing import Dict, Any, List
import json
import logging
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class RAGRetrieverNode(BaseNode):
    """Retrieves relevant documents using RAG (Retrieval-Augmented Generation)"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="rag_retriever",
            name="RAG Retriever",
            category=NodeCategory.AGENT_CORE,
            description="Retrieves relevant documents and context using vector similarity search",
            icon="🧠",
            inputs=[
                NodePort(
                    id="query",
                    name="Query",
                    type="string",
                    required=True,
                    description="Search query or question"
                ),
                NodePort(
                    id="documents",
                    name="Documents",
                    type="array",
                    required=False,
                    description="Documents to index (for initialization)"
                ),
                NodePort(
                    id="embeddings",
                    name="Embeddings",
                    type="object",
                    required=False,
                    description="Pre-computed embeddings"
                )
            ],
            outputs=[
                NodePort(
                    id="results",
                    name="Retrieved Documents",
                    type="array",
                    description="Relevant documents with scores"
                ),
                NodePort(
                    id="context",
                    name="Combined Context",
                    type="string",
                    description="Combined text context for LLM"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "vector_store": {
                            "type": "string",
                            "enum": ["chromadb", "faiss", "pinecone", "weaviate", "in_memory"],
                            "default": "in_memory",
                            "title": "Vector Store Type",
                            "description": "chromadb: Local persistent, faiss: Fast similarity, pinecone: Cloud managed, weaviate: GraphQL API, in_memory: Quick testing"
                        },
                        "embedding_model": {
                            "type": "string",
                            "enum": ["openai", "sentence-transformers", "cohere", "huggingface"],
                            "default": "sentence-transformers",
                            "title": "Embedding Model",
                            "description": "sentence-transformers: Fast local, openai: High quality, cohere: Multilingual, huggingface: Custom models"
                        },
                        "model_name": {
                            "type": "string",
                            "default": "multi-qa-mpnet-base-dot-v1",
                            "title": "Specific Model Name",
                            "description": "For sentence-transformers: multi-qa-mpnet-base-dot-v1 (retrieval), all-MiniLM-L6-v2 (general)"
                        },
                        "chunk_size": {
                            "type": "integer",
                            "default": 250,
                            "minimum": 50,
                            "maximum": 2000,
                            "title": "Chunk Size (tokens)",
                            "description": "Smaller chunks (128-256) for facts, larger chunks (256-512) for concepts. 250 tokens ≈ 1000 characters"
                        },
                        "chunk_overlap": {
                            "type": "integer",
                            "default": 50,
                            "minimum": 0,
                            "maximum": 200,
                            "title": "Chunk Overlap (tokens)",
                            "description": "Recommended: 10-20% of chunk size. 50 tokens for 250-token chunks (20%)"
                        },
                        "chunking_strategy": {
                            "type": "string",
                            "enum": ["fixed", "semantic", "by_similarity", "recursive"],
                            "default": "recursive",
                            "title": "Chunking Strategy",
                            "description": "fixed: Simple splits, semantic: Meaning-based, by_similarity: ML-based, recursive: Structure-aware"
                        },
                        "top_k": {
                            "type": "integer",
                            "default": 5,
                            "minimum": 1,
                            "maximum": 20,
                            "title": "Number of Results",
                            "description": "How many relevant chunks to retrieve (1-5 for focused, 5-10 for comprehensive)"
                        },
                        "similarity_threshold": {
                            "type": "number",
                            "default": 0.7,
                            "minimum": 0.3,
                            "maximum": 0.95,
                            "title": "Minimum Similarity Score",
                            "description": "Higher = more relevant but fewer results (0.7-0.8 recommended)"
                        },
                        "rerank": {
                            "type": "boolean",
                            "default": False,
                            "title": "Enable Re-ranking",
                            "description": "Apply additional ranking to improve result quality"
                        },
                        "hybrid_search": {
                            "type": "boolean", 
                            "default": False,
                            "title": "Hybrid Search (Vector + Keyword)",
                            "description": "Combine semantic and keyword search for better domain-specific retrieval"
                        },
                        "max_tokens_per_chunk": {
                            "type": "integer",
                            "default": 512,
                            "minimum": 64,
                            "maximum": 2048,
                            "title": "Max Tokens per Chunk",
                            "description": "Must fit within embedding model limits (512 for most models)"
                        },
                        "preserve_metadata": {
                            "type": "boolean",
                            "default": True,
                            "title": "Preserve Source Metadata",
                            "description": "Keep document source, title, and other metadata with chunks"
                        }
                    },
                    "required": ["chunk_size", "top_k"]
                },
                examples=[
                    {
                        "name": "Fact-Based QA",
                        "description": "Optimized for precise fact retrieval",
                        "config": {
                            "vector_store": "in_memory",
                            "embedding_model": "sentence-transformers",
                            "model_name": "multi-qa-mpnet-base-dot-v1",
                            "chunk_size": 128,
                            "chunk_overlap": 20,
                            "chunking_strategy": "fixed",
                            "top_k": 3,
                            "similarity_threshold": 0.8,
                            "hybrid_search": True
                        }
                    },
                    {
                        "name": "Conceptual Understanding",
                        "description": "Optimized for broader context and concepts",
                        "config": {
                            "vector_store": "chromadb",
                            "embedding_model": "openai",
                            "chunk_size": 512,
                            "chunk_overlap": 100,
                            "chunking_strategy": "semantic",
                            "top_k": 5,
                            "similarity_threshold": 0.7,
                            "rerank": True
                        }
                    },
                    {
                        "name": "Production Setup",
                        "description": "Scalable configuration with re-ranking",
                        "config": {
                            "vector_store": "pinecone",
                            "embedding_model": "cohere",
                            "chunk_size": 250,
                            "chunk_overlap": 50,
                            "chunking_strategy": "recursive",
                            "top_k": 8,
                            "similarity_threshold": 0.75,
                            "rerank": True,
                            "hybrid_search": True,
                            "preserve_metadata": True
                        }
                    }
                ],
                defaults={
                    "vector_store": "in_memory",
                    "embedding_model": "sentence-transformers",
                    "model_name": "multi-qa-mpnet-base-dot-v1",
                    "chunk_size": 250,
                    "chunk_overlap": 50,
                    "chunking_strategy": "recursive",
                    "top_k": 5,
                    "similarity_threshold": 0.7,
                    "rerank": False,
                    "hybrid_search": False,
                    "max_tokens_per_chunk": 512,
                    "preserve_metadata": True
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute RAG document retrieval with vector similarity search"""
        import numpy as np
        from typing import List, Dict, Tuple
        import re
        
        self.logger.info(f"RAG Node {self.node_id} starting execution")
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        raw_query = inputs.get('query', '')
        documents = inputs.get('documents', [])
        pre_embeddings = inputs.get('embeddings', {})
        
        # Ensure query is a string
        query = str(raw_query) if raw_query is not None else ''
        self.logger.debug(f"Query: '{query[:100]}...' | Documents: {len(documents)} | Pre-embeddings: {bool(pre_embeddings)}")
        
        if not query and not documents:
            self.logger.warning("No query provided and no documents to index")
            return {
                'results': [],
                'context': '',
                'error': 'No query provided'
            }
        
        # Get configuration
        vector_store = self.config.get('vector_store', 'in_memory')
        embedding_model = self.config.get('embedding_model', 'sentence-transformers')
        model_name = self.config.get('model_name', 'multi-qa-mpnet-base-dot-v1')
        chunk_size = self.config.get('chunk_size', 250)
        chunk_overlap = self.config.get('chunk_overlap', 50)
        chunking_strategy = self.config.get('chunking_strategy', 'recursive')
        top_k = self.config.get('top_k', 5)
        similarity_threshold = self.config.get('similarity_threshold', 0.7)
        rerank = self.config.get('rerank', False)
        hybrid_search = self.config.get('hybrid_search', False)
        preserve_metadata = self.config.get('preserve_metadata', True)
        
        self.logger.info(f"Config: vector_store={vector_store}, model={embedding_model}/{model_name}, top_k={top_k}")
        
        try:
            # Initialize or get document store from context
            store_key = f'rag_store_{self.node_id}'
            if store_key not in context:
                self.logger.info(f"Initializing new document store with {vector_store}")
                # Initialize based on vector store type
                if vector_store == 'faiss':
                    context[store_key] = await self._initialize_faiss_store(embedding_model, model_name)
                    self.logger.info(f"FAISS store initialized successfully")
                else:
                    context[store_key] = {
                        'chunks': [],
                        'embeddings': [],
                        'metadata': [],
                        'keyword_index': {}
                    }
                    self.logger.info(f"In-memory store initialized")
            else:
                self.logger.debug(f"Using existing document store with {len(context[store_key].get('chunks', []))} chunks")
            
            document_store = context[store_key]
            
            # Index new documents if provided
            if documents:
                self.logger.info(f"Indexing {len(documents)} new documents")
                await self._index_documents(
                    documents, document_store, chunk_size, chunk_overlap,
                    chunking_strategy, preserve_metadata, embedding_model, model_name
                )
                self.logger.info(f"Document indexing complete. Total chunks: {len(document_store.get('chunks', []))}")
            
            # Use pre-computed embeddings if provided
            if pre_embeddings:
                document_store['embeddings'].extend(pre_embeddings.get('vectors', []))
                document_store['chunks'].extend(pre_embeddings.get('texts', []))
                document_store['metadata'].extend(pre_embeddings.get('metadata', []))
            
            if not document_store.get('chunks'):
                self.logger.warning("No documents indexed in store")
                return {
                    'results': [],
                    'context': '',
                    'error': 'No documents indexed'
                }
            
            # Generate query embedding
            if query:
                self.logger.debug(f"Generating embedding for query: '{query[:50]}...'")
                query_embedding = await self._generate_embedding(query, embedding_model, model_name)
                self.logger.debug(f"Query embedding generated, dimension: {len(query_embedding)}")
            else:
                query_embedding = None
            
            # Perform retrieval
            if query and query_embedding:
                if hybrid_search:
                    self.logger.info(f"Performing hybrid search (vector + keyword)")
                    results = await self._hybrid_search(
                        query, query_embedding, document_store, top_k, similarity_threshold
                    )
                else:
                    self.logger.info(f"Performing vector search")
                    results = await self._vector_search(
                        query_embedding, document_store, top_k, similarity_threshold
                    )
                self.logger.info(f"Search returned {len(results)} results")
            else:
                results = []
            
            # Apply re-ranking if enabled
            if rerank and results:
                results = await self._rerank_results(query, results)
            
            # Generate combined context
            combined_context = self._generate_context(results)
            
            response = {
                'results': results,
                'context': combined_context,
                'query': query,
                'num_results': len(results),
                'config': {
                    'top_k': top_k,
                    'similarity_threshold': similarity_threshold,
                    'hybrid_search': hybrid_search,
                    'rerank': rerank
                }
            }
            
            self.logger.info(f"RAG execution complete. Results: {len(results)}, Context length: {len(combined_context)}")
            return response
            
        except Exception as e:
            self.logger.error(f"RAG retrieval failed: {str(e)}", exc_info=True)
            return {
                'results': [],
                'context': '',
                'error': f'RAG retrieval failed: {str(e)}',
                'query': query
            }
    
    async def _index_documents(self, documents: List[Dict], store: Dict, 
                             chunk_size: int, chunk_overlap: int, 
                             strategy: str, preserve_metadata: bool,
                             embedding_model: str, model_name: str):
        """Index documents into the vector store"""
        use_faiss = 'faiss_index' in store
        self.logger.debug(f"Indexing documents, use_faiss={use_faiss}, strategy={strategy}")
        
        for doc in documents:
            text = doc.get('text', doc.get('content', ''))
            metadata = doc.get('metadata', {}) if preserve_metadata else {}
            
            # Add document-level metadata
            if preserve_metadata:
                metadata.update({
                    'source': doc.get('source', 'unknown'),
                    'title': doc.get('title', ''),
                    'doc_id': doc.get('id', len(store['chunks']))
                })
            
            # Chunk the document
            chunks = self._chunk_text(text, chunk_size, chunk_overlap, strategy)
            self.logger.debug(f"Document chunked into {len(chunks)} chunks")
            
            # Generate embeddings for chunks
            for i, chunk in enumerate(chunks):
                if len(chunk.strip()) < 10:  # Skip very short chunks
                    continue
                    
                embedding = await self._generate_embedding(chunk, embedding_model, model_name)
                
                chunk_metadata = metadata.copy() if preserve_metadata else {}
                chunk_metadata.update({
                    'chunk_index': i,
                    'chunk_length': len(chunk),
                    'chunk_start': i * (chunk_size - chunk_overlap)
                })
                
                # Add to store
                store['chunks'].append(chunk)
                store['metadata'].append(chunk_metadata)
                
                if use_faiss:
                    # Add to FAISS index
                    try:
                        import faiss
                        import numpy as np
                        
                        # Normalize embedding for cosine similarity
                        embedding_vec = np.array(embedding, dtype='float32').reshape(1, -1)
                        faiss.normalize_L2(embedding_vec)
                        store['faiss_index'].add(embedding_vec)
                    except Exception:
                        # If FAISS fails, store embedding normally
                        if 'embeddings' not in store:
                            store['embeddings'] = []
                        store['embeddings'].append(embedding)
                else:
                    # Regular storage
                    if 'embeddings' not in store:
                        store['embeddings'] = []
                    store['embeddings'].append(embedding)
                
                # Build keyword index for hybrid search
                keywords = self._extract_keywords(chunk)
                for keyword in keywords:
                    if keyword not in store['keyword_index']:
                        store['keyword_index'][keyword] = []
                    store['keyword_index'][keyword].append(len(store['chunks']) - 1)
    
    def _chunk_text(self, text: str, chunk_size: int, chunk_overlap: int, strategy: str) -> List[str]:
        """Chunk text using specified strategy"""
        if strategy == 'fixed':
            # Simple fixed-size chunking
            chunks = []
            for i in range(0, len(text), chunk_size - chunk_overlap):
                chunk = text[i:i + chunk_size]
                if chunk.strip():
                    chunks.append(chunk)
            return chunks
            
        elif strategy == 'sentence':
            # Sentence-based chunking
            import re
            sentences = re.split(r'[.!?]+', text)
            chunks = []
            current_chunk = ""
            
            for sentence in sentences:
                if len(current_chunk + sentence) > chunk_size:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    current_chunk += sentence + ". "
            
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            return chunks
            
        else:  # recursive (default)
            # Recursive text splitting
            chunks = []
            separators = ['\n\n', '\n', '. ', ' ', '']
            
            def split_recursive(text: str, separators: List[str], chunk_size: int) -> List[str]:
                if len(text) <= chunk_size:
                    return [text] if text.strip() else []
                
                if not separators:
                    return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
                
                separator = separators[0]
                parts = text.split(separator)
                
                result = []
                current = ""
                
                for part in parts:
                    if len(current + separator + part) <= chunk_size:
                        current += separator + part if current else part
                    else:
                        if current:
                            result.append(current)
                        if len(part) > chunk_size:
                            result.extend(split_recursive(part, separators[1:], chunk_size))
                        else:
                            current = part
                
                if current:
                    result.append(current)
                
                return result
            
            return split_recursive(text, separators, chunk_size)
    
    async def _generate_embedding(self, text: str, model_type: str, model_name: str) -> List[float]:
        """Generate embedding for text using specified model"""
        try:
            if model_type == 'sentence-transformers':
                # Try to use actual sentence-transformers
                try:
                    from sentence_transformers import SentenceTransformer
                    import numpy as np
                    
                    # Create or get cached model
                    if not hasattr(self, '_embedding_model'):
                        self.logger.debug(f"Loading SentenceTransformer model: {model_name}")
                        self._embedding_model = SentenceTransformer(model_name)
                        self.logger.debug(f"Model loaded successfully")
                    
                    # Generate embedding
                    embedding = self._embedding_model.encode(text, convert_to_numpy=True)
                    
                    # Normalize and return
                    norm = np.linalg.norm(embedding)
                    return (embedding / norm).tolist()
                except ImportError as e:
                    self.logger.debug(f"SentenceTransformers not available: {e}, using fallback") 
                    # Fallback to simulated embedding
                    import hashlib
                    import numpy as np
                    
                    # Create deterministic but varied embedding based on text
                    hash_val = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
                    np.random.seed(hash_val)
                    embedding = np.random.normal(0, 1, 384).tolist()  # 384-dim vector
                    
                    # Normalize
                    norm = np.linalg.norm(embedding)
                    return (np.array(embedding) / norm).tolist()
                
            elif model_type == 'openai':
                # Simulate OpenAI embedding API call
                return await self._simulate_openai_embedding(text)
                
            elif model_type == 'cohere':
                # Simulate Cohere embedding API call
                return await self._simulate_cohere_embedding(text)
                
            else:
                # Default simple embedding based on text features
                return self._simple_text_embedding(text)
                
        except Exception:
            # Fallback to simple embedding
            return self._simple_text_embedding(text)
    
    def _simple_text_embedding(self, text: str) -> List[float]:
        """Generate simple text embedding based on character and word features"""
        import hashlib
        import numpy as np
        
        # Features based on text characteristics
        features = [
            len(text),  # length
            text.count(' '),  # word count
            text.count('.'),  # sentence count
            text.count('?'),  # question count
            text.count('!'),  # exclamation count
            len(set(text.lower())),  # unique characters
        ]
        
        # Pad to 384 dimensions with hash-based values
        hash_val = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        np.random.seed(hash_val)
        
        embedding = features + np.random.normal(0, 0.1, 384 - len(features)).tolist()
        
        # Normalize
        norm = np.linalg.norm(embedding)
        return (np.array(embedding) / norm).tolist()
    
    async def _vector_search(self, query_embedding: List[float], store: Dict, 
                           top_k: int, threshold: float) -> List[Dict]:
        """Perform vector similarity search"""
        import numpy as np
        
        # Check if using FAISS
        if 'faiss_index' in store:
            return await self._faiss_search(query_embedding, store, top_k, threshold)
        
        # Ensure we have embeddings
        if not store.get('embeddings') or not store.get('chunks'):
            self.logger.warning("No embeddings or chunks in store")
            return []
        
        try:
            query_vec = np.array(query_embedding)
            doc_embeddings = np.array(store['embeddings'])
            
            # Ensure doc_embeddings is 2D
            if doc_embeddings.ndim == 1:
                doc_embeddings = doc_embeddings.reshape(1, -1)
            
            # Calculate cosine similarities
            similarities = np.dot(doc_embeddings, query_vec) / (
                np.linalg.norm(doc_embeddings, axis=1) * np.linalg.norm(query_vec)
            )
            
            # Ensure similarities is 1D array
            if similarities.ndim > 1:
                similarities = similarities.flatten()
            
            # Get top-k results above threshold
            indices = np.argsort(similarities)[::-1]
            results = []
            
            # Limit to available indices and requested top_k
            max_idx = min(len(indices), top_k, len(store['chunks']))
            
            for i in range(max_idx):
                idx = indices[i]
                if idx >= len(store['chunks']) or idx >= len(store['metadata']):
                    continue
                    
                score = float(similarities[idx])
                if score >= threshold:
                    results.append({
                        'text': store['chunks'][idx],
                        'score': score,
                        'metadata': store['metadata'][idx] if idx < len(store['metadata']) else {},
                        'index': int(idx)
                    })
            
            return results
            
        except Exception as e:
            self.logger.error(f"Vector search failed: {e}")
            return []
    
    async def _hybrid_search(self, query: str, query_embedding: List[float], 
                           store: Dict, top_k: int, threshold: float) -> List[Dict]:
        """Perform hybrid search combining vector and keyword search"""
        # Get vector search results
        vector_results = await self._vector_search(query_embedding, store, top_k * 2, threshold * 0.8)
        
        # Get keyword search results
        keyword_results = self._keyword_search(query, store, top_k)
        
        # Combine and re-rank results
        combined_scores = {}
        
        # Weight vector search results (70%)
        for result in vector_results:
            idx = result['index']
            combined_scores[idx] = result['score'] * 0.7
        
        # Add keyword search results (30%)
        for result in keyword_results:
            idx = result['index']
            keyword_score = result['score'] * 0.3
            if idx in combined_scores:
                combined_scores[idx] += keyword_score
            else:
                combined_scores[idx] = keyword_score
        
        # Sort by combined score and return top-k
        sorted_indices = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        
        results = []
        for idx, score in sorted_indices:
            if score >= threshold:
                results.append({
                    'text': store['chunks'][idx],
                    'score': score,
                    'metadata': store['metadata'][idx],
                    'index': idx
                })
        
        return results
    
    def _keyword_search(self, query: str, store: Dict, top_k: int) -> List[Dict]:
        """Perform keyword-based search"""
        query_keywords = self._extract_keywords(query.lower())
        
        chunk_scores = {}
        
        for keyword in query_keywords:
            if keyword in store['keyword_index']:
                for chunk_idx in store['keyword_index'][keyword]:
                    if chunk_idx not in chunk_scores:
                        chunk_scores[chunk_idx] = 0
                    chunk_scores[chunk_idx] += 1
        
        # Normalize scores by query length
        max_score = len(query_keywords) if query_keywords else 1
        
        results = []
        for chunk_idx, score in sorted(chunk_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]:
            normalized_score = score / max_score
            results.append({
                'text': store['chunks'][chunk_idx],
                'score': normalized_score,
                'metadata': store['metadata'][chunk_idx],
                'index': chunk_idx
            })
        
        return results
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        import re
        
        # Simple keyword extraction (remove stopwords and short words)
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those'}
        
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        keywords = [word for word in words if word not in stopwords]
        
        return list(set(keywords))  # Remove duplicates
    
    async def _rerank_results(self, query: str, results: List[Dict]) -> List[Dict]:
        """Re-rank results based on additional relevance signals"""
        for result in results:
            text = result['text'].lower()
            query_lower = query.lower()
            
            # Additional scoring factors
            exact_match_bonus = 0.1 if query_lower in text else 0
            length_penalty = max(0, (len(text) - 500) / 1000 * 0.05)  # Penalty for very long chunks
            
            # Adjust score
            result['score'] = min(1.0, result['score'] + exact_match_bonus - length_penalty)
        
        # Re-sort by adjusted scores
        return sorted(results, key=lambda x: x['score'], reverse=True)
    
    def _generate_context(self, results: List[Dict]) -> str:
        """Generate combined context from retrieved results"""
        if not results:
            return ""
        
        context_parts = []
        for i, result in enumerate(results):
            metadata = result.get('metadata', {})
            source = metadata.get('source', f'Document {i+1}')
            title = metadata.get('title', '')
            
            header = f"[Source: {source}"
            if title:
                header += f" - {title}"
            header += f", Relevance: {result['score']:.2f}]"
            
            context_parts.append(f"{header}\n{result['text']}")
        
        return "\n\n---\n\n".join(context_parts)
    
    async def _simulate_openai_embedding(self, text: str) -> List[float]:
        """Simulate OpenAI embedding API call"""
        # This would normally call OpenAI API
        return self._simple_text_embedding(text)
    
    async def _simulate_cohere_embedding(self, text: str) -> List[float]:
        """Simulate Cohere embedding API call"""
        # This would normally call Cohere API
        return self._simple_text_embedding(text)
    
    async def _initialize_faiss_store(self, embedding_model: str, model_name: str) -> Dict:
        """Initialize FAISS vector store"""
        try:
            import faiss
            import numpy as np
            
            self.logger.debug(f"Initializing FAISS with model {embedding_model}/{model_name}")
            
            # Get embedding dimension
            sample_embedding = await self._generate_embedding("sample", embedding_model, model_name)
            dimension = len(sample_embedding)
            
            # Create FAISS index (using IndexFlatIP for inner product - cosine similarity)
            index = faiss.IndexFlatIP(dimension)
            self.logger.debug(f"FAISS index created with dimension {dimension}")
            
            return {
                'faiss_index': index,
                'chunks': [],
                'metadata': [],
                'keyword_index': {},
                'dimension': dimension,
                'use_faiss': True
            }
        except ImportError as e:
            self.logger.warning(f"FAISS not available, falling back to in-memory: {e}")
            # Fallback to in-memory if FAISS not available
            return {
                'chunks': [],
                'embeddings': [],
                'metadata': [],
                'keyword_index': {}
            }
    
    async def _faiss_search(self, query_embedding: List[float], store: Dict, 
                           top_k: int, threshold: float) -> List[Dict]:
        """Perform FAISS vector similarity search"""
        try:
            import faiss
            import numpy as np
            
            if store['faiss_index'].ntotal == 0:
                return []
            
            # Convert query to numpy array and normalize
            query_vec = np.array(query_embedding, dtype='float32').reshape(1, -1)
            faiss.normalize_L2(query_vec)
            
            # Search
            scores, indices = store['faiss_index'].search(query_vec, min(top_k, store['faiss_index'].ntotal))
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if score >= threshold and idx != -1:
                    results.append({
                        'text': store['chunks'][idx],
                        'score': float(score),
                        'metadata': store['metadata'][idx],
                        'index': int(idx)
                    })
            
            return results
        except Exception as e:
            # Fallback to regular search
            return await self._vector_search_fallback(query_embedding, store, top_k, threshold)
    
    async def _vector_search_fallback(self, query_embedding: List[float], store: Dict, 
                                     top_k: int, threshold: float) -> List[Dict]:
        """Fallback vector search when FAISS fails"""
        import numpy as np
        
        if not store.get('chunks'):
            return []
        
        # Simple cosine similarity search
        results = []
        query_vec = np.array(query_embedding)
        
        for i, chunk in enumerate(store['chunks']):
            # Generate embedding if not stored
            if 'embeddings' in store and i < len(store['embeddings']):
                doc_vec = np.array(store['embeddings'][i])
            else:
                continue
            
            # Calculate cosine similarity
            similarity = np.dot(doc_vec, query_vec) / (np.linalg.norm(doc_vec) * np.linalg.norm(query_vec))
            
            if similarity >= threshold:
                results.append({
                    'text': chunk,
                    'score': float(similarity),
                    'metadata': store['metadata'][i] if i < len(store['metadata']) else {},
                    'index': i
                })
        
        # Sort by score and return top-k
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]
    
    def generate_code(self, language: str = "python") -> str:
        config = self.config
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Retrieve documents using RAG"""
    import numpy as np
    from typing import List, Dict
    
    # Initialize vector store if not exists
    if 'rag_index' not in context:
        context['rag_index'] = {{
            'documents': [],
            'embeddings': [],
            'metadata': []
        }}
    
    index = context['rag_index']
    query = input_data.get('query', '')
    documents = input_data.get('documents')
    
    # Index new documents if provided
    if documents:
        chunk_size = {config.get('chunk_size', 500)}
        chunk_overlap = {config.get('chunk_overlap', 50)}
        
        for doc in documents:
            # Simple chunking (in production, use langchain or similar)
            text = doc.get('text', '')
            chunks = []
            
            for i in range(0, len(text), chunk_size - chunk_overlap):
                chunk = text[i:i + chunk_size]
                chunks.append(chunk)
            
            for chunk in chunks:
                # Simplified embedding (in production, use real embedding model)
                embedding = np.random.rand(384).tolist()  # Mock embedding
                
                index['documents'].append(chunk)
                index['embeddings'].append(embedding)
                index['metadata'].append({{
                    'source': doc.get('source', 'unknown'),
                    'title': doc.get('title', ''),
                    'chunk_index': len(chunks)
                }})
        
        return {{
            'success': True,
            'indexed_documents': len(documents),
            'total_chunks': len(index['documents'])
        }}
    
    # Retrieve relevant documents
    if query and index['documents']:
        # Generate query embedding (mock)
        query_embedding = np.random.rand(384)
        
        # Calculate similarities (mock - in production use cosine similarity)
        similarities = []
        for i, doc_embedding in enumerate(index['embeddings']):
            # Mock similarity score
            score = np.random.random()
            similarities.append((score, i))
        
        # Sort by similarity and get top k
        similarities.sort(reverse=True)
        top_k = {config.get('top_k', 5)}
        threshold = {config.get('similarity_threshold', 0.7)}
        
        results = []
        context_texts = []
        
        for score, idx in similarities[:top_k]:
            if score >= threshold:
                results.append({{
                    'text': index['documents'][idx],
                    'score': score,
                    'metadata': index['metadata'][idx]
                }})
                context_texts.append(index['documents'][idx])
        
        return {{
            'results': results,
            'context': '\\n\\n'.join(context_texts)
        }}
    
    return {{'results': [], 'context': ''}}
'''
