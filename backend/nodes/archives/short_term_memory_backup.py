"""
Short-Term Memory Node
======================
Enhanced short-term memory management with session isolation, importance scoring,
and multiple memory types.
"""

from typing import Dict, Any, List, Optional
import json
from datetime import datetime, timedelta
from collections import deque
import asyncio
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ShortTermMemoryNode(BaseNode):
    """
    Enhanced short-term memory node combining features from both implementations.
    Supports multiple memory types, importance scoring, and session isolation.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.memory_stores = {}  # session_id -> memory_store
        self.cleanup_task = None
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="short_term_memory",
            name="Short-Term Memory",
            category=NodeCategory.AGENT_CORE,
            description="Advanced short-term memory with session isolation and importance scoring",
            icon="🧠",
            inputs=[
                NodePort(
                    id="data",
                    name="Data to Store",
                    type="object",
                    required=False,
                    description="Data to add to memory"
                ),
                NodePort(
                    id="query",
                    name="Query",
                    type="string",
                    required=False,
                    description="Query to retrieve from memory"
                ),
                NodePort(
                    id="operation",
                    name="Operation",
                    type="string",
                    required=True,
                    description="Operation: store, retrieve, clear, get_context, cleanup, stats"
                ),
                NodePort(
                    id="session_id",
                    name="Session ID",
                    type="string",
                    required=False,
                    description="Session identifier for memory isolation"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Retrieved data or operation result"
                ),
                NodePort(
                    id="context",
                    name="Full Context",
                    type="object",
                    description="Complete memory context"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "memory_type": {
                            "type": "string",
                            "enum": ["conversation", "buffer", "summary", "sliding_window", "importance_based"],
                            "default": "importance_based",
                            "title": "Memory Type",
                            "description": "conversation: Recent chat history, buffer: All messages, summary: Summarized content, sliding_window: Fixed-size window, importance_based: Smart retention"
                        },
                        "max_items": {
                            "type": "integer",
                            "default": 50,
                            "minimum": 10,
                            "maximum": 500,
                            "title": "Maximum Items in Memory",
                            "description": "Number of items to keep in memory"
                        },
                        "retention_time": {
                            "type": "integer",
                            "default": 3600,
                            "minimum": 60,
                            "maximum": 86400,
                            "title": "Retention Time (seconds)",
                            "description": "How long to keep items in memory (3600 = 1 hour)"
                        },
                        "storage_backend": {
                            "type": "string",
                            "enum": ["in_memory", "redis", "sqlite"],
                            "default": "in_memory",
                            "title": "Storage Backend",
                            "description": "in_memory: Fast but not persistent, redis: Scalable, sqlite: Persistent"
                        },
                        "auto_cleanup": {
                            "type": "boolean",
                            "default": True,
                            "title": "Auto Cleanup",
                            "description": "Automatically clean up expired items"
                        },
                        "importance_threshold": {
                            "type": "number",
                            "default": 0.3,
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "title": "Importance Threshold",
                            "description": "Minimum importance score to keep items"
                        },
                        "session_isolation": {
                            "type": "boolean",
                            "default": True,
                            "title": "Session Isolation",
                            "description": "Isolate memory by session ID"
                        },
                        "auto_summarize": {
                            "type": "boolean",
                            "default": False,
                            "title": "Auto Summarization",
                            "description": "Automatically summarize old memories when reaching capacity"
                        },
                        "summary_threshold": {
                            "type": "integer",
                            "default": 80,
                            "minimum": 50,
                            "maximum": 95,
                            "title": "Summary Threshold (%)",
                            "description": "When to start summarizing (percentage of max_items)"
                        },
                        "priority_keywords": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": [],
                            "title": "Priority Keywords",
                            "description": "Keywords that make memories more important to retain"
                        }
                    },
                    "required": ["memory_type"]
                },
                examples=[
                    {
                        "name": "Smart Conversation Memory",
                        "description": "Importance-based memory for intelligent retention",
                        "config": {
                            "memory_type": "importance_based",
                            "max_items": 50,
                            "retention_time": 3600,
                            "importance_threshold": 0.3,
                            "session_isolation": True,
                            "priority_keywords": ["important", "remember", "todo", "critical"]
                        }
                    },
                    {
                        "name": "Simple Chat Buffer",
                        "description": "Basic conversation history",
                        "config": {
                            "memory_type": "conversation",
                            "max_items": 30,
                            "retention_time": 3600,
                            "storage_backend": "in_memory"
                        }
                    },
                    {
                        "name": "Persistent Memory with Summarization",
                        "description": "Long-term memory with auto-summarization",
                        "config": {
                            "memory_type": "summary",
                            "max_items": 100,
                            "retention_time": 86400,
                            "storage_backend": "sqlite",
                            "auto_summarize": True,
                            "summary_threshold": 80
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute memory operation"""
        inputs = context.get('inputs', {})
        config = self.config
        
        operation = inputs.get('operation', 'retrieve')
        session_id = inputs.get('session_id', 'default')
        
        # Initialize cleanup if needed
        if config.get('auto_cleanup', True) and not self.cleanup_task:
            self.cleanup_task = asyncio.create_task(self._cleanup_loop(config))
        
        # Route to appropriate operation
        if operation == 'store':
            return await self._store_item(inputs, session_id, config)
        elif operation == 'retrieve':
            return await self._retrieve_items(inputs, session_id, config)
        elif operation == 'clear':
            return await self._clear_session(session_id)
        elif operation == 'get_context':
            return await self._get_context(session_id, config)
        elif operation == 'cleanup':
            return await self._cleanup_expired(config)
        elif operation == 'stats':
            return await self._get_stats(session_id)
        else:
            return {
                'result': {'error': f'Unknown operation: {operation}'},
                'context': {}
            }
    
    async def _store_item(self, input_data: Dict[str, Any], session_id: str, 
                         config: Dict[str, Any]) -> Dict[str, Any]:
        """Store an item in short-term memory"""
        data = input_data.get('data', {})
        content = data.get('content', '') if isinstance(data, dict) else str(data)
        metadata = data.get('metadata', {}) if isinstance(data, dict) else {}
        
        # Ensure session store exists
        if session_id not in self.memory_stores:
            memory_type = config.get('memory_type', 'importance_based')
            max_items = config.get('max_items', 50)
            
            self.memory_stores[session_id] = {
                'items': deque(maxlen=max_items),
                'created_at': datetime.utcnow(),
                'last_access': datetime.utcnow(),
                'memory_type': memory_type,
                'summary': ''
            }
        
        store = self.memory_stores[session_id]
        store['last_access'] = datetime.utcnow()
        
        # Calculate importance
        importance = self._calculate_importance(content, metadata, config)
        
        # Create memory item
        item = {
            'id': f"stm_{int(datetime.utcnow().timestamp()*1000)}",
            'content': content,
            'metadata': metadata,
            'importance': importance,
            'stored_at': datetime.utcnow(),
            'access_count': 0,
            'session_id': session_id
        }
        
        # Handle different memory types
        memory_type = store['memory_type']
        
        if memory_type == 'importance_based':
            # Remove low importance items if at capacity
            if len(store['items']) >= store['items'].maxlen:
                min_importance = config.get('importance_threshold', 0.3)
                store['items'] = deque([
                    i for i in store['items'] 
                    if i['importance'] >= min_importance
                ], maxlen=store['items'].maxlen)
        
        # Check if summarization needed
        if config.get('auto_summarize', False) and memory_type == 'summary':
            threshold_pct = config.get('summary_threshold', 80)
            if len(store['items']) >= (store['items'].maxlen * threshold_pct / 100):
                await self._summarize_old_memories(store, config)
        
        # Store item
        store['items'].append(item)
        
        return {
            'result': {
                'success': True,
                'item_id': item['id'],
                'importance': importance,
                'items_in_session': len(store['items'])
            },
            'context': self._get_memory_context(store)
        }
    
    async def _retrieve_items(self, input_data: Dict[str, Any], session_id: str,
                             config: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve items from short-term memory"""
        query = input_data.get('query', '')
        limit = min(input_data.get('limit', 10), 100)
        min_importance = input_data.get('min_importance', 0.0)
        
        if session_id not in self.memory_stores:
            return {
                'result': {
                    'success': True,
                    'items': [],
                    'session_id': session_id,
                    'message': 'No memory store for session'
                },
                'context': {}
            }
        
        store = self.memory_stores[session_id]
        store['last_access'] = datetime.utcnow()
        
        # Get items based on memory type
        memory_type = store['memory_type']
        items = list(store['items'])
        
        # Filter by importance
        if memory_type == 'importance_based':
            items = [i for i in items if i['importance'] >= min_importance]
        
        # Filter by query if provided
        if query:
            query_lower = query.lower()
            filtered_items = []
            for item in items:
                if query_lower in item['content'].lower():
                    item['access_count'] += 1
                    filtered_items.append(item)
            items = filtered_items
        
        # Sort by relevance (combination of importance and recency)
        items.sort(key=lambda x: (
            x['importance'], 
            x['stored_at'].timestamp()
        ), reverse=True)
        
        # Handle sliding window
        if memory_type == 'sliding_window':
            # Return most recent items
            items = items[-limit:]
        else:
            # Apply limit
            items = items[:limit]
        
        return {
            'result': {
                'success': True,
                'items': [self._serialize_item(item) for item in items],
                'total_found': len(items),
                'session_id': session_id,
                'memory_type': memory_type
            },
            'context': self._get_memory_context(store)
        }
    
    async def _clear_session(self, session_id: str) -> Dict[str, Any]:
        """Clear all items from a session"""
        if session_id in self.memory_stores:
            items_count = len(self.memory_stores[session_id]['items'])
            del self.memory_stores[session_id]
            return {
                'result': {
                    'success': True,
                    'cleared_items': items_count,
                    'session_id': session_id
                },
                'context': {}
            }
        else:
            return {
                'result': {
                    'success': True,
                    'cleared_items': 0,
                    'session_id': session_id,
                    'message': 'Session not found'
                },
                'context': {}
            }
    
    async def _get_context(self, session_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Get full memory context for a session"""
        if session_id not in self.memory_stores:
            return {
                'result': {'success': True, 'message': 'No context for session'},
                'context': {}
            }
        
        store = self.memory_stores[session_id]
        context = self._get_memory_context(store)
        
        # Add summary if available
        if store.get('summary'):
            context['summary'] = store['summary']
        
        return {
            'result': {'success': True},
            'context': context
        }
    
    async def _cleanup_expired(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Clean up expired items across all sessions"""
        retention_time = config.get('retention_time', 3600)
        importance_threshold = config.get('importance_threshold', 0.3)
        cutoff_time = datetime.utcnow() - timedelta(seconds=retention_time)
        
        total_removed = 0
        sessions_cleaned = 0
        
        for session_id, store in list(self.memory_stores.items()):
            original_count = len(store['items'])
            
            # Remove expired or low-importance items
            if store['memory_type'] == 'importance_based':
                store['items'] = deque([
                    item for item in store['items']
                    if (item['stored_at'] > cutoff_time and 
                        item['importance'] >= importance_threshold)
                ], maxlen=store['items'].maxlen)
            else:
                # For other types, just remove expired
                store['items'] = deque([
                    item for item in store['items']
                    if item['stored_at'] > cutoff_time
                ], maxlen=store['items'].maxlen)
            
            removed_count = original_count - len(store['items'])
            total_removed += removed_count
            
            if removed_count > 0:
                sessions_cleaned += 1
            
            # Remove empty sessions
            if len(store['items']) == 0 and not store.get('summary'):
                del self.memory_stores[session_id]
        
        return {
            'result': {
                'success': True,
                'total_removed': total_removed,
                'sessions_cleaned': sessions_cleaned,
                'active_sessions': len(self.memory_stores)
            },
            'context': {}
        }
    
    async def _get_stats(self, session_id: str = None) -> Dict[str, Any]:
        """Get memory statistics"""
        if session_id and session_id in self.memory_stores:
            # Session-specific stats
            store = self.memory_stores[session_id]
            items = list(store['items'])
            
            stats = {
                'session_id': session_id,
                'memory_type': store['memory_type'],
                'item_count': len(items),
                'created_at': store['created_at'].isoformat(),
                'last_access': store['last_access'].isoformat(),
                'has_summary': bool(store.get('summary'))
            }
            
            if items:
                stats.update({
                    'avg_importance': sum(item['importance'] for item in items) / len(items),
                    'most_accessed': max(items, key=lambda x: x['access_count'])['id'],
                    'oldest_item': min(items, key=lambda x: x['stored_at'])['stored_at'].isoformat(),
                    'newest_item': max(items, key=lambda x: x['stored_at'])['stored_at'].isoformat()
                })
            
            return {
                'result': {'success': True, **stats},
                'context': {}
            }
        else:
            # Global stats
            total_items = sum(len(store['items']) for store in self.memory_stores.values())
            active_sessions = len(self.memory_stores)
            
            stats = {
                'total_items': total_items,
                'active_sessions': active_sessions,
                'memory_types': {}
            }
            
            # Count by memory type
            for store in self.memory_stores.values():
                mem_type = store['memory_type']
                stats['memory_types'][mem_type] = stats['memory_types'].get(mem_type, 0) + 1
            
            if total_items > 0:
                all_items = []
                for store in self.memory_stores.values():
                    all_items.extend(store['items'])
                
                stats.update({
                    'avg_importance': sum(item['importance'] for item in all_items) / len(all_items),
                    'total_accesses': sum(item['access_count'] for item in all_items)
                })
            
            return {
                'result': {'success': True, **stats},
                'context': {}
            }
    
    def _calculate_importance(self, content: str, metadata: Dict[str, Any], 
                            config: Dict[str, Any]) -> float:
        """Calculate importance score for content"""
        importance = 0.5  # Base importance
        
        # Content-based scoring
        content_length = len(content)
        if content_length > 100:
            importance += 0.1
        if content_length > 500:
            importance += 0.1
        
        # Check priority keywords
        priority_keywords = config.get('priority_keywords', [])
        content_lower = content.lower()
        for keyword in priority_keywords:
            if keyword.lower() in content_lower:
                importance += 0.15
                break
        
        # Metadata-based scoring
        if metadata.get('user_action', False):
            importance += 0.2
        
        if metadata.get('error', False):
            importance += 0.3  # Errors are important
        
        priority = metadata.get('priority', '').lower()
        if priority == 'high':
            importance += 0.2
        elif priority == 'medium':
            importance += 0.1
        
        # Source-based scoring
        source = metadata.get('source', '').lower()
        if source == 'user':
            importance += 0.15
        elif source == 'system':
            importance += 0.05
        
        return min(importance, 1.0)
    
    def _serialize_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize memory item for output"""
        return {
            'id': item['id'],
            'content': item['content'],
            'metadata': item['metadata'],
            'importance': item['importance'],
            'stored_at': item['stored_at'].isoformat(),
            'access_count': item['access_count'],
            'age_seconds': (datetime.utcnow() - item['stored_at']).total_seconds()
        }
    
    def _get_memory_context(self, store: Dict[str, Any]) -> Dict[str, Any]:
        """Get memory context for a store"""
        items = list(store['items'])
        return {
            'memory_type': store['memory_type'],
            'item_count': len(items),
            'recent_items': [
                self._serialize_item(item) 
                for item in sorted(items, key=lambda x: x['stored_at'], reverse=True)[:5]
            ]
        }
    
    async def _summarize_old_memories(self, store: Dict[str, Any], config: Dict[str, Any]):
        """Summarize old memories (placeholder for LLM integration)"""
        # This would integrate with LLM to create summaries
        # For now, just create a simple summary
        items = list(store['items'])
        if len(items) > 10:
            # Keep most important recent items
            items.sort(key=lambda x: (x['importance'], x['stored_at'].timestamp()), reverse=True)
            
            # Create summary from older items
            older_items = items[10:]
            summary_content = f"Summary of {len(older_items)} older memories: "
            summary_content += "; ".join([item['content'][:50] + "..." for item in older_items[:5]])
            
            store['summary'] = summary_content
            
            # Keep only recent items
            store['items'] = deque(items[:10], maxlen=store['items'].maxlen)
    
    async def _cleanup_loop(self, config: Dict[str, Any]):
        """Background cleanup task"""
        cleanup_interval = min(config.get('retention_time', 3600) // 4, 300)  # Every 5 minutes max
        
        while True:
            try:
                await asyncio.sleep(cleanup_interval)
                await self._cleanup_expired(config)
            except asyncio.CancelledError:
                break
            except Exception:
                # Continue cleanup loop even if individual cleanup fails
                continue
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        memory_type = config.get('memory_type', 'importance_based')
        return f'''
# Short-term memory initialization
stm_config = {{
    "memory_type": "{memory_type}",
    "max_items": {config.get('max_items', 50)},
    "retention_time": {config.get('retention_time', 3600)},
    "importance_threshold": {config.get('importance_threshold', 0.3)},
    "session_isolation": {config.get('session_isolation', True)},
    "priority_keywords": {config.get('priority_keywords', [])}
}}

# Store in short-term memory
memory_result = await short_term_memory({{
    "operation": "store",
    "data": {{
        "content": user_message,
        "metadata": {{
            "source": "user",
            "timestamp": datetime.utcnow().isoformat(),
            "priority": "high" if any(kw in user_message.lower() for kw in stm_config["priority_keywords"]) else "normal"
        }}
    }},
    "session_id": session_id
}}, {{"config": stm_config}})

# Retrieve from short-term memory
context_result = await short_term_memory({{
    "operation": "retrieve",
    "query": current_topic,
    "limit": 10,
    "min_importance": 0.3,
    "session_id": session_id
}}, {{"config": stm_config}})

# Use retrieved context
if context_result["result"]["success"]:
    memory_context = context_result["context"]
    recent_memories = context_result["result"]["items"]
    
    # Enhance current context with memories
    enhanced_context = {{
        "current": current_context,
        "memories": recent_memories,
        "memory_summary": memory_context.get("summary", "")
    }}
'''