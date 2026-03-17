"""
AI Routing Nodes
================
Intent and tool routing nodes for directing workflow execution based on AI decisions.
"""

from typing import Dict, Any, List
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig



class IntentRouterNode(BaseNode):
    """Advanced intent routing with fuzzy matching and multi-action support"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="intent_router",
            name="Intent Router",
            category=NodeCategory.AGENT_CORE,
            description="Routes intents to actions with fuzzy matching and multi-action support",
            icon="🧠",
            inputs=[
                NodePort(
                    id="intent",
                    name="Intent",
                    type="object",
                    required=True,
                    description="Extracted intent with actions"
                ),
                NodePort(
                    id="available_tools",
                    name="Available Tools",
                    type="array",
                    required=True,
                    description="List of available tools/actions"
                )
            ],
            outputs=[
                NodePort(
                    id="routed_actions",
                    name="Routed Actions",
                    type="array",
                    description="Actions to execute with parameters (full context)"
                ),
                NodePort(
                    id="query_data",
                    name="Query Data",
                    type="object",
                    description="Clean parameters for integration nodes"
                ),
                NodePort(
                    id="suggestions",
                    name="Suggestions",
                    type="object",
                    description="Alternative action suggestions"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "routing_mode": {
                            "type": "string",
                            "enum": ["manual", "auto_detect", "hybrid", "template", "direct_tool"],
                            "default": "direct_tool",
                            "title": "Routing Mode",
                            "description": "How to define routes: direct_tool (use LLM's tool selection), auto_detect (from connected nodes), hybrid (both), template (use preset), manual (user-defined)"
                        },
                        "routing_template": {
                            "type": "string",
                            "enum": ["none", "crud_operations", "conversational", "task_automation", "data_processing", "notification_system"],
                            "default": "none",
                            "title": "Routing Template",
                            "description": "Use a preset routing template (only when routing_mode is 'template')"
                        },
                        "routes": {
                            "type": "object",
                            "title": "Manual Routes",
                            "description": "Define custom routes (used in manual and hybrid modes). Format: {\"route_name\": [\"keyword1\", \"keyword2\"]}",
                            "additionalProperties": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "default": {}
                        },
                        "routing_strategy": {
                            "type": "string",
                            "enum": ["direct", "fuzzy", "semantic", "hybrid", "llm_assisted"],
                            "default": "hybrid",
                            "title": "Intent Routing Strategy",
                            "description": "How to match intents to actions: direct (exact), fuzzy (similar), semantic (AI), hybrid (combination), llm_assisted (LLM verification)"
                        },
                        "intent_aliases": {
                            "type": "object",
                            "title": "Intent Aliases",
                            "description": "Map alternative phrasings and synonyms to specific actions",
                            "additionalProperties": {
                                "oneOf": [
                                    {"type": "string"},
                                    {
                                        "type": "object",
                                        "properties": {
                                            "target": {"type": "string"},
                                            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                                            "context_required": {"type": "boolean", "default": False}
                                        }
                                    }
                                ]
                            },
                            "default": {}
                        },
                        "fuzzy_matching": {
                            "type": "object",
                            "title": "Fuzzy Matching Configuration",
                            "description": "Settings for matching similar intent names and handling variations",
                            "properties": {
                                "enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Fuzzy Matching",
                                    "description": "Allow matching of similar but not exact intent names"
                                },
                                "algorithm": {
                                    "type": "string",
                                    "enum": ["levenshtein", "jaro_winkler", "cosine", "soundex"],
                                    "default": "levenshtein",
                                    "title": "Matching Algorithm",
                                    "description": "Algorithm for calculating string similarity"
                                },
                                "threshold": {
                                    "type": "number",
                                    "minimum": 0.1,
                                    "maximum": 1.0,
                                    "default": 0.6,
                                    "title": "Similarity Threshold",
                                    "description": "Minimum similarity score (0.4=permissive, 0.6=balanced, 0.8=strict)"
                                },
                                "max_suggestions": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 10,
                                    "default": 3,
                                    "title": "Max Suggestions",
                                    "description": "Maximum number of alternative actions to suggest"
                                },
                                "case_sensitive": {
                                    "type": "boolean",
                                    "default": False,
                                    "title": "Case Sensitive Matching",
                                    "description": "Consider letter case when matching"
                                },
                                "word_order_matters": {
                                    "type": "boolean",
                                    "default": False,
                                    "title": "Word Order Sensitivity",
                                    "description": "Consider word order in multi-word intents"
                                }
                            }
                        },
                        "multi_action": {
                            "type": "object",
                            "title": "Multi-Action Workflow Support",
                            "description": "Configure handling of requests with multiple actions",
                            "properties": {
                                "enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Multi-Action",
                                    "description": "Allow processing multiple actions in a single request"
                                },
                                "max_actions": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 20,
                                    "default": 5,
                                    "title": "Max Actions Per Request",
                                    "description": "Maximum number of actions to process in one turn"
                                },
                                "execution_mode": {
                                    "type": "string",
                                    "enum": ["sequential", "parallel", "adaptive"],
                                    "default": "sequential",
                                    "title": "Execution Mode",
                                    "description": "How to execute multiple actions: sequential (one-by-one), parallel (simultaneously), adaptive (intelligent)"
                                },
                                "context_chaining": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Context Chaining",
                                    "description": "Pass results from previous actions to subsequent ones"
                                },
                                "stop_on_error": {
                                    "type": "boolean",
                                    "default": False,
                                    "title": "Stop on First Error",
                                    "description": "Stop processing remaining actions if one fails"
                                }
                            }
                        },
                        "confidence_management": {
                            "type": "object",
                            "title": "Confidence Scoring and Thresholds",
                            "description": "Configure confidence-based routing decisions",
                            "properties": {
                                "high_confidence_threshold": {
                                    "type": "number",
                                    "minimum": 0.5,
                                    "maximum": 1.0,
                                    "default": 0.8,
                                    "title": "High Confidence Threshold",
                                    "description": "Threshold for automatic execution without confirmation"
                                },
                                "medium_confidence_threshold": {
                                    "type": "number",
                                    "minimum": 0.3,
                                    "maximum": 0.9,
                                    "default": 0.6,
                                    "title": "Medium Confidence Threshold",
                                    "description": "Threshold for execution with user confirmation"
                                },
                                "low_confidence_action": {
                                    "type": "string",
                                    "enum": ["reject", "suggest", "ask_clarification", "fallback"],
                                    "default": "suggest",
                                    "title": "Low Confidence Action",
                                    "description": "What to do when confidence is below medium threshold"
                                },
                                "enable_confidence_boost": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Confidence Boosting",
                                    "description": "Boost confidence based on context and history"
                                }
                            }
                        },
                        "context_awareness": {
                            "type": "object",
                            "title": "Context-Aware Routing",
                            "description": "Use conversation history and user context for better routing",
                            "properties": {
                                "enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Context Awareness",
                                    "description": "Use conversation context to improve intent routing"
                                },
                                "history_window": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 50,
                                    "default": 10,
                                    "title": "Context History Window",
                                    "description": "Number of previous interactions to consider"
                                },
                                "user_preference_weight": {
                                    "type": "number",
                                    "minimum": 0.0,
                                    "maximum": 1.0,
                                    "default": 0.2,
                                    "title": "User Preference Weight",
                                    "description": "How much to weight user's historical preferences (0.0-1.0)"
                                },
                                "session_coherence": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Maintain Session Coherence",
                                    "description": "Prioritize actions that fit the current session context"
                                }
                            }
                        },
                        "fallback_strategies": {
                            "type": "object",
                            "title": "Fallback and Error Handling",
                            "description": "Configure behavior when intents cannot be matched",
                            "properties": {
                                "enable_fallback": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Fallback Routing",
                                    "description": "Attempt alternative routing when primary fails"
                                },
                                "fallback_actions": {
                                    "type": "array",
                                    "title": "Fallback Actions",
                                    "description": "Ordered list of fallback actions to try",
                                    "items": {
                                        "type": "string",
                                        "enum": ["suggest_similar", "ask_clarification", "show_help", "escalate_human", "use_default"]
                                    },
                                    "default": ["suggest_similar", "ask_clarification"]
                                },
                                "suggestion_limit": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 10,
                                    "default": 5,
                                    "title": "Suggestion Limit",
                                    "description": "Maximum number of alternative actions to suggest"
                                },
                                "human_escalation_threshold": {
                                    "type": "number",
                                    "minimum": 0.0,
                                    "maximum": 0.5,
                                    "default": 0.2,
                                    "title": "Human Escalation Threshold",
                                    "description": "Confidence below which to escalate to human"
                                }
                            }
                        },
                        "performance": {
                            "type": "object",
                            "title": "Performance Configuration",
                            "description": "Optimize routing performance for different use cases",
                            "properties": {
                                "caching_enabled": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Caching",
                                    "description": "Cache routing decisions for repeated intents"
                                },
                                "cache_ttl_seconds": {
                                    "type": "integer",
                                    "minimum": 60,
                                    "maximum": 3600,
                                    "default": 300,
                                    "title": "Cache TTL (seconds)",
                                    "description": "How long to cache routing decisions"
                                },
                                "async_processing": {
                                    "type": "boolean",
                                    "default": True,
                                    "title": "Enable Async Processing",
                                    "description": "Process multiple intents asynchronously"
                                },
                                "timeout_seconds": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "maximum": 60,
                                    "default": 10,
                                    "title": "Routing Timeout (seconds)",
                                    "description": "Maximum time to spend on intent routing"
                                }
                            }
                        }
                    },
                    "required": ["routing_strategy"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Direct Tool Routing (Recommended)",
                        "description": "Use the LLM's tool selection directly - most accurate and efficient",
                        "config": {
                            "routing_mode": "direct_tool",
                            "default_route": "conversation",
                            "confidence_threshold": 0.7
                        }
                    },
                    {
                        "name": "Auto-Detect Connected Nodes",
                        "description": "Automatically discover routes from connected nodes using keyword matching",
                        "config": {
                            "routing_mode": "auto_detect",
                            "routing_strategy": "hybrid",
                            "fuzzy_matching": {
                                "enabled": True,
                                "threshold": 0.6,
                                "algorithm": "levenshtein"
                            },
                            "confidence_management": {
                                "high_confidence_threshold": 0.8,
                                "medium_confidence_threshold": 0.5,
                                "low_confidence_action": "suggest"
                            }
                        }
                    },
                    {
                        "name": "CRUD Operations Template",
                        "description": "Use predefined CRUD routing for database/API operations",
                        "config": {
                            "routing_mode": "template",
                            "routing_template": "crud_operations",
                            "routing_strategy": "hybrid",
                            "fuzzy_matching": {
                                "enabled": True,
                                "threshold": 0.7
                            }
                        }
                    },
                    {
                        "name": "Conversational AI Template",
                        "description": "Pre-configured routing for conversational interfaces",
                        "config": {
                            "routing_mode": "template",
                            "routing_template": "conversational",
                            "routing_strategy": "fuzzy",
                            "context_awareness": {
                                "enabled": True,
                                "history_window": 10,
                                "session_coherence": True
                            }
                        }
                    },
                    {
                        "name": "Hybrid Mode with Custom Routes",
                        "description": "Combine auto-detection with custom route definitions",
                        "config": {
                            "routing_mode": "hybrid",
                            "routes": {
                                "special_action": ["special", "custom", "unique"],
                                "priority_task": ["urgent", "important", "critical"]
                            },
                            "routing_strategy": "hybrid",
                            "intent_aliases": {
                                "make issue": "create_ticket",
                                "new ticket": "create_ticket",
                                "bug report": "create_ticket",
                                "find issues": "search_tickets",
                                "check status": "get_ticket_status",
                                "update ticket": "update_ticket"
                            },
                            "fuzzy_matching": {
                                "enabled": True,
                                "threshold": 0.7,
                                "algorithm": "levenshtein"
                            },
                            "confidence_management": {
                                "high_confidence_threshold": 0.8,
                                "medium_confidence_threshold": 0.6,
                                "low_confidence_action": "ask_clarification"
                            },
                            "fallback_strategies": {
                                "enable_fallback": True,
                                "fallback_actions": ["suggest_similar", "escalate_human"],
                                "human_escalation_threshold": 0.3
                            }
                        }
                    },
                    {
                        "name": "Task Automation Agent",
                        "description": "Fast, reliable routing for automated workflows",
                        "config": {
                            "routing_strategy": "hybrid",
                            "intent_aliases": {
                                "run script": "execute_script",
                                "process data": "data_processing",
                                "backup files": "file_backup",
                                "sync data": "data_synchronization"
                            },
                            "multi_action": {
                                "enabled": True,
                                "max_actions": 10,
                                "execution_mode": "sequential",
                                "context_chaining": True,
                                "stop_on_error": True
                            },
                            "confidence_management": {
                                "high_confidence_threshold": 0.9,
                                "medium_confidence_threshold": 0.7,
                                "low_confidence_action": "reject"
                            },
                            "performance": {
                                "caching_enabled": True,
                                "async_processing": True,
                                "timeout_seconds": 5
                            }
                        }
                    },
                    {
                        "name": "Conversational AI Agent",
                        "description": "Flexible routing for natural conversation with context awareness",
                        "config": {
                            "routing_strategy": "semantic",
                            "intent_aliases": {
                                "tell me about": "get_information",
                                "what is": "get_information",
                                "how do i": "get_instructions",
                                "help me": "provide_assistance",
                                "i want to": "general_intent",
                                "can you": "capability_check"
                            },
                            "fuzzy_matching": {
                                "enabled": True,
                                "threshold": 0.5,
                                "algorithm": "cosine",
                                "word_order_matters": False
                            },
                            "context_awareness": {
                                "enabled": True,
                                "history_window": 15,
                                "user_preference_weight": 0.3,
                                "session_coherence": True
                            },
                            "multi_action": {
                                "enabled": True,
                                "max_actions": 3,
                                "execution_mode": "adaptive"
                            },
                            "confidence_management": {
                                "high_confidence_threshold": 0.7,
                                "medium_confidence_threshold": 0.4,
                                "low_confidence_action": "suggest",
                                "enable_confidence_boost": True
                            }
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Route intents to appropriate handlers based on configuration"""
        print(f"[IntentRouter] Execute called")
        print(f"[IntentRouter] Context keys: {list(context.keys())}")
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            intent_data = inputs.get('intent', {})
            
            print(f"[IntentRouter] Inputs: {inputs}")
            print(f"[IntentRouter] Intent data: {intent_data}")
            
            # Get configuration
            routes = self.config.get('routes', {})
            intent_aliases = self.config.get('intent_aliases', {})
            default_route = self.config.get('default_route', 'conversation')
            confidence_threshold = self.config.get('confidence_threshold', 0.5)
            routing_mode = self.config.get('routing_mode', 'auto_detect')  # manual, auto_detect, hybrid, template, direct_tool
            routing_template = self.config.get('routing_template', 'none')
            
            # Get workflow state
            workflow_state = context.get('workflow_state')
            
            # Direct tool routing mode - use the tool_name from LLM directly
            if routing_mode == 'direct_tool':
                # The LLM has already decided which tool to use
                tool_name = None
                parameters = {}
                confidence = 1.0
                
                if isinstance(intent_data, dict):
                    tool_name = intent_data.get('tool_name') or intent_data.get('tool') or intent_data.get('action')
                    parameters = intent_data.get('parameters', {})
                    confidence = intent_data.get('confidence', 1.0)
                
                if tool_name:
                    print(f"[IntentRouter] Direct tool routing: LLM selected '{tool_name}'")
                    
                    # SIMPLIFIED: Get connected nodes from workflow definition
                    workflow_def = context.get('workflow_definition', {})
                    edges = workflow_def.get('edges', [])
                    nodes = workflow_def.get('nodes', [])
                    
                    # Build a map of node IDs to their labels for quick lookup
                    node_labels = {}
                    for node in nodes:
                        node_id = node.get('id')
                        label = node.get('data', {}).get('label', '').lower()
                        if node_id and label:
                            node_labels[node_id] = label
                    
                    # Find which nodes this router connects to
                    connected_nodes = []
                    for edge in edges:
                        if edge.get('source') == self.node_id:
                            target_id = edge.get('target')
                            if target_id in node_labels:
                                connected_nodes.append({
                                    'id': target_id,
                                    'label': node_labels[target_id]
                                })
                    
                    print(f"[IntentRouter] Connected to {len(connected_nodes)} nodes")
                    
                    # Simple matching: find node whose label matches the tool name
                    matched_node = None
                    tool_name_lower = tool_name.lower()
                    
                    for node in connected_nodes:
                        label = node['label']
                        print(f"[IntentRouter] Checking: '{label}' == '{tool_name_lower}'")
                        
                        # Simple match: exact or contains
                        if label == tool_name_lower or tool_name_lower in label or label in tool_name_lower:
                            matched_node = node['id']
                            print(f"[IntentRouter] ✅ Matched '{tool_name}' → '{matched_node}' (label: '{label}')")
                            break
                    
                    # Use matched node or default
                    if matched_node:
                        route = matched_node
                    else:
                        # Try to find a conversation/default handler
                        for node in connected_nodes:
                            if 'conversation' in node['label'] or 'chat' in node['label']:
                                route = node['id']
                                print(f"[IntentRouter] Using conversation fallback: {route}")
                                break
                        else:
                            route = default_route
                            print(f"[IntentRouter] No match found, using default: {default_route}")
                    
                    # Prepare both output formats
                    full_output = {
                        'route': route,
                        'tool_name': tool_name,
                        'intent': intent_data.get('intent', tool_name),
                        'original_intent': tool_name,
                        'confidence': confidence,
                        'match_type': 'direct_tool',
                        'routed': True,
                        'parameters': parameters
                    }
                    
                    # Clean output for integration nodes
                    clean_output = parameters.copy() if parameters else {}
                    clean_output['operation'] = tool_name  # Auto-generated nodes expect 'operation' field
                    
                    # Send to both output ports
                    self.outputs['routed_actions'] = full_output    # Full context for trigger connections
                    self.outputs['query_data'] = clean_output       # Clean parameters for query_data connections
                    
                    print(f"[IntentRouter] Full output to routed_actions: {full_output}")
                    print(f"[IntentRouter] Clean output to query_data: {clean_output}")
                    
                    if workflow_state and hasattr(workflow_state, 'variables'):
                        workflow_state.variables['_current_route'] = route
                        workflow_state.variables['_current_tool'] = tool_name
                    
                    return full_output
            
            # Load template routes if template mode
            elif routing_mode == 'template' and routing_template != 'none':
                routes = self._load_template_routes(routing_template)
                print(f"[IntentRouter] Loaded template: {routing_template}")
            
            # Auto-detect connected nodes if enabled
            elif routing_mode in ['auto_detect', 'hybrid']:
                detected_routes = self._auto_detect_routes(context)
                if routing_mode == 'auto_detect':
                    routes = detected_routes
                elif routing_mode == 'hybrid':
                    # Merge manual and auto-detected routes
                    routes = {**detected_routes, **routes}
                print(f"[IntentRouter] Auto-detected routes: {list(detected_routes.keys())}")
            
            print(f"[IntentRouter] Routes config: {routes}")
            print(f"[IntentRouter] Looking for routes for intent: {intent_data.get('intent')}")
            
            # Extract intent information
            if isinstance(intent_data, dict):
                intent = intent_data.get('intent', intent_data.get('action', ''))
                confidence = intent_data.get('confidence', 1.0)
                parameters = intent_data.get('parameters', {})
            elif isinstance(intent_data, str):
                intent = intent_data
                confidence = 1.0
                parameters = {}
            else:
                intent = str(intent_data)
                confidence = 1.0
                parameters = {}
            
            # Apply intent aliases
            original_intent = intent
            if intent in intent_aliases:
                intent = intent_aliases[intent]
            
            # Check confidence threshold
            if confidence < confidence_threshold:
                return {
                    'route': 'low_confidence',
                    'intent': intent,
                    'original_intent': original_intent,
                    'confidence': confidence,
                    'reason': f'Confidence {confidence} below threshold {confidence_threshold}',
                    'routed': True,
                    'parameters': parameters
                }
            
            # Handle different route configurations
            if isinstance(routes, dict):
                # Routes is a dictionary mapping route names to keywords
                print(f"[IntentRouter] Routes is a dict, checking intent '{intent}' against keywords")
                
                # First check if intent matches a route name directly
                if intent in routes:
                    print(f"[IntentRouter] Found direct route match for '{intent}'")
                    matched_route = intent
                else:
                    # Check if intent matches any keywords in the routes
                    matched_route = None
                    best_match_score = 0
                    best_match_route = None
                    
                    for route_name, keywords in routes.items():
                        if isinstance(keywords, list):
                            # Check if intent matches any keyword exactly
                            if any(keyword.lower() == intent.lower() for keyword in keywords):
                                print(f"[IntentRouter] Found exact keyword match: '{intent}' in route '{route_name}'")
                                matched_route = route_name
                                break
                    
                    # If no exact match, try fuzzy matching
                    if not matched_route and self.config.get('fuzzy_matching', {}).get('enabled', True):
                        threshold = self.config.get('fuzzy_matching', {}).get('threshold', 0.7)
                        
                        for route_name, keywords in routes.items():
                            if isinstance(keywords, list):
                                for keyword in keywords:
                                    similarity = self._get_similarity(intent.lower(), keyword.lower())
                                    if similarity > best_match_score and similarity >= threshold:
                                        best_match_score = similarity
                                        best_match_route = route_name
                                        print(f"[IntentRouter] Fuzzy match candidate: '{intent}' ~ '{keyword}' (score: {similarity:.2f}) in route '{route_name}'")
                        
                        if best_match_route:
                            matched_route = best_match_route
                            print(f"[IntentRouter] Selected best fuzzy match: route '{matched_route}' with score {best_match_score:.2f}")
                
                if matched_route:
                    print(f"[IntentRouter] Routing to '{matched_route}'")
                    # Set outputs for workflow
                    self.outputs['routed_actions'] = {
                        'intent': intent,
                        'parameters': parameters,
                        'confidence': confidence,
                        'route': matched_route
                    }
                    
                    # Store current route in workflow state for other nodes to access
                    if workflow_state and hasattr(workflow_state, 'variables'):
                        workflow_state.variables['_current_route'] = matched_route
                        workflow_state.variables['_current_intent'] = intent
                        print(f"[IntentRouter] Stored route '{matched_route}' in workflow state")
                    
                    return {
                        'route': matched_route,
                        'intent': intent,
                        'original_intent': original_intent,
                        'confidence': confidence,
                        'matched_rule': f"Route to {matched_route}",
                        'match_type': 'keyword' if matched_route != intent else 'exact',
                        'routed': True,
                        'parameters': parameters,
                        'routed_actions': {
                            'intent': intent,
                            'parameters': parameters,
                            'route': matched_route
                        }
                    }
                else:
                    print(f"[IntentRouter] No route found for intent '{intent}'")
            else:
                # Original list-based routing
                # Find matching route
                for route in routes:
                    route_intents = route.get('intents', [])
                    route_patterns = route.get('patterns', [])
                    output_port = route.get('output_port', route.get('route', 'matched'))
                
                    # Check exact intent match
                    if intent in route_intents:
                        return {
                            'route': output_port,
                            'intent': intent,
                            'original_intent': original_intent,
                            'confidence': confidence,
                            'matched_rule': route,
                            'match_type': 'exact',
                            'routed': True,
                            'parameters': parameters
                        }
                    
                    # Check pattern match
                    for pattern in route_patterns:
                        if self._matches_pattern(intent, pattern):
                            return {
                                'route': output_port,
                                'intent': intent,
                                'original_intent': original_intent,
                                'confidence': confidence,
                                'matched_rule': route,
                                'match_type': 'pattern',
                                'matched_pattern': pattern,
                                'routed': True,
                                'parameters': parameters
                            }
            
            # No route found - use default
            # Store default route in workflow state
            if workflow_state and hasattr(workflow_state, 'variables'):
                workflow_state.variables['_current_route'] = default_route
                workflow_state.variables['_current_intent'] = intent
                
            return {
                'route': default_route,
                'intent': intent,
                'original_intent': original_intent,
                'confidence': confidence,
                'matched_rule': None,
                'match_type': 'default',
                'routed': True,
                'parameters': parameters
            }
            
        except Exception as e:
            return {
                'route': 'error',
                'intent': intent if 'intent' in locals() else 'unknown',
                'error': f'Intent routing failed: {str(e)}',
                'routed': False
            }
    
    def _matches_pattern(self, intent: str, pattern: str) -> bool:
        """Check if intent matches a pattern (supports wildcards and regex)"""
        try:
            import re
            
            # Simple wildcard support
            if '*' in pattern:
                # Convert wildcard to regex
                regex_pattern = pattern.replace('*', '.*')
                return bool(re.match(f'^{regex_pattern}$', intent, re.IGNORECASE))
            
            # Exact match
            return intent.lower() == pattern.lower()
            
        except Exception:
            return False
    
    def _fuzzy_match(self, str1: str, str2: str, threshold: float = 0.6) -> bool:
        """Check if two strings are similar using Levenshtein distance"""
        try:
            from difflib import SequenceMatcher
            similarity = SequenceMatcher(None, str1, str2).ratio()
            return similarity >= threshold
        except Exception:
            return False
    
    def _get_similarity(self, str1: str, str2: str) -> float:
        """Get similarity score between two strings"""
        try:
            from difflib import SequenceMatcher
            return SequenceMatcher(None, str1, str2).ratio()
        except Exception:
            return 0.0
    
    def _auto_detect_routes(self, context: Dict[str, Any]) -> Dict[str, List[str]]:
        """Auto-detect available routes from connected nodes"""
        detected_routes = {}
        
        try:
            # Get workflow information from context
            workflow_state = context.get('workflow_state')
            if not workflow_state:
                return {}
            
            # Get the current node ID and workflow edges
            current_node_id = self.node_id
            workflow_def = context.get('workflow_definition', {})
            edges = workflow_def.get('edges', [])
            nodes = workflow_def.get('nodes', [])
            
            # Find all nodes connected to this router's output
            connected_nodes = []
            for edge in edges:
                if edge.get('source') == current_node_id:
                    target_id = edge.get('target')
                    # Find the target node
                    for node in nodes:
                        if node.get('id') == target_id:
                            connected_nodes.append(node)
                            break
            
            # Generate routes based on connected nodes
            for node in connected_nodes:
                node_type = node.get('type', '')
                node_label = node.get('data', {}).get('label', '')
                node_config = node.get('data', {}).get('config', {})
                
                # Generate route name from node type or label
                route_name = self._generate_route_name(node_type, node_label)
                
                # Generate keywords based on node type and configuration
                keywords = self._generate_keywords(node_type, node_label, node_config)
                
                if route_name and keywords:
                    detected_routes[route_name] = keywords
            
            # Add common route patterns if no specific routes detected
            if not detected_routes:
                detected_routes = self._get_default_routes()
            
        except Exception as e:
            print(f"[IntentRouter] Error in auto-detect: {str(e)}")
            detected_routes = self._get_default_routes()
        
        return detected_routes
    
    def _generate_route_name(self, node_type: str, node_label: str) -> str:
        """Generate a route name from node information"""
        # Prioritize label over type
        if node_label:
            # Clean and normalize the label
            import re
            route_name = re.sub(r'[^a-zA-Z0-9_]', '_', node_label.lower())
            return route_name
        
        # Map common node types to route names
        type_mapping = {
            'notion_integration': 'notion_action',
            'slack_integration': 'slack_action',
            'github_integration': 'github_action',
            'database': 'database_operation',
            'http_request': 'api_call',
            'llm_intent_processor': 'ai_processing',
            'generic_api': 'external_api'
        }
        
        return type_mapping.get(node_type, node_type)
    
    def _generate_keywords(self, node_type: str, node_label: str, node_config: Dict) -> List[str]:
        """Generate keywords for routing based on node information"""
        keywords = []
        
        # Extract keywords from label
        if node_label:
            # Split label into words and use as keywords
            import re
            words = re.findall(r'\w+', node_label.lower())
            keywords.extend(words)
        
        # Add type-specific keywords
        type_keywords = {
            'notion_integration': ['notion', 'page', 'database', 'workspace'],
            'slack_integration': ['slack', 'message', 'channel', 'notify'],
            'github_integration': ['github', 'repo', 'issue', 'pull', 'pr'],
            'database': ['query', 'store', 'fetch', 'database', 'sql'],
            'http_request': ['api', 'request', 'http', 'webhook'],
            'email': ['email', 'send', 'mail', 'notify'],
            'llm_intent_processor': ['ai', 'process', 'analyze', 'understand']
        }
        
        if node_type in type_keywords:
            keywords.extend(type_keywords[node_type])
        
        # Extract operation from config if available
        operation = node_config.get('operation', '')
        if operation:
            keywords.append(operation.lower())
            # Split operation name (e.g., 'create_page' -> ['create', 'page'])
            keywords.extend(operation.lower().split('_'))
        
        # Remove duplicates and return
        return list(set(keywords))
    
    def _get_default_routes(self) -> Dict[str, List[str]]:
        """Get default routing patterns when auto-detection fails"""
        return {
            'general_action': ['action', 'do', 'execute', 'run'],
            'query_action': ['find', 'search', 'get', 'list', 'show'],
            'create_action': ['create', 'new', 'add', 'make'],
            'update_action': ['update', 'edit', 'modify', 'change'],
            'delete_action': ['delete', 'remove', 'destroy'],
            'help_action': ['help', 'assist', 'support', 'guide']
        }
    
    def _load_template_routes(self, template_name: str) -> Dict[str, List[str]]:
        """Load predefined routing templates"""
        templates = {
            'crud_operations': {
                'create': ['create', 'new', 'add', 'make', 'generate', 'build', 'insert'],
                'read': ['read', 'get', 'find', 'search', 'list', 'show', 'view', 'fetch', 'retrieve'],
                'update': ['update', 'edit', 'modify', 'change', 'set', 'alter', 'revise'],
                'delete': ['delete', 'remove', 'destroy', 'drop', 'clear', 'erase', 'purge']
            },
            'conversational': {
                'greeting': ['hello', 'hi', 'hey', 'greetings', 'good morning', 'good afternoon'],
                'help': ['help', 'assist', 'support', 'guide', 'how to', 'what can you'],
                'information': ['tell me', 'what is', 'explain', 'describe', 'about', 'info'],
                'confirmation': ['yes', 'no', 'confirm', 'agree', 'cancel', 'ok', 'sure'],
                'farewell': ['bye', 'goodbye', 'see you', 'later', 'thanks', 'thank you']
            },
            'task_automation': {
                'schedule': ['schedule', 'plan', 'set reminder', 'calendar', 'appointment', 'meeting'],
                'execute': ['run', 'execute', 'start', 'launch', 'trigger', 'initiate'],
                'monitor': ['monitor', 'watch', 'track', 'observe', 'check', 'status'],
                'report': ['report', 'summary', 'analytics', 'metrics', 'statistics', 'insights'],
                'notify': ['notify', 'alert', 'inform', 'send', 'message', 'email']
            },
            'data_processing': {
                'import': ['import', 'upload', 'load', 'ingest', 'bring in'],
                'export': ['export', 'download', 'save', 'backup', 'extract'],
                'transform': ['transform', 'convert', 'format', 'process', 'clean'],
                'analyze': ['analyze', 'calculate', 'compute', 'evaluate', 'assess'],
                'visualize': ['visualize', 'chart', 'graph', 'plot', 'display', 'render']
            },
            'notification_system': {
                'email': ['email', 'mail', 'send email', 'compose', 'message'],
                'slack': ['slack', 'channel', 'dm', 'direct message', 'notify team'],
                'sms': ['sms', 'text', 'mobile', 'phone', 'send text'],
                'webhook': ['webhook', 'callback', 'trigger', 'post', 'notify system'],
                'push': ['push', 'notification', 'alert', 'badge', 'popup']
            }
        }
        
        return templates.get(template_name, self._get_default_routes())
    
    def generate_code(self, language: str = "python") -> str:
        aliases = self.config.get('intent_aliases', {})
        fuzzy = self.config.get('fuzzy_matching', {})
        multi = self.config.get('multi_action', {})
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Route intents to actions with advanced matching"""
    import difflib
    
    intent = input_data.get('intent', {{}})
    available_tools = input_data.get('available_tools', [])
    
    aliases = {json.dumps(aliases)}
    fuzzy_enabled = {fuzzy.get('enabled', True)}
    fuzzy_threshold = {fuzzy.get('threshold', 0.6)}
    max_suggestions = {fuzzy.get('max_suggestions', 3)}
    multi_enabled = {multi.get('enabled', True)}
    max_actions = {multi.get('max_actions', 5)}
    
    # Get tool names for matching
    tool_names = [t['name'] for t in available_tools if isinstance(t, dict)]
    all_names = list(tool_names) + list(aliases.keys())
    
    routed_actions = []
    suggestions = {{}}
    
    # Handle single or multi-action intents
    actions = intent.get('actions', [])
    if not actions and 'action' in intent:
        actions = [intent]
    
    for action_data in actions[:max_actions] if multi_enabled else actions[:1]:
        action_name = action_data.get('action') or action_data.get('tool')
        
        if not action_name:
            continue
        
        # Direct match
        matched_tool = None
        if action_name in tool_names:
            matched_tool = action_name
        # Check aliases
        elif action_name.lower() in aliases:
            matched_tool = aliases[action_name.lower()]
        # Fuzzy match
        elif fuzzy_enabled:
            matches = difflib.get_close_matches(
                action_name.lower(), 
                [n.lower() for n in all_names], 
                n=max_suggestions + 1, 
                cutoff=fuzzy_threshold
            )
            
            if matches:
                # Find the actual tool name
                for match in matches:
                    if match in [t.lower() for t in tool_names]:
                        matched_tool = next(t for t in tool_names if t.lower() == match)
                        break
                    elif match in aliases:
                        matched_tool = aliases[match]
                        break
                
                # Store other matches as suggestions
                if len(matches) > 1:
                    suggestions[action_name] = matches[1:max_suggestions+1]
        
        if matched_tool:
            routed_actions.append({{
                'tool': matched_tool,
                'parameters': action_data.get('parameters', {{}})
            }})
        else:
            # Get suggestions even if no match
            if fuzzy_enabled:
                close_matches = difflib.get_close_matches(
                    action_name.lower(),
                    [n.lower() for n in all_names],
                    n=max_suggestions,
                    cutoff=0.4
                )
                if close_matches:
                    suggestions[action_name] = close_matches
    
    return {{
        'routed_actions': routed_actions,
        'suggestions': suggestions
    }}
'''



class ToolRouterNode(BaseNode):
    """Route requests to appropriate tools based on intent"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="tool_router",
            name="Tool Router",
            category=NodeCategory.AGENT_CORE,
            description="Route detected intents to appropriate tools",
            icon="🧠",
            inputs=[
                NodePort(
                    id="intent",
                    name="Intent",
                    type="string",
                    required=True,
                    description="Detected intent/tool name"
                ),
                NodePort(
                    id="parameters",
                    name="Parameters",
                    type="object",
                    required=True,
                    description="Extracted parameters"
                )
            ],
            outputs=[
                NodePort(
                    id="tool_call",
                    name="Tool Call",
                    type="object",
                    description="Formatted tool call"
                ),
                NodePort(
                    id="unknown",
                    name="Unknown",
                    type="object",
                    description="Triggers for unknown intents"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "tool_mappings": {
                            "type": "object",
                            "title": "Tool Mappings",
                            "description": "Map intents to tool configurations",
                            "additionalProperties": {
                                "type": "object",
                                "properties": {
                                    "tool_name": {"type": "string"},
                                    "integration": {"type": "string"},
                                    "method": {"type": "string"},
                                    "parameter_mapping": {"type": "object"}
                                }
                            }
                        },
                        "default_response": {
                            "type": "string",
                            "title": "Default Response",
                            "default": "I don't understand that request.",
                            "description": "Response for unknown intents"
                        }
                    },
                    "required": ["tool_mappings"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute tool routing with advanced selection logic"""
        import re
        from difflib import SequenceMatcher
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        request_data = inputs.get('request', {})
        
        # Get available tools and routing configuration
        available_tools = self.config.get('tools', [])
        selection_mode = self.config.get('selection_mode', 'first_match')
        confidence_threshold = self.config.get('confidence_threshold', 0.5)
        
        # Extract intent, action, and query text
        intent = request_data.get('intent', '')
        action = request_data.get('action', '')
        query = request_data.get('query', request_data.get('text', ''))
        search_text = intent or action or query
        
        if not available_tools:
            return {
                'tool_call': None,
                'selected': False,
                'error': 'No tools configured'
            }
        
        selected_tool = None
        confidence_score = 0.0
        
        if selection_mode == 'first_match':
            # Simple first match based on triggers
            for tool in available_tools:
                triggers = tool.get('triggers', [])
                if any(trigger.lower() in search_text.lower() for trigger in triggers):
                    selected_tool = tool
                    confidence_score = 0.8
                    break
                    
        elif selection_mode == 'best_match':
            # Find best matching tool based on triggers and keywords
            best_score = 0.0
            
            for tool in available_tools:
                score = self._calculate_tool_score(search_text, tool)
                if score > best_score and score >= confidence_threshold:
                    best_score = score
                    selected_tool = tool
                    confidence_score = score
                    
        elif selection_mode == 'scoring':
            # Score all tools and return ranked results
            tool_scores = []
            
            for tool in available_tools:
                score = self._calculate_tool_score(search_text, tool)
                if score >= confidence_threshold:
                    tool_scores.append({
                        'tool': tool,
                        'score': score
                    })
            
            # Sort by score descending
            tool_scores.sort(key=lambda x: x['score'], reverse=True)
            
            if tool_scores:
                selected_tool = tool_scores[0]['tool']
                confidence_score = tool_scores[0]['score']
                
                return {
                    'tool_call': {
                        'tool': selected_tool.get('name', 'unknown'),
                        'params': request_data.get('parameters', {}),
                        'confidence': confidence_score
                    },
                    'selected': True,
                    'all_scores': tool_scores,
                    'selection_mode': selection_mode
                }
        
        # Fallback to first tool if no match found
        if not selected_tool and available_tools:
            selected_tool = available_tools[0]
            confidence_score = 0.3  # Low confidence for fallback
        
        if selected_tool:
            return {
                'tool_call': {
                    'tool': selected_tool.get('name', 'unknown'),
                    'params': request_data.get('parameters', {}),
                    'confidence': confidence_score
                },
                'selected': True,
                'selection_mode': selection_mode
            }
        else:
            return {
                'tool_call': None,
                'selected': False,
                'error': 'No suitable tools found',
                'selection_mode': selection_mode
            }
    
    def _calculate_tool_score(self, search_text: str, tool: dict) -> float:
        """Calculate matching score for a tool based on triggers and keywords"""
        from difflib import SequenceMatcher
        import re
        
        if not search_text:
            return 0.0
            
        search_lower = search_text.lower()
        score = 0.0
        
        # Check exact trigger matches (highest weight)
        triggers = tool.get('triggers', [])
        for trigger in triggers:
            if trigger.lower() in search_lower:
                score += 0.8
                
        # Check fuzzy matches for triggers
        for trigger in triggers:
            similarity = SequenceMatcher(None, search_lower, trigger.lower()).ratio()
            if similarity > 0.6:
                score += similarity * 0.6
                
        # Check keywords (medium weight)
        keywords = tool.get('keywords', [])
        for keyword in keywords:
            if keyword.lower() in search_lower:
                score += 0.5
                
        # Check tool name and description (lower weight)
        tool_name = tool.get('name', '').lower()
        description = tool.get('description', '').lower()
        
        if tool_name in search_lower:
            score += 0.4
            
        # Fuzzy match on description
        if description:
            desc_similarity = SequenceMatcher(None, search_lower, description).ratio()
            if desc_similarity > 0.3:
                score += desc_similarity * 0.3
        
        # Normalize score to 0-1 range
        return min(score, 1.0)
    
    def generate_code(self, language: str = "python") -> str:
        mappings = self.config.get('tool_mappings', {})
        default_response = self.config.get('default_response', "I don't understand that request.")
        
        return f'''
async def {self.node_id.replace('-', '_')}(intent, parameters, context):
    """Route intent to appropriate tool"""
    tool_mappings = {json.dumps(mappings, indent=4)}
    
    if intent in tool_mappings:
        tool_config = tool_mappings[intent]
        
        # Map parameters according to configuration
        mapped_params = parameters.copy()
        if 'parameter_mapping' in tool_config:
            for old_key, new_key in tool_config['parameter_mapping'].items():
                if old_key in mapped_params:
                    mapped_params[new_key] = mapped_params.pop(old_key)
        
        return {{
            'route': 'tool_call',
            'tool_name': tool_config['tool_name'],
            'integration': tool_config.get('integration'),
            'method': tool_config.get('method'),
            'parameters': mapped_params
        }}
    else:
        return {{
            'route': 'unknown',
            'intent': intent,
            'parameters': parameters,
            'message': '{default_response}'
        }}
'''


