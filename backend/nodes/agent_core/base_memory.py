"""
Base Memory Node System
========================
Provides shared functionality for all memory nodes to eliminate redundancy.
"""

from typing import Dict, Any, List, Optional, Tuple
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import json
import hashlib
import logging
from enum import Enum

from ..base import BaseNode, NodeConfig, NodeDefinition, NodePort, Field
from ..base import NodeCategory


class MemoryType(Enum):
    """Types of memory storage"""
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"


class ImportanceLevel(Enum):
    """Predefined importance levels"""
    CRITICAL = 1.0
    HIGH = 0.8
    MEDIUM = 0.5
    LOW = 0.3
    MINIMAL = 0.1


class BaseMemoryNode(BaseNode, ABC):
    """
    Abstract base class for all memory nodes.
    Provides common functionality for memory management.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.memory_type = self._get_memory_type()
        self.logger = logging.getLogger(f"memory.{self.memory_type.value}.{node_id}")
        
    @abstractmethod
    def _get_memory_type(self) -> MemoryType:
        """Return the type of memory this node implements"""
        pass
    
    def calculate_importance(self, 
                           content: Any, 
                           metadata: Optional[Dict[str, Any]] = None,
                           config: Optional[Dict[str, Any]] = None) -> float:
        """
        Unified importance calculation algorithm.
        
        Args:
            content: The content to evaluate (will be converted to string if needed)
            metadata: Optional metadata dictionary
            config: Optional configuration with priority keywords
            
        Returns:
            Importance score between 0.0 and 1.0
        """
        # Ensure content is string
        if not isinstance(content, str):
            content = str(content) if content is not None else ""
        
        # Ensure metadata is dict
        if not isinstance(metadata, dict):
            metadata = {} if metadata is None else {}
        
        # Ensure config is dict
        if not isinstance(config, dict):
            config = {} if config is None else {}
        
        # Start with base importance
        importance = ImportanceLevel.MEDIUM.value
        
        # Content-based scoring
        content_length = len(content)
        if content_length > 500:
            importance += 0.2
        elif content_length > 200:
            importance += 0.1
        elif content_length < 20:
            importance -= 0.1
        
        # Priority keyword checking
        priority_keywords = config.get('priority_keywords', [])
        if priority_keywords and content:
            content_lower = content.lower()
            keyword_matches = sum(1 for keyword in priority_keywords 
                                 if keyword.lower() in content_lower)
            importance += min(keyword_matches * 0.1, 0.3)
        
        # Metadata-based scoring
        importance += self._score_from_metadata(metadata)
        
        # Ensure importance is within bounds
        return max(0.0, min(1.0, importance))
    
    def _score_from_metadata(self, metadata: Dict[str, Any]) -> float:
        """
        Calculate importance adjustment from metadata.
        
        Args:
            metadata: Metadata dictionary
            
        Returns:
            Importance adjustment value
        """
        adjustment = 0.0
        
        # User action increases importance
        if metadata.get('user_action', False):
            adjustment += 0.2
        
        # Errors are critical
        if metadata.get('error', False):
            adjustment += 0.3
        
        # Handle priority field
        priority = str(metadata.get('priority', '')).lower()
        priority_adjustments = {
            'critical': 0.4,
            'high': 0.2,
            'medium': 0.1,
            'low': -0.1
        }
        adjustment += priority_adjustments.get(priority, 0)
        
        # Handle source field
        source = str(metadata.get('source', '')).lower()
        source_adjustments = {
            'user': 0.15,
            'direct_input': 0.15,
            'api': 0.1,
            'system': 0.05,
            'background': -0.05
        }
        adjustment += source_adjustments.get(source, 0)
        
        # Use existing importance if higher
        if 'importance' in metadata:
            existing = metadata['importance']
            if isinstance(existing, (int, float)):
                adjustment = max(adjustment, existing - ImportanceLevel.MEDIUM.value)
        
        return adjustment
    
    def serialize_memory_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Serialize a memory item for output/storage.
        
        Args:
            item: Memory item dictionary
            
        Returns:
            Serialized item safe for JSON
        """
        serialized = {
            'id': item.get('id', self._generate_id()),
            'content': str(item.get('content', '')),
            'metadata': self._serialize_metadata(item.get('metadata', {})),
            'importance': float(item.get('importance', 0.5)),
            'access_count': int(item.get('access_count', 0)),
            'memory_type': self.memory_type.value
        }
        
        # Handle datetime fields
        for date_field in ['created_at', 'stored_at', 'last_accessed', 'updated_at']:
            if date_field in item:
                value = item[date_field]
                if isinstance(value, datetime):
                    serialized[date_field] = value.isoformat()
                elif isinstance(value, str):
                    serialized[date_field] = value
        
        # Add age if timestamp available
        if 'stored_at' in item or 'created_at' in item:
            timestamp_field = 'stored_at' if 'stored_at' in item else 'created_at'
            timestamp = item[timestamp_field]
            if isinstance(timestamp, datetime):
                serialized['age_seconds'] = (datetime.utcnow() - timestamp).total_seconds()
        
        return serialized
    
    def _serialize_metadata(self, metadata: Any) -> Dict[str, Any]:
        """
        Safely serialize metadata ensuring JSON compatibility.
        
        Args:
            metadata: Metadata to serialize
            
        Returns:
            JSON-safe metadata dictionary
        """
        if not isinstance(metadata, dict):
            return {}
        
        serialized = {}
        for key, value in metadata.items():
            # Convert key to string
            key = str(key)
            
            # Handle different value types
            if value is None:
                serialized[key] = None
            elif isinstance(value, (str, int, float, bool)):
                serialized[key] = value
            elif isinstance(value, datetime):
                serialized[key] = value.isoformat()
            elif isinstance(value, (list, tuple)):
                serialized[key] = [self._serialize_value(v) for v in value]
            elif isinstance(value, dict):
                serialized[key] = self._serialize_metadata(value)
            else:
                # Convert unknown types to string
                serialized[key] = str(value)
        
        return serialized
    
    def _serialize_value(self, value: Any) -> Any:
        """Serialize a single value for JSON compatibility"""
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        elif isinstance(value, datetime):
            return value.isoformat()
        elif isinstance(value, dict):
            return self._serialize_metadata(value)
        elif isinstance(value, (list, tuple)):
            return [self._serialize_value(v) for v in value]
        else:
            return str(value)
    
    def _generate_id(self, content: str = None) -> str:
        """
        Generate a unique ID for a memory item.
        
        Args:
            content: Optional content to include in hash
            
        Returns:
            Unique ID string
        """
        base = f"{self.node_id}:{datetime.utcnow().isoformat()}"
        if content:
            base += f":{content[:100]}"
        return hashlib.md5(base.encode()).hexdigest()[:12]
    
    def get_memory_stats(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics for a collection of memory items.
        
        Args:
            items: List of memory items
            
        Returns:
            Statistics dictionary
        """
        if not items:
            return {
                'count': 0,
                'avg_importance': 0,
                'avg_age_seconds': 0,
                'total_access_count': 0
            }
        
        total_importance = 0
        total_age = 0
        total_access = 0
        now = datetime.utcnow()
        
        for item in items:
            total_importance += float(item.get('importance', 0))
            total_access += int(item.get('access_count', 0))
            
            # Calculate age
            timestamp = item.get('stored_at') or item.get('created_at')
            if isinstance(timestamp, datetime):
                total_age += (now - timestamp).total_seconds()
            elif isinstance(timestamp, str):
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    total_age += (now - dt).total_seconds()
                except:
                    pass
        
        count = len(items)
        return {
            'count': count,
            'avg_importance': total_importance / count,
            'avg_age_seconds': total_age / count,
            'total_access_count': total_access,
            'memory_type': self.memory_type.value
        }
    
    def filter_by_importance(self, 
                            items: List[Dict[str, Any]], 
                            threshold: float = 0.5) -> List[Dict[str, Any]]:
        """
        Filter memory items by importance threshold.
        
        Args:
            items: List of memory items
            threshold: Minimum importance score
            
        Returns:
            Filtered list of items
        """
        return [item for item in items 
                if float(item.get('importance', 0)) >= threshold]
    
    def sort_by_relevance(self, 
                         items: List[Dict[str, Any]], 
                         query: str = None) -> List[Dict[str, Any]]:
        """
        Sort memory items by relevance.
        
        Args:
            items: List of memory items
            query: Optional query string for relevance scoring
            
        Returns:
            Sorted list of items
        """
        def relevance_score(item):
            score = float(item.get('importance', 0))
            
            # Boost recent items
            timestamp = item.get('stored_at') or item.get('created_at')
            if isinstance(timestamp, (datetime, str)):
                try:
                    if isinstance(timestamp, str):
                        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    age_hours = (datetime.utcnow() - timestamp).total_seconds() / 3600
                    recency_boost = max(0, 1 - (age_hours / 168))  # Decay over a week
                    score += recency_boost * 0.3
                except:
                    pass
            
            # Boost frequently accessed items
            access_count = int(item.get('access_count', 0))
            if access_count > 0:
                score += min(access_count * 0.05, 0.5)
            
            # Query relevance if provided
            if query and 'content' in item:
                content = str(item['content']).lower()
                query_lower = query.lower()
                if query_lower in content:
                    score += 0.5
                # Partial word matching
                query_words = query_lower.split()
                content_words = content.split()
                matching_words = sum(1 for word in query_words if word in content_words)
                score += matching_words * 0.1
            
            return score
        
        return sorted(items, key=relevance_score, reverse=True)
    
    def prune_old_items(self, 
                       items: List[Dict[str, Any]], 
                       max_age_days: int = 30,
                       keep_important: bool = True) -> List[Dict[str, Any]]:
        """
        Remove old items from memory.
        
        Args:
            items: List of memory items
            max_age_days: Maximum age in days
            keep_important: Whether to keep important items regardless of age
            
        Returns:
            Pruned list of items
        """
        cutoff_date = datetime.utcnow() - timedelta(days=max_age_days)
        pruned = []
        
        for item in items:
            # Always keep highly important items if configured
            if keep_important and float(item.get('importance', 0)) >= ImportanceLevel.HIGH.value:
                pruned.append(item)
                continue
            
            # Check age
            timestamp = item.get('stored_at') or item.get('created_at')
            if timestamp:
                try:
                    if isinstance(timestamp, str):
                        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    if isinstance(timestamp, datetime) and timestamp > cutoff_date:
                        pruned.append(item)
                except:
                    # Keep items with invalid timestamps
                    pruned.append(item)
            else:
                # Keep items without timestamps
                pruned.append(item)
        
        return pruned
    
    def merge_duplicates(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Merge duplicate or highly similar memory items.
        
        Args:
            items: List of memory items
            
        Returns:
            List with duplicates merged
        """
        if len(items) <= 1:
            return items
        
        merged = []
        seen_content = {}
        
        for item in items:
            content = str(item.get('content', ''))
            content_hash = hashlib.md5(content.lower().strip().encode()).hexdigest()
            
            if content_hash in seen_content:
                # Merge with existing item
                existing_idx = seen_content[content_hash]
                existing = merged[existing_idx]
                
                # Keep higher importance
                existing['importance'] = max(
                    float(existing.get('importance', 0)),
                    float(item.get('importance', 0))
                )
                
                # Sum access counts
                existing['access_count'] = (
                    int(existing.get('access_count', 0)) +
                    int(item.get('access_count', 0))
                )
                
                # Merge metadata
                if 'metadata' in item:
                    existing_meta = existing.get('metadata', {})
                    item_meta = item['metadata']
                    if isinstance(existing_meta, dict) and isinstance(item_meta, dict):
                        existing['metadata'] = {**existing_meta, **item_meta}
            else:
                seen_content[content_hash] = len(merged)
                merged.append(item)
        
        return merged


class BaseVectorStore(ABC):
    """
    Abstract base class for vector storage implementations.
    Provides common functionality for vector operations.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)
        self.documents = {}
        self.embeddings = {}
        self.initialized = False
        
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize the vector store"""
        pass
    
    @abstractmethod
    async def add(self, text: str, metadata: Dict[str, Any], 
                  embedding: Optional[List[float]] = None) -> str:
        """Add a document to the store"""
        pass
    
    @abstractmethod
    async def search(self, query: str, k: int = 10, 
                    filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        pass
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text.
        Override this method to use actual embedding models.
        """
        # Simple hash-based pseudo-embedding for testing
        # In production, use actual embedding models
        import hashlib
        text_hash = hashlib.sha256(text.encode()).digest()
        # Create a deterministic pseudo-embedding
        embedding = []
        for i in range(0, min(len(text_hash), 48), 3):
            value = (text_hash[i] + text_hash[i+1] + text_hash[i+2]) / 765.0
            embedding.append(value)
        
        # Pad or truncate to standard size (384 dimensions)
        target_size = 384
        if len(embedding) < target_size:
            # Pad with deterministic values
            for i in range(len(embedding), target_size):
                embedding.append((i % 256) / 256.0)
        else:
            embedding = embedding[:target_size]
        
        return embedding
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        import math
        
        if len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)