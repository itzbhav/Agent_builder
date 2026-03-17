"""
Memory Manager Node
===================
Orchestrates interaction between short-term and long-term memory systems,
handling consolidation, intelligent routing, and lifecycle management.
"""

from typing import Dict, Any, List, Optional
import json
import asyncio
from datetime import datetime, timedelta
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class MemoryManagerNode(BaseNode):
    """
    Memory Manager node that orchestrates interaction between short-term and long-term memory.
    Handles memory consolidation, retrieval routing, and memory lifecycle management.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.consolidation_history = []
        self.memory_stats = {
            "items_consolidated": 0,
            "queries_processed": 0,
            "stm_hits": 0,
            "ltm_hits": 0,
            "hybrid_queries": 0
        }
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="memory_manager",
            name="Memory Manager",
            category=NodeCategory.AGENT_CORE,
            description="Orchestrates STM/LTM interaction with intelligent routing and consolidation",
            icon="🧠",
            inputs=[
                NodePort(
                    id="operation",
                    name="Operation",
                    type="string",
                    required=True,
                    description="Operation: store, retrieve, consolidate, query, cleanup, stats"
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
                    description="Additional metadata for memory operations"
                ),
                NodePort(
                    id="session_id",
                    name="Session ID",
                    type="string",
                    required=False,
                    description="Session identifier for STM isolation"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Operation result with retrieved memories"
                ),
                NodePort(
                    id="consolidated_memories",
                    name="Consolidated Memories",
                    type="array",
                    description="Newly consolidated memories"
                ),
                NodePort(
                    id="stats",
                    name="Memory Stats",
                    type="object",
                    description="Memory system statistics"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "consolidation_threshold": {
                            "type": "number",
                            "title": "Consolidation Threshold",
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "default": 0.7,
                            "description": "Importance threshold for promoting STM to LTM"
                        },
                        "stm_config": {
                            "type": "object",
                            "title": "STM Configuration",
                            "properties": {
                                "memory_type": {
                                    "type": "string",
                                    "enum": ["importance_based", "conversation", "sliding_window"],
                                    "default": "importance_based"
                                },
                                "max_items": {
                                    "type": "integer",
                                    "default": 50
                                },
                                "retention_time": {
                                    "type": "integer",
                                    "default": 3600
                                }
                            }
                        },
                        "ltm_config": {
                            "type": "object",
                            "title": "LTM Configuration",
                            "properties": {
                                "backend": {
                                    "type": "string",
                                    "enum": ["local", "pinecone", "weaviate", "chroma"],
                                    "default": "local"
                                },
                                "max_memories": {
                                    "type": "integer",
                                    "default": 1000
                                }
                            }
                        },
                        "consolidation_interval": {
                            "type": "integer",
                            "title": "Consolidation Interval (seconds)",
                            "minimum": 60,
                            "maximum": 86400,
                            "default": 3600,
                            "description": "How often to run memory consolidation"
                        },
                        "intelligent_routing": {
                            "type": "boolean",
                            "title": "Intelligent Routing",
                            "default": True,
                            "description": "Enable intelligent memory routing based on query analysis"
                        },
                        "hybrid_search": {
                            "type": "boolean",
                            "title": "Hybrid Search",
                            "default": True,
                            "description": "Search both STM and LTM for comprehensive results"
                        }
                    },
                    "required": ["consolidation_threshold"]
                },
                examples=[
                    {
                        "name": "Balanced Memory System",
                        "description": "Balanced STM/LTM with automatic consolidation",
                        "config": {
                            "consolidation_threshold": 0.7,
                            "stm_config": {
                                "memory_type": "importance_based",
                                "max_items": 50
                            },
                            "ltm_config": {
                                "backend": "local",
                                "max_memories": 1000
                            },
                            "intelligent_routing": True,
                            "hybrid_search": True
                        }
                    },
                    {
                        "name": "Production Memory System",
                        "description": "Production-ready with vector database",
                        "config": {
                            "consolidation_threshold": 0.8,
                            "stm_config": {
                                "memory_type": "sliding_window",
                                "max_items": 100,
                                "retention_time": 7200
                            },
                            "ltm_config": {
                                "backend": "pinecone",
                                "max_memories": 5000
                            },
                            "consolidation_interval": 1800
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute memory management operations"""
        inputs = context.get('inputs', {})
        config = self.config
        
        operation = inputs.get('operation', 'query')
        content = inputs.get('content', '')
        metadata = inputs.get('metadata', {})
        session_id = inputs.get('session_id', 'default')
        
        self.memory_stats['queries_processed'] += 1
        
        # Route to appropriate operation
        if operation == 'store':
            return await self._intelligent_store(content, metadata, session_id, config)
        elif operation == 'retrieve' or operation == 'query':
            return await self._intelligent_retrieve(content, session_id, config)
        elif operation == 'consolidate':
            return await self._consolidate_memories(session_id, config)
        elif operation == 'cleanup':
            return await self._cleanup_memories(session_id, config)
        elif operation == 'stats':
            return await self._get_memory_stats(session_id)
        else:
            return {
                'result': {'success': False, 'error': f'Unknown operation: {operation}'},
                'consolidated_memories': [],
                'stats': self.memory_stats
            }
    
    async def _intelligent_store(self, content: str, metadata: Dict[str, Any], 
                               session_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Intelligently route storage to STM or LTM based on importance"""
        if not content:
            return {
                'result': {'success': False, 'error': 'Content is required'},
                'consolidated_memories': [],
                'stats': self.memory_stats
            }
        
        # Calculate importance
        importance = self._calculate_importance(content, metadata)
        consolidation_threshold = config.get('consolidation_threshold', 0.7)
        
        # Always store in STM for immediate access
        stm_result = await self._call_stm({
            'operation': 'store',
            'data': {
                'content': content,
                'metadata': {**metadata, 'importance': importance}
            },
            'session_id': session_id
        }, config.get('stm_config', {}))
        
        # If important enough, also store in LTM
        ltm_stored = False
        if importance >= consolidation_threshold:
            ltm_result = await self._call_ltm({
                'operation': 'store',
                'content': content,
                'metadata': {**metadata, 'importance': importance, 'source': 'direct_store'}
            }, config.get('ltm_config', {}))
            ltm_stored = ltm_result.get('result', {}).get('success', False)
            
            if ltm_stored:
                self.memory_stats['items_consolidated'] += 1
        
        return {
            'result': {
                'success': True,
                'stored_in_stm': stm_result.get('result', {}).get('success', False),
                'stored_in_ltm': ltm_stored,
                'importance': importance
            },
            'consolidated_memories': [],
            'stats': self.memory_stats
        }
    
    async def _intelligent_retrieve(self, query: str, session_id: str, 
                                  config: Dict[str, Any]) -> Dict[str, Any]:
        """Intelligently retrieve from STM and/or LTM based on query analysis"""
        if not query:
            return {
                'result': {'success': False, 'error': 'Query is required'},
                'consolidated_memories': [],
                'stats': self.memory_stats
            }
        
        results = {
            'stm_memories': [],
            'ltm_memories': [],
            'combined_memories': []
        }
        
        # Analyze query characteristics
        query_analysis = self._analyze_query(query)
        
        # Always check STM for recent context
        if query_analysis['check_stm']:
            stm_result = await self._call_stm({
                'operation': 'retrieve',
                'query': query,
                'limit': 10,
                'session_id': session_id
            }, config.get('stm_config', {}))
            
            if stm_result.get('result', {}).get('success'):
                results['stm_memories'] = stm_result.get('result', {}).get('items', [])
                self.memory_stats['stm_hits'] += 1
        
        # Check LTM for semantic/historical queries
        if query_analysis['check_ltm'] or config.get('hybrid_search', True):
            ltm_result = await self._call_ltm({
                'operation': 'search',
                'content': query
            }, config.get('ltm_config', {}))
            
            if ltm_result.get('result', {}).get('success'):
                results['ltm_memories'] = ltm_result.get('memories', [])
                self.memory_stats['ltm_hits'] += 1
        
        # Combine and rank results
        if config.get('intelligent_routing', True):
            results['combined_memories'] = self._combine_and_rank_memories(
                results['stm_memories'], 
                results['ltm_memories'],
                query_analysis
            )
            self.memory_stats['hybrid_queries'] += 1
        
        return {
            'result': {
                'success': True,
                'query': query,
                'stm_count': len(results['stm_memories']),
                'ltm_count': len(results['ltm_memories']),
                'combined_count': len(results['combined_memories']),
                'memories': results['combined_memories'] or results['stm_memories'] + results['ltm_memories']
            },
            'consolidated_memories': [],
            'stats': self.memory_stats
        }
    
    async def _consolidate_memories(self, session_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Consolidate important STM items to LTM"""
        consolidation_threshold = config.get('consolidation_threshold', 0.7)
        
        # Get STM items
        stm_result = await self._call_stm({
            'operation': 'retrieve',
            'query': '',
            'limit': 100,
            'session_id': session_id
        }, config.get('stm_config', {}))
        
        if not stm_result.get('result', {}).get('success'):
            return {
                'result': {'success': False, 'error': 'Failed to retrieve STM items'},
                'consolidated_memories': [],
                'stats': self.memory_stats
            }
        
        stm_items = stm_result.get('result', {}).get('items', [])
        consolidated = []
        
        # Filter items for consolidation
        for item in stm_items:
            importance = item.get('importance', 0)
            
            # Check if meets threshold and not recently consolidated
            if importance >= consolidation_threshold and not self._recently_consolidated(item):
                # Store in LTM
                ltm_result = await self._call_ltm({
                    'operation': 'store',
                    'content': item.get('content', ''),
                    'metadata': {
                        **item.get('metadata', {}),
                        'source': 'stm_consolidation',
                        'original_stm_id': item.get('id'),
                        'consolidation_time': datetime.utcnow().isoformat()
                    }
                }, config.get('ltm_config', {}))
                
                if ltm_result.get('result', {}).get('success'):
                    consolidated.append({
                        'stm_id': item.get('id'),
                        'ltm_id': ltm_result.get('result', {}).get('memory_id'),
                        'content': item.get('content', '')[:100] + '...',
                        'importance': importance
                    })
                    
                    # Track consolidation
                    self.consolidation_history.append({
                        'stm_id': item.get('id'),
                        'timestamp': datetime.utcnow(),
                        'importance': importance
                    })
        
        # Clean up old consolidation history
        cutoff = datetime.utcnow() - timedelta(seconds=config.get('consolidation_interval', 3600))
        self.consolidation_history = [
            h for h in self.consolidation_history 
            if h['timestamp'] > cutoff
        ]
        
        self.memory_stats['items_consolidated'] += len(consolidated)
        
        return {
            'result': {
                'success': True,
                'consolidated_count': len(consolidated),
                'reviewed_count': len(stm_items)
            },
            'consolidated_memories': consolidated,
            'stats': self.memory_stats
        }
    
    async def _cleanup_memories(self, session_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Clean up expired memories from both STM and LTM"""
        results = {
            'stm_cleanup': {},
            'ltm_cleanup': {}
        }
        
        # Cleanup STM
        stm_result = await self._call_stm({
            'operation': 'cleanup',
            'session_id': session_id
        }, config.get('stm_config', {}))
        results['stm_cleanup'] = stm_result.get('result', {})
        
        # LTM cleanup would be more selective
        # For now, we don't auto-cleanup LTM
        results['ltm_cleanup'] = {'message': 'LTM cleanup requires manual intervention'}
        
        return {
            'result': {
                'success': True,
                'cleanup_results': results
            },
            'consolidated_memories': [],
            'stats': self.memory_stats
        }
    
    async def _get_memory_stats(self, session_id: str = None) -> Dict[str, Any]:
        """Get comprehensive memory system statistics"""
        stats = {
            'manager_stats': self.memory_stats,
            'stm_stats': {},
            'ltm_stats': {}
        }
        
        # Get STM stats
        stm_result = await self._call_stm({
            'operation': 'stats',
            'session_id': session_id
        }, {})
        if stm_result.get('result', {}).get('success'):
            stats['stm_stats'] = stm_result.get('result', {})
        
        # Get LTM stats
        ltm_result = await self._call_ltm({
            'operation': 'stats'
        }, {})
        if ltm_result.get('result', {}).get('success'):
            stats['ltm_stats'] = ltm_result.get('result', {})
        
        return {
            'result': {'success': True},
            'consolidated_memories': [],
            'stats': stats
        }
    
    def _calculate_importance(self, content: str, metadata: Dict[str, Any]) -> float:
        """Calculate importance score for memory item"""
        # Handle case where content might not be a string
        if not isinstance(content, str):
            content = str(content) if content is not None else ""
        
        # Handle case where metadata might not be a dict
        if not isinstance(metadata, dict):
            metadata = {}
        
        importance = 0.5  # Base importance
        
        # Content factors
        content_length = len(content)
        if content_length > 200:
            importance += 0.1
        if content_length > 500:
            importance += 0.1
        
        # Metadata factors
        if metadata.get('user_action'):
            importance += 0.2
        
        if metadata.get('error'):
            importance += 0.3
        
        # Handle priority safely
        priority = metadata.get('priority', '')
        if isinstance(priority, str):
            priority = priority.lower()
            if priority == 'high':
                importance += 0.2
            elif priority == 'critical':
                importance += 0.3
        
        # Source factors - handle safely
        source = metadata.get('source', '')
        if isinstance(source, str):
            source = source.lower()
            if source in ['user', 'direct_input']:
                importance += 0.15
            elif source == 'api':
                importance += 0.1
        
        # Existing importance - handle safely
        if 'importance' in metadata:
            existing_importance = metadata['importance']
            if isinstance(existing_importance, (int, float)):
                importance = max(importance, existing_importance)
        
        return min(importance, 1.0)
    
    def _analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query to determine optimal retrieval strategy"""
        # Handle case where query might not be a string
        if not isinstance(query, str):
            query = str(query) if query is not None else ""
        
        query_lower = query.lower()
        
        analysis = {
            'query_type': 'general',
            'check_stm': True,
            'check_ltm': True,
            'temporal_focus': 'both',
            'confidence': 0.5
        }
        
        # Temporal indicators
        recent_keywords = ['just', 'recent', 'now', 'current', 'latest', 'last']
        historical_keywords = ['remember', 'before', 'previous', 'earlier', 'past']
        
        if any(keyword in query_lower for keyword in recent_keywords):
            analysis['temporal_focus'] = 'recent'
            analysis['check_ltm'] = False
            analysis['confidence'] = 0.8
        elif any(keyword in query_lower for keyword in historical_keywords):
            analysis['temporal_focus'] = 'historical'
            analysis['check_stm'] = False
            analysis['confidence'] = 0.8
        
        # Query type classification
        if '?' in query:
            analysis['query_type'] = 'question'
        elif any(word in query_lower for word in ['find', 'search', 'look for']):
            analysis['query_type'] = 'search'
        elif any(word in query_lower for word in ['summary', 'summarize', 'overview']):
            analysis['query_type'] = 'summary'
        
        return analysis
    
    def _combine_and_rank_memories(self, stm_memories: List[Dict], ltm_memories: List[Dict], 
                                  query_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Combine and rank memories from STM and LTM"""
        combined = []
        
        # Add STM memories with recency boost
        for mem in stm_memories:
            combined.append({
                **mem,
                'source': 'stm',
                'combined_score': mem.get('importance', 0.5) * 1.2  # Recency boost
            })
        
        # Add LTM memories with relevance focus
        for mem in ltm_memories:
            combined.append({
                **mem,
                'source': 'ltm',
                'combined_score': mem.get('similarity', 0.5)
            })
        
        # Apply temporal focus adjustments
        if query_analysis['temporal_focus'] == 'recent':
            for mem in combined:
                if mem['source'] == 'stm':
                    mem['combined_score'] *= 1.5
        elif query_analysis['temporal_focus'] == 'historical':
            for mem in combined:
                if mem['source'] == 'ltm':
                    mem['combined_score'] *= 1.3
        
        # Sort by combined score
        combined.sort(key=lambda x: x['combined_score'], reverse=True)
        
        # Remove duplicates (prefer higher score)
        seen_content = set()
        unique_memories = []
        for mem in combined:
            content_key = mem.get('content', '')[:100]  # Use first 100 chars as key
            if content_key not in seen_content:
                seen_content.add(content_key)
                unique_memories.append(mem)
        
        return unique_memories[:20]  # Return top 20
    
    def _recently_consolidated(self, item: Dict[str, Any]) -> bool:
        """Check if an item was recently consolidated"""
        item_id = item.get('id')
        for history in self.consolidation_history:
            if history['stm_id'] == item_id:
                return True
        return False
    
    async def _call_stm(self, inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate calling STM node (in real implementation, would call actual node)"""
        # This would be replaced with actual node execution
        return {
            'result': {'success': True, 'items': []},
            'context': {}
        }
    
    async def _call_ltm(self, inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate calling LTM node (in real implementation, would call actual node)"""
        # This would be replaced with actual node execution
        return {
            'result': {'success': True},
            'memories': []
        }
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        return f'''
# Memory Manager configuration
memory_config = {{
    "consolidation_threshold": {config.get('consolidation_threshold', 0.7)},
    "stm_config": {config.get('stm_config', {})},
    "ltm_config": {config.get('ltm_config', {})},
    "intelligent_routing": {config.get('intelligent_routing', True)},
    "hybrid_search": {config.get('hybrid_search', True)}
}}

# Store through memory manager
store_result = await memory_manager({{
    "operation": "store",
    "content": user_input,
    "metadata": {{
        "source": "user",
        "timestamp": datetime.utcnow().isoformat(),
        "context": current_context
    }},
    "session_id": session_id
}}, {{"config": memory_config}})

# Query with intelligent routing
query_result = await memory_manager({{
    "operation": "query",
    "content": search_query,
    "session_id": session_id
}}, {{"config": memory_config}})

# Use retrieved memories
if query_result["result"]["success"]:
    memories = query_result["result"]["memories"]
    
    # Separate by source for different handling
    stm_memories = [m for m in memories if m.get("source") == "stm"]
    ltm_memories = [m for m in memories if m.get("source") == "ltm"]
    
    # Build enhanced context
    enhanced_context = build_context(
        recent_memories=stm_memories,
        historical_memories=ltm_memories,
        current_query=search_query
    )

# Periodic consolidation
if should_consolidate():
    consolidation_result = await memory_manager({{
        "operation": "consolidate",
        "session_id": session_id
    }}, {{"config": memory_config}})
    
    print(f"Consolidated {{consolidation_result['result']['consolidated_count']}} memories")
'''