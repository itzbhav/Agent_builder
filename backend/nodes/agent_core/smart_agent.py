"""
Smart Agent Node
================
Unified AI orchestrator that combines intent processing, reasoning, planning,
and integration routing with dynamic discovery capabilities.
"""

from typing import Dict, Any, List, Optional, Union
import json
import asyncio
import os
from datetime import datetime
from pathlib import Path
import difflib
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class SmartAgentNode(BaseNode):
    """
    Smart Agent that auto-discovers integrations and handles complete AI processing pipeline:
    - Intent understanding and processing  
    - Chain of thought reasoning
    - Task decomposition and planning
    - Integration routing and execution
    - Memory integration
    - Response synthesis
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        # Reduced logging: removed initialization log
        
        # Internal state
        self.discovered_integrations: Dict[str, Dict[str, Any]] = {}
        self.available_tools: Dict[str, Dict[str, Any]] = {}
        self.conversation_history: List[Dict[str, Any]] = []
        self.execution_context: Dict[str, Any] = {}
        self.memory_nodes: Dict[str, str] = {}  # memory_type -> node_id
        
        # ENHANCED: Lightweight semantic memory storage
        self.conversation_embeddings: List[List[float]] = []
        self.conversation_texts: List[str] = []
        self.conversation_metadata: List[Dict[str, Any]] = []
        
        # ENHANCED: Cross-turn integration data preservation for reference resolution
        self.persistent_integration_data: Dict[str, Any] = {}  # session_id -> integration_results
        
        # ENHANCED: Multi-stage stateful execution engine
        self.execution_state = {
            "session_id": None,
            "original_request": "",
            "execution_plan": {},
            "completed_steps": [],
            "pending_steps": [],
            "current_stage": 0,
            "step_results": {},
            "context_data": {},
            "dependency_graph": {},
            "parallel_groups": [],
            "total_stages": 0,
            "started_at": None,
            "stage_timestamps": []
        }
        
        # Processing pipeline components
        self.intent_processor = None
        self.reasoning_engine = None  
        self.task_planner = None
        self.integration_router = None
        self.dependency_analyzer = None
        
        # Initialize discovery on first execution
        self._discovery_complete = False
        
        # Load available LLM configurations for the dropdown
        self._update_llm_config_options()
    
    def _update_llm_config_options(self):
        """Update LLM configuration options with two-tier provider selection"""
        # PERFORMANCE: Only reload if cache is empty or stale
        import time
        if hasattr(self, '_config_cache_timestamp'):
            if time.time() - self._config_cache_timestamp < 30:  # Cache for 30 seconds
                return
        
        try:
            from core.llm_providers import llm_registry, LLMProvider
            self._config_cache_timestamp = time.time()
            
            # Get all named providers
            named_providers = llm_registry.list_named_providers()
            
            # Set up provider types
            self.provider_types = ["openai", "anthropic", "azure_openai", "google", "local"]
            self.provider_type_titles = ["OpenAI", "Anthropic", "Azure OpenAI", "Google", "Local"]
            
            # Group configurations by provider type
            self.configs_by_provider = {}
            for provider in named_providers:
                if provider.enabled and provider.api_key:
                    provider_type = provider.provider.value
                    
                    if provider_type not in self.configs_by_provider:
                        self.configs_by_provider[provider_type] = []
                    
                    # Create config entry
                    model_info = f" - {provider.default_model}" if provider.default_model else ""
                    org_info = f" ({provider.organization})" if provider.organization else ""
                    
                    self.configs_by_provider[provider_type].append({
                        'config_name': provider.config_name,
                        'display_name': f"{provider.config_name}{model_info}{org_info}",
                        'provider_config': provider
                    })
            
            # Set default options (will be updated dynamically based on provider selection)
            self.llm_config_options = ["not_configured"] 
            self.llm_config_titles = ["⚠️ Select provider type first"]
            
            # Store provider mapping for validation
            self.provider_mapping = {}
            for provider in named_providers:
                self.provider_mapping[provider.config_name] = provider
            
            # Only log if there are configurations to group
            if len(named_providers) > 0:
                enabled_types = [ptype for ptype, configs in self.configs_by_provider.items() if configs]
                if enabled_types:
                    print(f"[SmartAgent] Ready: {', '.join(enabled_types)} providers available")
            
        except Exception as e:
            print(f"[SmartAgent] Failed to load LLM configs: {e}")
            # Set fallback options
            self.provider_types = ["not_configured"]
            self.provider_type_titles = ["⚠️ LLM Config Error"]
            self.llm_config_options = ["not_configured"]
            self.llm_config_titles = ["⚠️ Click 'LLM Config' in toolbar"]
            self.configs_by_provider = {}
            self.provider_mapping = {}
    
    def get_configurations_for_provider(self, provider_type: str) -> tuple:
        """Get configurations for a specific provider type (for frontend)"""
        configs = self.configs_by_provider.get(provider_type, [])
        
        if not configs:
            return (["not_configured"], ["⚠️ No configurations for this provider - Add in LLM Config"])
        
        config_names = [config['config_name'] for config in configs]
        display_names = [config['display_name'] for config in configs]
        
        return (config_names, display_names)
    
    def _get_current_llm_config_options(self) -> tuple:
        """Get current LLM configuration options dynamically for API (cached for performance)"""
        # PERFORMANCE: Cache config options to reduce file I/O
        import time
        if hasattr(self, '_cached_config_options') and hasattr(self, '_config_cache_timestamp'):
            if time.time() - self._config_cache_timestamp < 30:
                return self._cached_config_options
        
        try:
            from core.llm_providers import llm_registry
            
            # Only reload from file when cache is stale
            try:
                from core.llm_providers import (
                    LLMProvider, OpenAIConfig, AnthropicConfig, 
                    AzureOpenAIConfig, GoogleConfig, LocalModelConfig, CustomProviderConfig
                )
                
                # Clear current registry completely
                llm_registry.named_providers.clear()
                llm_registry.providers.clear()
                
                # Direct file loading without circular import
                llm_config_file = Path("storage/llm_config.json")
                if llm_config_file.exists():
                    with open(llm_config_file) as f:
                        config_data = json.load(f)
                        for provider_data in config_data.get("providers", []):
                            provider_type = LLMProvider(provider_data["provider"])
                            
                            # Ensure config_name exists (for backward compatibility)
                            if "config_name" not in provider_data:
                                provider_data["config_name"] = f"{provider_type.value.title()} Default"
                            
                            if provider_type == LLMProvider.OPENAI:
                                config = OpenAIConfig(**provider_data)
                                llm_registry.register_provider(config)
                            elif provider_type == LLMProvider.ANTHROPIC:
                                config = AnthropicConfig(**provider_data)
                                llm_registry.register_provider(config)
                            elif provider_type == LLMProvider.AZURE_OPENAI:
                                config = AzureOpenAIConfig(**provider_data)
                                llm_registry.register_provider(config)
                            elif provider_type == LLMProvider.GOOGLE:
                                config = GoogleConfig(**provider_data)
                                llm_registry.register_provider(config)
                            elif provider_type == LLMProvider.LOCAL:
                                config = LocalModelConfig(**provider_data)
                                llm_registry.register_provider(config)
                            elif provider_type == LLMProvider.CUSTOM:
                                config = CustomProviderConfig(**provider_data)
                                llm_registry.register_provider(config)
                    
                    enabled_count = len([p for p in llm_registry.list_named_providers() if p.enabled and p.api_key])
                    # Only log if there's an issue or no configs found
                    if enabled_count == 0:
                        print(f"[SmartAgent] Warning: No enabled LLM configs found")
                else:
                    print(f"[SmartAgent] LLM config file not found")
                    
            except Exception as reload_error:
                print(f"[SmartAgent] Could not reload configurations: {reload_error}")
                import traceback
                traceback.print_exc()
            
            # Get all named providers fresh from registry  
            named_providers = llm_registry.list_named_providers()
            enabled_providers = [p for p in named_providers if p.enabled and p.api_key]
            
            if not enabled_providers:
                return (["not_configured"], ["⚠️ No LLM configurations - Click 'LLM Config' to add"])
            
            config_names = []
            config_titles = []
            
            for provider in enabled_providers:
                config_names.append(provider.config_name)
                
                # Create display title with current values
                provider_type = provider.provider.value.title()
                model_info = f" - {provider.default_model}" if provider.default_model else ""
                org_info = f" ({provider.organization})" if provider.organization else ""
                
                config_titles.append(f"{provider.config_name} ({provider_type}{model_info}){org_info}")
            
            # Cache the result for performance
            result = (config_names, config_titles)
            self._cached_config_options = result
            return result
            
        except Exception as e:
            print(f"[SmartAgent] Error getting current LLM options: {e}")
            return (["not_configured"], ["⚠️ LLM Config Error - Click 'LLM Config' in toolbar"])
    
    def get_definition(self) -> NodeDefinition:
        # PERFORMANCE: Only refresh LLM config if needed (cached)
        self._update_llm_config_options()
        
        # Note: Discovery will happen when workflow context is available
        # The discovered integrations will be shown in the schema as read-only fields
        return NodeDefinition(
            id="smart_agent",
            name="Smart Agent",
            category=NodeCategory.AGENT_CORE,
            description="Intelligent agent that auto-discovers integrations and handles complete AI processing",
            icon="🤖",
            inputs=[
                NodePort(
                    id="user_input",
                    name="User Input",
                    type="object",
                    required=True,
                    description="User message and conversation context"
                ),
                NodePort(
                    id="integration_results",
                    name="Integration Results", 
                    type="any",  # FLEXIBLE: Accept both object (single result) and array (multiple results)
                    required=False,
                    description="Results from executed integration operations (object or array)"
                )
            ],
            outputs=[
                NodePort(
                    id="integration_requests",
                    name="Integration Requests", 
                    type="array",
                    description="Requests to execute on integration nodes"
                ),
                NodePort(
                    id="final_response",
                    name="Final Response",
                    type="object", 
                    description="Formatted response to user"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        # LLM Configuration (Two-Tier Selection)
                        "llm_provider_type": {
                            "type": "string",
                            "title": "LLM Provider Type",
                            "description": "Select the type of LLM provider to use",
                            "enum": getattr(self, 'provider_types', ["openai", "anthropic", "azure_openai", "google"]),
                            "enumTitles": getattr(self, 'provider_type_titles', ["OpenAI", "Anthropic", "Azure OpenAI", "Google"]),
                            "default": ""
                        },
                        "llm_configuration": {
                            "type": "string", 
                            "title": "LLM Configuration",
                            "description": "Select specific configuration for the chosen provider type",
                            **dict(zip(["enum", "enumTitles"], self._get_current_llm_config_options())),
                            "default": ""
                        },
                        
                        # Agent Personality (User-Friendly)
                        "agent_style": {
                            "type": "string",
                            "enum": ["professional", "casual", "technical", "friendly", "concise"],
                            "default": "professional",
                            "title": "Agent Style",
                            "description": "How the agent communicates with users"
                        },
                        "response_format": {
                            "type": "string", 
                            "enum": ["conversational", "structured", "bullet_points", "detailed"],
                            "default": "conversational",
                            "title": "Response Format",
                            "description": "Format for agent responses"
                        },
                        
                        # AI Capabilities (Advanced - Optional)
                        "reasoning_enabled": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Smart Reasoning",
                            "description": "Use chain-of-thought reasoning for complex queries"
                        },
                        "planning_enabled": {
                            "type": "boolean", 
                            "default": True,
                            "title": "Enable Task Planning",
                            "description": "Automatically plan multi-step tasks"
                        },
                        "memory_enabled": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Memory",
                            "description": "Remember conversation context and important information"
                        },
                        
                        # Performance Settings (Advanced)
                        "max_parallel_operations": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 10,
                            "default": 3,
                            "title": "Max Parallel Operations",
                            "description": "How many integrations to execute simultaneously"
                        },
                        "timeout_seconds": {
                            "type": "integer",
                            "minimum": 10,
                            "maximum": 300,
                            "default": 60,
                            "title": "Operation Timeout",
                            "description": "Maximum time for AI processing and integration calls"
                        },
                        
                        # Auto-Discovery Settings (Read-Only - Populated Automatically)
                        "discovered_integrations": {
                            "type": "array",
                            "title": "Discovered Integrations",
                            "description": "Auto-discovered integration nodes (read-only)",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "node_id": {"type": "string"},
                                    "integration_type": {"type": "string"},
                                    "available_operations": {"type": "array"},
                                    "description": {"type": "string"}
                                }
                            },
                            "default": [],
                            "readOnly": True
                        },
                        "available_tools": {
                            "type": "array",
                            "title": "Available Tools",
                            "description": "Auto-discovered tools from integrations (read-only)",
                            "default": [],
                            "readOnly": True
                        }
                    },
                    "required": [],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Customer Support Agent",
                        "description": "Fast, cost-effective agent - select a GPT-3.5 configuration",
                        "config": {
                            "llm_provider_config": "OpenAI Dev",  # Example: user selects specific config
                            "model_override": "gpt-3.5-turbo",
                            "agent_style": "friendly",
                            "response_format": "conversational",
                            "reasoning_enabled": False,
                            "planning_enabled": False,
                            "memory_enabled": True,
                            "max_parallel_operations": 2,
                            "timeout_seconds": 30
                        }
                    },
                    {
                        "name": "Business Intelligence Agent", 
                        "description": "Advanced analysis - select Claude or GPT-4 configuration",
                        "config": {
                            "llm_provider_config": "Claude Personal",  # Example: user selects Claude config
                            "agent_style": "professional", 
                            "response_format": "structured",
                            "reasoning_enabled": True,
                            "planning_enabled": True,
                            "memory_enabled": True,
                            "max_parallel_operations": 3,
                            "timeout_seconds": 90
                        }
                    },
                    {
                        "name": "Production Agent",
                        "description": "Enterprise agent with production credentials",
                        "config": {
                            "llm_provider_config": "OpenAI Production",  # Example: production config
                            "model_override": "gpt-4",
                            "agent_style": "professional",
                            "response_format": "structured", 
                            "reasoning_enabled": True,
                            "planning_enabled": True,
                            "memory_enabled": True,
                            "max_parallel_operations": 3,
                            "timeout_seconds": 60
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Main execution method - handles complete AI agent workflow"""
        try:
            # Validate LLM configuration first
            llm_validation = await self._validate_llm_configuration()
            if not llm_validation['valid']:
                return await self._create_llm_config_error(llm_validation['error'], llm_validation['suggestion'])
            
            # PERFORMANCE: Only perform discovery once per workflow
            if not self._discovery_complete:
                await self._perform_discovery(context)
                self._discovery_complete = True
            # Skip re-discovery on subsequent executions for performance
            
            inputs = context.get('inputs', {})
            user_input = inputs.get('user_input', {})
            raw_integration_results = inputs.get('integration_results', [])
            
            # FLEXIBLE: Handle both single objects and arrays for integration results
            integration_results = []
            if raw_integration_results:
                if isinstance(raw_integration_results, list):
                    integration_results = raw_integration_results
                elif isinstance(raw_integration_results, dict):
                    # Single object - convert to array
                    # Converting single result to array (reduced logging)
                    integration_results = [raw_integration_results]
                else:
                    print(f"[SmartAgent] Warning: Unexpected integration result type: {type(raw_integration_results)}")
                    integration_results = []
            
            # ENHANCED: Extract real session ID from trigger data
            session_id = context.get('session_id', 'default')
            
            # Try to get session ID from trigger_data (from HTTP endpoint)
            trigger_data = context.get('trigger_data', {})
            if trigger_data and 'session_id' in trigger_data:
                session_id = trigger_data['session_id']
                print(f"[SmartAgent] Using session ID from trigger: {session_id}")
                
            # ENHANCED: Load conversation history for context preservation
            conversation_history = []
            if trigger_data and 'conversation_history' in trigger_data:
                conversation_history = trigger_data['conversation_history']
                print(f"[SmartAgent] Loaded conversation history: {len(conversation_history)} messages")
            
            if integration_results:
                # Processing integration results - check if more stages needed
                # Processing integration results (reduced logging)
                return await self._process_integration_results_enhanced(integration_results, context)
            else:
                # Processing user input - start new multi-stage execution
                # Starting multi-stage analysis (reduced logging)
                self._initialize_execution_state(session_id, user_input, conversation_history)
                return await self._process_user_input_enhanced(user_input, context)
                
        except Exception as e:
            self.logger.error(f"Smart Agent execution failed: {e}")
            return await self._handle_error(e, context)
    
    async def _validate_llm_configuration(self) -> Dict[str, Any]:
        """Validate LLM configuration and provide helpful error messages"""
        try:
            from core.llm_providers import llm_registry
            
            # Use named providers for better configuration management
            named_providers = llm_registry.list_named_providers()
            enabled_providers = [p for p in named_providers if p.enabled and p.api_key]
            
            if not named_providers:
                return {
                    'valid': False,
                    'error': 'No LLM provider configurations found.',
                    'suggestion': 'Click "LLM Config" in the top toolbar to add LLM provider configurations.'
                }
            
            if not enabled_providers:
                configured_but_disabled = [p for p in named_providers if not p.enabled]
                missing_keys = [p for p in named_providers if p.enabled and not p.api_key]
                
                if missing_keys:
                    config_name = missing_keys[0].config_name
                    return {
                        'valid': False,
                        'error': f'"{config_name}" configuration is missing API key.',
                        'suggestion': f'Click "LLM Config" and add the API key for "{config_name}".'
                    }
                elif configured_but_disabled:
                    config_name = configured_but_disabled[0].config_name
                    return {
                        'valid': False,
                        'error': f'"{config_name}" configuration is disabled.',
                        'suggestion': f'Click "LLM Config" and enable "{config_name}" or select a different configuration.'
                    }
                else:
                    return {
                        'valid': False,
                        'error': 'No valid LLM configurations found.',
                        'suggestion': 'Click "LLM Config" to create or fix LLM provider configurations.'
                    }
            
            # Check selected provider configuration (two-tier selection)
            provider_type = self.config.get('llm_provider_type', '')
            config_name = self.config.get('llm_configuration', '')
            
            if not provider_type:
                return {
                    'valid': False,
                    'error': 'No LLM provider type selected.',
                    'suggestion': 'Please select an LLM provider type in Smart Agent settings.'
                }
            
            if not config_name:
                # Check if there are configurations for this provider type
                available_configs = [p.config_name for p in enabled_providers if p.provider.value == provider_type]
                if available_configs:
                    return {
                        'valid': False,
                        'error': f'No {provider_type} configuration selected.',
                        'suggestion': f'Please select from: {", ".join(available_configs)}'
                    }
                else:
                    return {
                        'valid': False,
                        'error': f'No {provider_type} configurations available.',
                        'suggestion': f'Click "LLM Config" to add a {provider_type} configuration.'
                    }
            elif config_name == 'not_configured':
                return {
                    'valid': False,
                    'error': f'No {provider_type} configurations available.',
                    'suggestion': f'Click "LLM Config" to add a {provider_type} configuration.'
                }
            else:
                # Find specific provider by config name using registry
                selected_provider = llm_registry.get_named_provider(config_name)
                
                if selected_provider:
                    # Verify provider type matches selection
                    if selected_provider.provider.value != provider_type:
                        return {
                            'valid': False,
                            'error': f'Configuration "{config_name}" is for {selected_provider.provider.value}, not {provider_type}.',
                            'suggestion': f'Please select a {provider_type} configuration or change provider type.'
                        }
                    
                    # Verify provider is enabled and has API key
                    if not selected_provider.enabled:
                        return {
                            'valid': False,
                            'error': f'Configuration "{config_name}" is disabled.',
                            'suggestion': f'Enable "{config_name}" in LLM Config or select a different configuration.'
                        }
                    
                    if not selected_provider.api_key:
                        return {
                            'valid': False,
                            'error': f'Configuration "{config_name}" is missing API key.',
                            'suggestion': f'Add API key for "{config_name}" in LLM Config panel.'
                        }
                    
                    return {'valid': True, 'provider_config': selected_provider}
                else:
                    return {
                        'valid': False,
                        'error': f'Configuration "{config_name}" not found.',
                        'suggestion': 'The configuration may have been deleted. Please select a different one.'
                    }
                
        except ImportError:
            return {
                'valid': False,
                'error': 'LLM registry system not available.',
                'suggestion': 'There may be a system configuration issue. Please contact support.'
            }
    
    async def _create_llm_config_error(self, error: str, suggestion: str) -> Dict[str, Any]:
        """Create a helpful error response for LLM configuration issues"""
        return {
            "final_response": {
                "message": f"🔧 Configuration Required: {error}\n\n💡 Solution: {suggestion}\n\nOnce configured, try your request again!",
                "success": False,
                "error_type": "llm_configuration",
                "configuration_needed": True,
                "timestamp": datetime.now().isoformat()
            },
            "agent_state": {
                "status": "configuration_error",
                "error": error,
                "suggestion": suggestion,
                "requires_llm_config": True,
                "timestamp": datetime.now().isoformat()
            }
        }
    
    async def _perform_discovery(self, context: Dict[str, Any]) -> None:
        """Discover connected integrations and memory nodes"""
        # Starting discovery (reduced logging)
        
        # Get workflow definition from context
        workflow_def = context.get('workflow_definition', {})
        edges = workflow_def.get('edges', [])
        nodes = workflow_def.get('nodes', [])
        
        # Find connected nodes
        connected_nodes = []
        for edge in edges:
            if edge.get('source') == self.node_id or edge.get('target') == self.node_id:
                # Find the other node in this edge
                other_node_id = edge.get('target') if edge.get('source') == self.node_id else edge.get('source')
                other_node = next((n for n in nodes if n.get('id') == other_node_id), None)
                if other_node:
                    connected_nodes.append(other_node)
        
        # Found connected nodes (reduced logging)
        
        # Categorize connected nodes
        for node in connected_nodes:
            node_type = node.get('type', '')
            node_id = node.get('id', '')
            
            # Check if it's an integration node
            if node_type.endswith('_integration'):
                await self._discover_integration(node_id, node_type, node.get('data', {}))
            
            # Check if it's a memory node
            elif node_type in ['short_term_memory', 'long_term_memory', 'memory_manager']:
                self.memory_nodes[node_type] = node_id
                # Discovered memory node (reduced logging)
        
        print(f"[SmartAgent] Discovery: {len(self.discovered_integrations)} integrations, {len(self.memory_nodes)} memory nodes")
        
        # Update config with discovered items (for UI display)
        discovered_integrations_list = [
            {
                "node_id": info["node_id"],
                "integration_type": info["integration_type"], 
                "available_operations": list(info["operations"].keys()),
                "description": info["description"]
            }
            for info in self.discovered_integrations.values()
        ]
        
        available_tools_list = [
            {
                "name": tool["name"],
                "description": tool["description"],
                "integration": tool["integration_type"],
                "parameters": tool["parameters"]
            }
            for tool in self.available_tools.values()
        ]
        
        self.config['discovered_integrations'] = discovered_integrations_list
        self.config['available_tools'] = available_tools_list
        
        print(f"[SmartAgent] Updated config with {len(discovered_integrations_list)} integrations and {len(available_tools_list)} tools")
        
        # Force PropertyInspector update by triggering a minimal config change
        # This will make the discovered items visible in the UI
        if hasattr(self, 'node_id') and self.node_id:
            print(f"[SmartAgent] Triggering config update to show discovered items in UI")
            # The config update will be visible when user clicks on the node again
    
    async def _discover_integration(self, node_id: str, integration_type: str, node_data: Dict[str, Any]) -> None:
        """Discover a single integration and load its operations"""
        # Discovering integration (reduced logging)
        
        # Load operations JSON file
        operations_file = Path(__file__).parent.parent / "integrations" / "operations" / f"{integration_type.replace('_integration', '')}_operations.json"
        
        operations = {}
        if operations_file.exists():
            try:
                with open(operations_file, 'r') as f:
                    operations_list = json.load(f)
                    
                # Convert list to dict for easier access
                for op in operations_list:
                    operations[op['name']] = op
                    
                # Loaded operations (reduced logging)
                
            except Exception as e:
                print(f"[SmartAgent] Failed to load operations for {integration_type}: {e}")
                operations = {}
        else:
            print(f"[SmartAgent] No operations file found for {integration_type}")
            # Fallback: try to extract from node config
            node_config = node_data.get('config', {})
            if 'operation' in node_config:
                # Single operation node
                operations = {
                    node_config['operation']: {
                        "name": node_config['operation'],
                        "description": f"{integration_type} operation",
                        "parameters": {}
                    }
                }
        
        # Store discovered integration
        self.discovered_integrations[node_id] = {
            "node_id": node_id,
            "integration_type": integration_type,
            "operations": operations,
            "description": f"{integration_type.replace('_', ' ').title()} integration with {len(operations)} operations"
        }
        
        # Register tools from this integration
        for op_name, op_data in operations.items():
            tool_name = f"{integration_type.replace('_integration', '')}_{op_name}"
            self.available_tools[tool_name] = {
                "name": tool_name,
                "original_operation": op_name,
                "description": op_data.get('description', ''),
                "action": op_data.get('action', ''),
                "parameters": op_data.get('parameters', {}),
                "expected_output": op_data.get('expected_output', ''),
                "integration_type": integration_type,
                "integration_node_id": node_id
            }
    
    def _extract_user_message(self, user_input: Dict[str, Any]) -> str:
        """Extract user message from various input formats"""
        if isinstance(user_input, str):
            return user_input
        elif isinstance(user_input, dict):
            # Try common field names
            for field in ['message', 'user_input', 'text', 'query', 'body']:
                if field in user_input and user_input[field]:
                    return str(user_input[field])
            # Fallback to string representation
            return str(user_input)
        else:
            return str(user_input)
    
    async def _analyze_intent_with_reasoning(self, user_message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze user intent with optional chain of thought reasoning"""
        
        # Retrieve relevant memory context
        memory_context = await self._get_memory_context(user_message, context)
        
        # Build LLM prompt with discovered tools
        system_prompt = await self._build_intent_analysis_prompt()
        
        # Include conversation history and memory context
        conversation_history = self.execution_state.get("context_data", {}).get("conversation_history", [])
        
        context_parts = []
        if conversation_history:
            # UNIVERSAL: Provide conversation context for LLM to analyze intelligently
            context_parts.append("Conversation history:")
            # Include recent conversations - LLM will determine relevance
            for msg in conversation_history[-5:]:  # Reasonable limit for token efficiency
                user_msg = msg.get('user', '')
                agent_msg = msg.get('agent', '')
                if user_msg and agent_msg:
                    context_parts.append(f"User: {user_msg}")
                    context_parts.append(f"Agent: {agent_msg}")
        
        # ENHANCED: Include recent integration results data for reference resolution  
        recent_integration_data = self._get_recent_integration_data()
        print(f"[SmartAgent] Recent integration data length: {len(recent_integration_data)} characters")
        if recent_integration_data:
            context_parts.append("Recent data retrieved (for reference resolution):")
            context_parts.append(recent_integration_data)
            print(f"[SmartAgent] Added recent integration data to context")
        
        if memory_context:
            context_parts.append(f"Memory context: {memory_context}")
        
        if context_parts:
            user_message_with_context = f"""{chr(10).join(context_parts)}

Current message: {user_message}"""
        else:
            user_message_with_context = user_message
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message_with_context}
        ]
        
        # Debug: Log what tools are available
        if self.available_tools:
            print(f"[SmartAgent] Available tools for LLM: {list(self.available_tools.keys())[:10]}")  # Show first 10
        else:
            print(f"[SmartAgent] WARNING: No tools available for LLM!")

        # Call LLM
        llm_response = await self._call_llm(messages)

        try:
            # Parse structured response
            intent_data = json.loads(llm_response)
            intent_data['raw_llm_response'] = llm_response

            # ENHANCED: Process extracted entities for better parameter handling
            self._process_extracted_entities(intent_data)

            print(f"[SmartAgent] Intent analysis: {intent_data.get('intent', 'unknown')}, confidence: {intent_data.get('confidence', 0)}")

            # Log enhanced analysis if available with safety checks
            try:
                if 'task_breakdown' in intent_data and isinstance(intent_data['task_breakdown'], list):
                    task_count = len(intent_data['task_breakdown'])
                    print(f"[SmartAgent] Task breakdown: {task_count} steps identified")

                if 'extracted_entities' in intent_data and isinstance(intent_data['extracted_entities'], dict):
                    entities = intent_data['extracted_entities']
                    entity_summary = []
                    for key, values in entities.items():
                        if values and isinstance(values, list):
                            entity_summary.append(f"{key}: {len(values)}")
                    if entity_summary:
                        print(f"[SmartAgent] Extracted entities: {', '.join(entity_summary)}")
            except Exception as e:
                print(f"[SmartAgent] Warning: Enhanced analysis logging failed: {e}")
                # Continue execution - don't let logging break the system

            return intent_data

        except json.JSONDecodeError as e:
            print(f"[SmartAgent] JSON parse error: {e}")
            print(f"[SmartAgent] LLM response (first 500 chars): {llm_response[:500]}")

            # Try to extract intent from the response even if JSON parsing fails
            # For "list of payments", we should auto-select the tool
            user_message_lower = user_message.lower()

            # Auto-detection for common requests
            if 'list' in user_message_lower and 'payment' in user_message_lower:
                print(f"[SmartAgent] Auto-detecting: list payments request")
                return {
                    "intent": "list_payments",
                    "confidence": 0.9,
                    "requires_integrations": True,
                    "requires_planning": False,
                    "actions": [{
                        "tool": "razorpay_list_payments",
                        "operation": "list_payments",
                        "parameters": {},
                        "priority": 1,
                        "step": 1,
                        "clarification_needed": False
                    }],
                    "raw_llm_response": llm_response
                }

            # Fallback to simple analysis
            return {
                "intent": "general_query",
                "confidence": 0.7,
                "requires_integrations": len(self.available_tools) > 0,
                "requires_planning": False,
                "actions": [],
                "raw_llm_response": llm_response
            }
    
    def _process_extracted_entities(self, intent_data: Dict[str, Any]) -> None:
        """Process extracted entities and enhance action parameters"""
        try:
            extracted_entities = intent_data.get('extracted_entities', {})
            actions = intent_data.get('actions', [])
            
            # Safety checks for data types
            if (not isinstance(extracted_entities, dict) or 
                not isinstance(actions, list) or 
                not extracted_entities or not actions):
                return
            
            # Enhance action parameters with extracted entities
            for action in actions:
                parameters = action.get('parameters', {})
                
                # Smart parameter injection based on common patterns
                operation = action.get('operation', '').lower()
                
                # Email parameter injection
                if 'email' in parameters and not parameters['email']:
                    emails = extracted_entities.get('emails', [])
                    if emails:
                        parameters['email'] = emails[0]
                        print(f"[SmartAgent] Auto-injected email: {emails[0]}")
                
                # Name parameter injection  
                if any(key in parameters for key in ['name', 'customer_name', 'user_name']) and extracted_entities.get('names'):
                    name_key = next((k for k in ['name', 'customer_name', 'user_name'] if k in parameters), None)
                    if name_key and not parameters[name_key]:
                        parameters[name_key] = extracted_entities['names'][0]
                        print(f"[SmartAgent] Auto-injected name: {extracted_entities['names'][0]}")
                
                # Amount parameter injection
                if 'amount' in parameters and not parameters['amount']:
                    amounts = extracted_entities.get('amounts', [])
                    if amounts:
                        parameters['amount'] = amounts[0]
                        print(f"[SmartAgent] Auto-injected amount: {amounts[0]}")
                
                # ID parameter injection (order_id, customer_id, etc.)
                id_params = [k for k in parameters.keys() if k.endswith('_id')]
                for id_param in id_params:
                    if not parameters[id_param]:
                        ids = extracted_entities.get('ids', [])
                        if ids:
                            parameters[id_param] = ids[0]
                            print(f"[SmartAgent] Auto-injected {id_param}: {ids[0]}")
                
                # Update the action with enhanced parameters
                action['parameters'] = parameters
            
        except Exception as e:
            print(f"[SmartAgent] Warning: Entity processing failed: {e}")
            # Continue execution - don't let enhancement break the system
            return
    
    def _is_clarification_request(self, intent_analysis: Dict[str, Any]) -> bool:
        """Check if this request needs clarification by showing available options first"""
        actions = intent_analysis.get('actions', [])
        
        for action in actions:
            # Check if action has clarification_needed flag from LLM
            if action.get('clarification_needed', False):
                return True
        
        return False
    
    def _analyze_semantic_relationships(self, intent_analysis: Dict[str, Any], results_analysis: Dict[str, Any], user_message: str) -> Dict[str, Any]:
        """Universal semantic analysis to detect intent-result mismatches and suggest follow-ups"""
        try:
            user_message_lower = user_message.lower()
            successful_operations = results_analysis.get('successful_operations', [])
            
            if not successful_operations:
                return {"context_prompt": ""}
            
            # Extract key information
            user_intent = intent_analysis.get('intent', '').lower()
            executed_operations = [result.get('operation', '') for result in successful_operations]
            
            # Universal semantic analysis using LLM
            semantic_context = self._generate_universal_semantic_context(
                user_message, user_intent, executed_operations, successful_operations
            )
            
            return {
                "context_prompt": semantic_context,
                "has_semantic_guidance": bool(semantic_context)
            }
            
        except Exception as e:
            print(f"[SmartAgent] Warning: Semantic analysis failed: {e}")
            return {"context_prompt": ""}
    
    def _generate_universal_semantic_context(self, user_message: str, user_intent: str, executed_operations: List[str], results: List[Dict[str, Any]]) -> str:
        """Generate universal semantic context with intelligent data grouping"""
        
        # Analyze what data we actually got
        grouping_analysis = self._analyze_data_grouping_opportunities(results)
        
        if grouping_analysis:
            return f"""
DATA GROUPING ANALYSIS: {grouping_analysis}

When presenting the data to the user:
1. Group related items together for clarity
2. Show the relationship between different entities
3. Present a clear hierarchy (parent entities with their related items)
4. Offer next steps for getting more details about specific groups or items
"""
        
        return ""
    
    def _analyze_data_grouping_opportunities(self, results: List[Dict[str, Any]]) -> str:
        """Analyze if data can be grouped by relationships for better presentation"""
        for result in results:
            data = result.get('data', {})
            operation = result.get('operation', '')
            
            # Look for arrays of items that might have grouping relationships
            if isinstance(data, dict) and 'items' in data and isinstance(data['items'], list):
                items = data['items']
                if len(items) > 1:
                    # Analyze potential grouping fields
                    grouping_opportunities = self._find_grouping_fields(items)
                    
                    if grouping_opportunities:
                        entity_type = operation.replace('list_', '').replace('get_', '').replace('_', ' ')
                        
                        # Generate specific grouping guidance
                        grouping_details = []
                        for field_name, count in grouping_opportunities.items():
                            if count == 1:
                                grouping_details.append(f"All items belong to the same {field_name} - show this relationship clearly")
                            else:
                                grouping_details.append(f"Items span {count} different {field_name}s - group by {field_name}")
                        
                        return f"""
RELATIONSHIP CONTEXT: The {entity_type} data contains relationship information.
{'; '.join(grouping_details)}.

Present the data showing these relationships clearly. Include the parent entity IDs so users understand the context and can reference specific entities if needed.
"""
        
        return ""
    
    def _find_grouping_fields(self, items: List[Dict[str, Any]]) -> Dict[str, int]:
        """Find fields that could be used for grouping data universally"""
        if not items:
            return {}
        
        # Look for ANY relationship fields (not just multiple groups)
        grouping_fields = {}
        
        # Check all items to identify potential relationship fields
        for item in items:
            if isinstance(item, dict):
                for key, value in item.items():
                    # Universal relationship detection - any field that could represent a parent entity
                    if (key.endswith('_id') and value and 
                        key != 'id'):  # Exclude only the main item ID
                        
                        # Count unique values for this relationship field
                        unique_values = set(item.get(key) for item in items if item.get(key))
                        group_count = len(unique_values)
                        
                        # Include if this field provides meaningful relationship context
                        # (even if all items belong to the same parent - shows important context)
                        if group_count >= 1:
                            parent_entity = key.replace('_id', '')
                            grouping_fields[parent_entity] = group_count
        
        return grouping_fields
    
    async def _build_intent_analysis_prompt(self) -> str:
        """Build system prompt with discovered tools and agent configuration"""
        
        agent_style = self.config.get('agent_style', 'professional')
        reasoning_enabled = self.config.get('reasoning_enabled', True)
        
        # Build clearly structured tools description for better LLM understanding
        tools_desc = ""
        if self.available_tools:
            tools_desc = "AVAILABLE TOOLS:\n"
            for tool_name, tool_info in self.available_tools.items():
                # Clear, structured presentation using existing information only
                description = tool_info.get('description', '')
                action = tool_info.get('action', '')
                parameters = tool_info.get('parameters', {})

                # Structured tool presentation
                tools_desc += f"\n{tool_name}:\n"
                tools_desc += f"  Description: {description}\n"
                tools_desc += f"  What it does: {action}\n"

                # Clear parameter information
                if parameters:
                    param_list = list(parameters.keys())
                    if param_list:
                        tools_desc += f"  Required parameters: {', '.join(param_list)}\n"
                    else:
                        tools_desc += f"  Required parameters: none\n"
                else:
                    tools_desc += f"  Required parameters: none\n"

            tools_desc += "\n"
        
        reasoning_instruction = ""
        if reasoning_enabled:
            reasoning_instruction = """If the request is complex, include step-by-step reasoning in the 'reasoning' field.
Break down your thought process for solving the user's request.

"""
        
        personality_map = {
            "professional": "professional and helpful",
            "casual": "friendly and conversational", 
            "technical": "technical and precise",
            "friendly": "warm and approachable",
            "concise": "brief and to-the-point"
        }
        agent_personality = personality_map.get(agent_style, "helpful")
        
        # UNIVERSAL LLM PROMPT: Compatible with OpenAI, Anthropic, Google, and any LLM provider
        return f"""ROLE: You are a {agent_personality} AI assistant with access to integration tools.

AVAILABLE TOOLS:
{tools_desc}

TASK: Analyze the user's request and determine which tools to use to accomplish their goal.

ANALYSIS STEPS:
1. Identify what the user wants to accomplish
2. Find tools from the available list that can help
3. Check if chosen tools can execute (have required parameters)
4. Extract any needed information from the user's message
5. Plan the best approach to achieve the user's goal

IMPORTANT:
1. Only use tools that exist in the available list above
2. When user asks for data (list, show, get), ALWAYS select appropriate tool
3. DO NOT return empty actions if a matching tool exists
4. Be proactive - if user wants payments, use list_payments tool immediately

Respond with JSON using this exact format:
{{
    "intent": "what_user_wants_to_accomplish",
    "confidence": 0.0-1.0,
    "requires_integrations": true/false,
    "requires_planning": true/false,
    "task_breakdown": [
        {{
            "step": 1,
            "description": "what_needs_to_be_done",
            "depends_on": []
        }}
    ],
    "actions": [
        {{
            "tool": "chosen_tool_name",
            "operation": "operation_name",
            "parameters": {{}},
            "priority": 1,
            "step": 1,
            "clarification_needed": false
        }}
    ],
    {'"reasoning": "your_thought_process",' if reasoning_enabled else ''}
    "extracted_entities": {{
        "names": [],
        "emails": [],
        "amounts": [],
        "ids": [],
        "other": {{}}
    }},
    "user_context": "relevant_context_from_conversation"
}}

DECISION GUIDELINES:
1. For "list all X" or "show all X": choose list-type tools (list_users, list_payments, etc.)
2. For "get X details" without specific ID: choose list-type tools to show options first
3. For "get X details" with specific ID/name: choose get-type tools directly
4. Extract names, emails, amounts, IDs from the user's message
5. IMPORTANT: Use conversation history to maintain context and understand references
6. If no exact tool match exists:
   - Look for the closest alternative (e.g., list_payments for orders)
   - If tool needs parameters you don't have: set "clarification_needed": true
   - Include what information is missing in the response

PARAMETER HANDLING:
- If a required parameter is missing: set "clarification_needed": true
- Suggest alternatives if no exact match exists
- Use conversation context to infer missing information

MATCHING RULES:
- If user asks for "list of payments" or "show payments" → USE razorpay_list_payments
- If user asks for "list of orders" or "show orders" → USE razorpay_list_payments (it contains order info)
- If user asks for specific order/payment without ID → set clarification_needed: true

CLEAR EXAMPLES:
- "list all users" → use tool: "list_users", operation: "list_users", parameters: empty
- "get user details" → use tool: "list_users", operation: "list_users", parameters: empty
- "list payments" → use tool: "razorpay_list_payments", operation: "list_payments", parameters: empty
- "can you get me the list of payments?" → use tool: "razorpay_list_payments", operation: "list_payments", parameters: empty
- "show all orders" → use tool: "razorpay_list_payments", operation: "list_payments", parameters: empty
- "get order details" without ID → set clarification_needed: true, ask for order_id
- "hello" → no tools needed, return empty actions array

CONTEXT AWARENESS:
- Always check conversation history for relevant context
- If user refers to "it", "that", "the last one" → check previous messages
- Maintain continuity across the conversation"""
    
    async def _create_execution_plan(self, intent_analysis: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Create execution plan for multi-step tasks"""
        
        if not self.config.get('planning_enabled', True):
            return None
            
        actions = intent_analysis.get('actions', [])
        task_breakdown = intent_analysis.get('task_breakdown', [])
        
        # ENHANCED: Use task breakdown if available for better planning  
        if (isinstance(task_breakdown, list) and len(task_breakdown) > 1):
            try:
                print(f"[SmartAgent] Using LLM task breakdown: {len(task_breakdown)} steps")
                return self._create_plan_from_breakdown(task_breakdown, actions)
            except Exception as e:
                print(f"[SmartAgent] Warning: Task breakdown planning failed: {e}, using fallback")
                # Fall through to existing planning logic
        
        if len(actions) <= 1:
            return None  # Simple tasks don't need planning
        
        # Build planning prompt
        planning_prompt = f"""Create an execution plan for these actions:

Intent: {intent_analysis.get('intent', 'unknown')}
Actions: {json.dumps(actions, indent=2)}
Available parallel operations: {self.config.get('max_parallel_operations', 3)}

Create a JSON execution plan:
{{
    "steps": [
        {{
            "step_id": "step_1", 
            "tool": "tool_name",
            "operation": "operation_name",
            "parameters": {{}},
            "depends_on": [],
            "parallel_group": 1,
            "estimated_time": 30
        }}
    ],
    "parallel_groups": {{
        "1": ["step_1", "step_2"],
        "2": ["step_3"] 
    }},
    "total_estimated_time": 60
}}

Optimize for parallel execution when operations are independent."""

        plan_messages = [
            {"role": "system", "content": "You are a task planning expert. Create efficient execution plans."},
            {"role": "user", "content": planning_prompt}
        ]
        
        try:
            plan_response = await self._call_llm(plan_messages)
            return json.loads(plan_response)
        except (json.JSONDecodeError, Exception) as e:
            print(f"[SmartAgent] Planning failed: {e}, using sequential fallback")
            # Fallback: sequential execution
            return self._create_sequential_plan(actions)
    
    def _create_sequential_plan(self, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create simple sequential execution plan as fallback"""
        steps = []
        for i, action in enumerate(actions):
            steps.append({
                "step_id": f"step_{i+1}",
                "tool": action.get('tool'),
                "operation": action.get('operation'), 
                "parameters": action.get('parameters', {}),
                "depends_on": [f"step_{i}"] if i > 0 else [],
                "parallel_group": i + 1,
                "estimated_time": 30
            })
        
        return {
            "steps": steps,
            "parallel_groups": {str(i+1): [f"step_{i+1}"] for i in range(len(steps))},
            "total_estimated_time": len(steps) * 30
        }
    
    def _create_plan_from_breakdown(self, task_breakdown: List[Dict[str, Any]], actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create execution plan from LLM task breakdown"""
        steps = []
        parallel_groups = {}
        
        # Map actions to task breakdown steps
        for i, task_step in enumerate(task_breakdown):
            step_num = task_step.get('step', i + 1)
            depends_on = task_step.get('depends_on', [])
            
            # Find corresponding action for this step
            corresponding_action = None
            if i < len(actions):
                corresponding_action = actions[i]
            elif len(actions) == 1:
                # Single action for multiple steps - reuse it
                corresponding_action = actions[0]
            
            if corresponding_action:
                steps.append({
                    "step_id": f"step_{step_num}",
                    "tool": corresponding_action.get('tool'),
                    "operation": corresponding_action.get('operation'),
                    "parameters": corresponding_action.get('parameters', {}),
                    "depends_on": [f"step_{dep}" for dep in depends_on] if depends_on else [],
                    "parallel_group": step_num if not depends_on else max(depends_on) + 1,
                    "estimated_time": 30,
                    "description": task_step.get('description', '')
                })
        
        # Create parallel groups based on dependencies
        for step in steps:
            group_id = step["parallel_group"]
            if group_id not in parallel_groups:
                parallel_groups[group_id] = []
            parallel_groups[group_id].append(step["step_id"])
        
        print(f"[SmartAgent] Created plan from task breakdown: {len(steps)} steps, {len(parallel_groups)} parallel groups")
        
        return {
            "steps": steps,
            "parallel_groups": parallel_groups,
            "total_estimated_time": len(steps) * 30,
            "planning_method": "task_breakdown"
        }
    
    async def _route_to_integrations(self, intent_analysis: Dict[str, Any], execution_plan: Optional[Dict[str, Any]], context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Route requests to appropriate integration nodes"""
        
        # Enhanced check: Don't just rely on LLM flag, also check if we have actionable tools
        requires_integrations = intent_analysis.get('requires_integrations', False)
        actions = intent_analysis.get('actions', [])
        
        # If LLM says no integrations needed, double-check by looking at actions
        if not requires_integrations:
            # Check if any actions can be mapped to available tools
            has_actionable_tools = any(
                action.get('tool') in self.available_tools 
                for action in actions
            )
            
            # If we have actionable tools but LLM said no integrations, override the LLM
            if has_actionable_tools:
                print(f"[SmartAgent] Override: LLM said no integrations needed, but found {len([a for a in actions if a.get('tool') in self.available_tools])} actionable tools")
                requires_integrations = True
        
        if not requires_integrations and not actions:
            return []
        
        integration_requests = []
        
        # Use execution plan if available
        if execution_plan:
            steps = execution_plan.get('steps', [])
            for step in steps:
                tool_name = step.get('tool')
                operation = step.get('operation')
                
                # Find the integration node for this tool
                integration_node_id = None
                for tool_key, tool_info in self.available_tools.items():
                    if (tool_key == tool_name or 
                        tool_info['original_operation'] == operation):
                        integration_node_id = tool_info['integration_node_id']
                        break
                
                if integration_node_id:
                    integration_requests.append({
                        "integration_node_id": integration_node_id,
                        "operation": operation,
                        "parameters": step.get('parameters', {}),
                        "step_id": step.get('step_id'),
                        "parallel_group": step.get('parallel_group', 1),
                        "metadata": {
                            "tool_name": tool_name,
                            "estimated_time": step.get('estimated_time', 30)
                        }
                    })
        else:
            # Simple action-based routing
            actions = intent_analysis.get('actions', [])
            for i, action in enumerate(actions):
                tool_name = action.get('tool')
                
                # FIXED: Better tool matching logic
                integration_node_id = None
                actual_operation = None
                matched_tool_key = tool_name
                
                # Method 1: Direct tool name match
                if tool_name in self.available_tools:
                    tool_info = self.available_tools[tool_name]
                    integration_node_id = tool_info['integration_node_id']
                    actual_operation = tool_info['original_operation']
                    matched_tool_key = tool_name
                else:
                    # Method 2: Match by operation name or fuzzy match
                    for tool_key, tool_info in self.available_tools.items():
                        # Check if tool_name matches operation name
                        if (tool_name == tool_info.get('original_operation') or
                            tool_name in tool_key or 
                            tool_key.endswith('_' + tool_name) or
                            tool_name.replace('_', '') in tool_key.replace('_', '')):
                            integration_node_id = tool_info['integration_node_id']
                            actual_operation = tool_info['original_operation']
                            matched_tool_key = tool_key
                            print(f"[SmartAgent] Matched tool '{tool_name}' to '{tool_key}' -> {integration_node_id}")
                            break
                
                if integration_node_id and actual_operation:
                    integration_requests.append({
                        "integration_node_id": integration_node_id, 
                        "operation": actual_operation,
                        "parameters": action.get('parameters', {}),
                        "action_id": f"action_{i+1}",
                        "priority": action.get('priority', 1),
                        "metadata": {
                            "tool_name": tool_name,
                            "intent": intent_analysis.get('intent', ''),
                            "matched_tool": matched_tool_key
                        }
                    })
                else:
                    print(f"[SmartAgent] Warning: Could not match tool '{tool_name}' to any available integration")
        
        print(f"[SmartAgent] Generated {len(integration_requests)} integration requests for {len(actions)} actions")
        if integration_requests:
            print(f"[SmartAgent] Request targets: {[req.get('integration_node_id') for req in integration_requests]}")
        return integration_requests
    
    def _analyze_task_dependencies(self, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Dynamically analyze dependencies between tasks and create execution plan"""
        if len(actions) <= 1:
            return {
                "parallel_groups": [list(range(len(actions)))],
                "dependencies": {},
                "execution_order": list(range(len(actions)))
            }
        
        print(f"[SmartAgent] Analyzing dependencies for {len(actions)} actions")
        
        # Dynamic dependency detection based on action parameters and types
        dependencies = {}
        result_dependencies = {}
        
        for i, action in enumerate(actions):
            action_id = f"step_{i}"
            action_params = action.get('parameters', {})
            action_tool = action.get('tool', '')
            
            # Check if this action depends on results from previous actions
            depends_on = []
            uses_results = []
            
            for j, prev_action in enumerate(actions[:i]):
                prev_action_id = f"step_{j}"
                prev_tool = prev_action.get('tool', '')
                
                # Dynamic dependency rules based on action types and parameters
                if self._actions_have_dependency(prev_action, action):
                    depends_on.append(prev_action_id)
                    
                # Check if action parameters reference previous results
                if self._action_uses_previous_result(prev_action, action):
                    uses_results.append({
                        "source_step": prev_action_id,
                        "source_tool": prev_tool,
                        "target_param": self._find_result_reference(prev_action, action)
                    })
            
            if depends_on:
                dependencies[action_id] = depends_on
            if uses_results:
                result_dependencies[action_id] = uses_results
        
        # Create parallel execution groups
        parallel_groups = self._create_parallel_groups(actions, dependencies)
        
        execution_plan = {
            "parallel_groups": parallel_groups,
            "dependencies": dependencies,
            "result_dependencies": result_dependencies,
            "execution_order": self._create_execution_order(parallel_groups),
            "total_stages": len(parallel_groups)
        }
        
        print(f"[SmartAgent] Execution plan: {len(parallel_groups)} stage(s), {len(dependencies)} dependencies")
        return execution_plan
    
    def _actions_have_dependency(self, prev_action: Dict[str, Any], current_action: Dict[str, Any]) -> bool:
        """Determine if current action depends on previous action completion"""
        prev_tool = prev_action.get('tool', '').lower()
        current_tool = current_action.get('tool', '').lower()
        
        # Common dependency patterns
        dependency_patterns = [
            # Create operations must happen before update/modify operations
            (lambda p, c: 'create' in p and ('update' in c or 'modify' in c or 'edit' in c)),
            
            # Get/retrieve operations must happen before actions that use the data
            (lambda p, c: ('get' in p or 'retrieve' in p or 'fetch' in p) and 
                         ('create' in c or 'send' in c or 'notify' in c)),
            
            # Database/storage operations before notification operations
            (lambda p, c: ('database' in p or 'create' in p or 'save' in p) and 
                         ('slack' in c or 'email' in c or 'notify' in c)),
            
            # User-specific operations before personalized actions
            (lambda p, c: 'user' in p and ('personalized' in str(current_action.get('parameters', {})) or
                                         'custom' in str(current_action.get('parameters', {}))))
        ]
        
        # Check each pattern
        for pattern in dependency_patterns:
            if pattern(prev_tool, current_tool):
                return True
                
        return False
    
    def _action_uses_previous_result(self, prev_action: Dict[str, Any], current_action: Dict[str, Any]) -> bool:
        """Check if current action parameters reference previous action results"""
        current_params = str(current_action.get('parameters', {})).lower()
        prev_tool = prev_action.get('tool', '').lower()
        
        # Look for result references in parameters
        result_references = [
            'page_id', 'user_id', 'record_id', 'file_id', 'message_id',
            'url', 'link', 'response', 'data', 'result'
        ]
        
        # Check if parameters mention result-like terms
        for ref in result_references:
            if ref in current_params:
                # Check if it's likely from the previous action
                if any(keyword in prev_tool for keyword in ['create', 'get', 'fetch', 'generate']):
                    return True
                    
        return False
    
    def _find_result_reference(self, prev_action: Dict[str, Any], current_action: Dict[str, Any]) -> str:
        """Find which parameter in current action references previous result"""
        current_params = current_action.get('parameters', {})
        
        # Common result reference patterns
        for param_name, param_value in current_params.items():
            param_str = str(param_value).lower()
            if any(ref in param_str for ref in ['page_id', 'user_id', 'url', 'link', 'result']):
                return param_name
                
        return "data"  # Default result reference
    
    def _create_parallel_groups(self, actions: List[Dict[str, Any]], dependencies: Dict[str, List[str]]) -> List[List[int]]:
        """Create parallel execution groups based on dependencies"""
        if not dependencies:
            # All actions can run in parallel
            return [list(range(len(actions)))]
        
        # Group actions by dependency level
        groups = []
        processed = set()
        
        while len(processed) < len(actions):
            current_group = []
            
            for i, action in enumerate(actions):
                action_id = f"step_{i}"
                
                if i in processed:
                    continue
                    
                # Check if all dependencies are satisfied
                action_deps = dependencies.get(action_id, [])
                deps_satisfied = all(
                    f"step_{j}" not in action_deps or j in processed 
                    for j in range(len(actions))
                )
                
                if deps_satisfied:
                    current_group.append(i)
                    processed.add(i)
            
            if current_group:
                groups.append(current_group)
            else:
                # Avoid infinite loop - add remaining actions
                remaining = [i for i in range(len(actions)) if i not in processed]
                if remaining:
                    groups.append(remaining)
                    processed.update(remaining)
        
        return groups
    
    def _create_execution_order(self, parallel_groups: List[List[int]]) -> List[int]:
        """Create flat execution order from parallel groups"""
        execution_order = []
        for group in parallel_groups:
            execution_order.extend(group)
        return execution_order
    
    def _initialize_execution_state(self, session_id: str, user_input: Dict[str, Any], conversation_history: List = None) -> None:
        """Initialize execution state for new multi-stage workflow with conversation context"""
        user_message = self._extract_user_message(user_input)
        
        self.execution_state.update({
            "session_id": session_id,
            "original_request": user_message,
            "execution_plan": {},
            "completed_steps": [],
            "pending_steps": [],
            "current_stage": 0,
            "step_results": {},
            "context_data": {
                "user_input": user_input,
                "session_id": session_id,
                "conversation_history": conversation_history or [],
                "request_timestamp": datetime.now().isoformat()
            },
            "dependency_graph": {},
            "parallel_groups": [],
            "total_stages": 0,
            "started_at": datetime.now().isoformat(),
            "stage_timestamps": []
        })
        
        print(f"[SmartAgent] Initialized execution state for session: {session_id}")
    
    async def _process_user_input_enhanced(self, user_input: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced user input processing with multi-stage planning"""
        
        # Extract user message
        user_message = self._extract_user_message(user_input)
        if not user_message:
            return await self._create_error_response("No user input received")
        
        print(f"[SmartAgent] Analyzing: '{user_message}'")
        
        # Step 1: Intent Analysis with Reasoning (same as before)
        intent_analysis = await self._analyze_intent_with_reasoning(user_message, context)
        actions = intent_analysis.get('actions', [])

        # Debug logging
        print(f"[SmartAgent] Intent analysis result: intent='{intent_analysis.get('intent')}', "
              f"confidence={intent_analysis.get('confidence')}, "
              f"requires_integrations={intent_analysis.get('requires_integrations')}, "
              f"actions_count={len(actions)}")

        # Check if any action needs clarification
        needs_clarification = any(action.get('clarification_needed', False) for action in actions)

        if needs_clarification:
            # Generate clarification request
            clarification_msg = await self._generate_clarification_request(intent_analysis, context)
            return {"final_response": clarification_msg}

        # IMPORTANT: Check if user requested something that requires integrations but no actions were found
        user_message_lower = user_message.lower()
        data_keywords = ['list', 'show', 'get', 'fetch', 'retrieve', 'display', 'find', 'search']
        integration_keywords = ['payment', 'order', 'customer', 'invoice', 'refund', 'subscription']

        might_need_integration = (
            any(keyword in user_message_lower for keyword in data_keywords) and
            any(keyword in user_message_lower for keyword in integration_keywords)
        )

        if not actions and might_need_integration:
            # LLM didn't find matching tools but user seems to want integration data
            # Try to suggest alternatives or ask for clarification
            print(f"[SmartAgent] No actions found but user might want integration data: '{user_message}'")

            # Generate helpful response with suggestions
            suggestion_prompt = f"""The user asked: "{user_message}"

I couldn't find an exact matching tool, but the request seems to be about {', '.join([k for k in integration_keywords if k in user_message_lower])}.

Available related tools include:
- list_payments: Shows all payments (includes order information)
- get_orders: Get specific order details (requires order_id)
- get_customers: Get customer details
- list_settlements: Show all settlements

Generate a helpful response that:
1. Acknowledges the request
2. Explains what tools are available
3. Suggests the most relevant alternative
4. Asks if they'd like to use the suggested tool"""

            messages = [
                {"role": "system", "content": "You are a helpful assistant. Guide users to available tools when exact matches aren't found."},
                {"role": "user", "content": suggestion_prompt}
            ]

            response_text = await self._call_llm(messages)

            return {
                "final_response": {
                    "message": response_text,
                    "success": True,
                    "format": "conversational",
                    "suggestions_provided": True,
                    "metadata": {
                        "intent": intent_analysis.get('intent', 'unknown'),
                        "timestamp": datetime.now().isoformat()
                    }
                }
            }

        if not actions:
            # Simple direct response for genuine conversational queries
            response = await self._generate_direct_response(intent_analysis, context)
            return {"final_response": response}
        
        # Step 2: ENHANCED - Use LLM planning if available, otherwise analyze dependencies
        task_breakdown = intent_analysis.get('task_breakdown', [])
        requires_planning = intent_analysis.get('requires_planning', False)
        
        if requires_planning and task_breakdown and len(task_breakdown) > 1:
            print(f"[SmartAgent] Using LLM strategic planning: {len(task_breakdown)} steps")
            execution_plan = self._create_plan_from_breakdown(task_breakdown, actions)
        else:
            print(f"[SmartAgent] Using dependency analysis for {len(actions)} actions")
            execution_plan = self._analyze_task_dependencies(actions)
        
        # Update execution state
        total_stages = execution_plan.get("total_stages", 1)  # Safe access with default
        self.execution_state.update({
            "execution_plan": execution_plan,
            "pending_steps": actions,
            "total_stages": total_stages,
            "original_intent": intent_analysis
        })
        
        # Step 3: Execute first parallel group
        first_group_indices = execution_plan["parallel_groups"][0]
        first_stage_actions = [actions[i] for i in first_group_indices]
        
        print(f"[SmartAgent] Executing stage 1/{total_stages}: {len(first_stage_actions)} parallel action(s)")
        
        # Generate integration requests for first stage
        integration_requests = await self._create_integration_requests_for_actions(first_stage_actions, context)
        
        # FIXED: If no valid integration requests generated, provide direct response
        if not integration_requests:
            print(f"[SmartAgent] No valid integration requests generated, providing direct response")
            response = await self._generate_direct_response(intent_analysis, context)
            return {"final_response": response}
        
        # Update state to track current stage
        self.execution_state["current_stage"] = 1
        self.execution_state["stage_timestamps"].append(datetime.now().isoformat())
        
        # CLEAN OUTPUT: Only return integration_requests for stage 1
        # This ensures only integration nodes receive the output, not response formatter
        return {
            "integration_requests": integration_requests
        }
    
    async def _process_integration_results_enhanced(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced integration results processing with multi-stage continuation"""
        
        current_stage = self.execution_state.get("current_stage", 0)
        total_stages = self.execution_state.get("total_stages", 1)
        execution_plan = self.execution_state.get("execution_plan", {})
        
        print(f"[SmartAgent] Processing stage {current_stage}/{total_stages} results")
        
        # Store results from current stage
        for i, result in enumerate(results):
            step_key = f"stage_{current_stage}_result_{i}"
            self.execution_state["step_results"][step_key] = result
        
        # ENHANCED: Store integration data persistently for future reference resolution
        session_id = self.execution_state.get("session_id", "default")
        if session_id and results:
            self._store_integration_data_persistently(session_id, results)
            
        # Update completed steps
        if current_stage <= len(execution_plan.get("parallel_groups", [])):
            current_group = execution_plan["parallel_groups"][current_stage - 1]
            for action_index in current_group:
                self.execution_state["completed_steps"].append(f"step_{action_index}")
        
        # ENHANCED: Check for autonomous chaining opportunities before finalizing
        # Prevent infinite loops - only allow chaining if not already chained in this session
        already_chained = self.execution_state.get("autonomous_chaining", False)
        
        if not already_chained:
            print(f"[SmartAgent] Checking autonomous chaining for {len(results)} results with original request: '{self.execution_state.get('original_request', 'N/A')}'")
            chaining_request = await self._check_autonomous_chaining_in_results(results, context)
            if chaining_request:
                print(f"[SmartAgent] Autonomous chaining triggered - returning new integration requests")
                return chaining_request
            else:
                print(f"[SmartAgent] No autonomous chaining opportunities detected")
        else:
            print(f"[SmartAgent] Autonomous chaining already performed - skipping to prevent loops")
        
        # Check if we're processing chained results and should finalize
        chaining_stage = self.execution_state.get("chaining_stage", "")
        if chaining_stage == "awaiting_chained_results":
            print(f"[SmartAgent] Processing chained results - finalizing response")
            self.execution_state["chaining_stage"] = "completed"
            # Force finalization by skipping stage checks
            return await self._synthesize_multi_stage_final_response(context)
        
        # Check if more stages are needed
        if current_stage < total_stages:
            # Continue to next stage
            print(f"[SmartAgent] Continuing to stage {current_stage + 1}/{total_stages}")
            return await self._execute_next_stage(context)
        else:
            # All stages complete - synthesize final response
            print(f"[SmartAgent] All stages complete - synthesizing final response")
            return await self._synthesize_multi_stage_final_response(context)
    
    async def _execute_next_stage(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the next stage in multi-stage workflow"""
        current_stage = self.execution_state["current_stage"]
        execution_plan = self.execution_state["execution_plan"]
        all_actions = self.execution_state["pending_steps"]
        
        # Get actions for next stage
        next_stage = current_stage + 1
        if next_stage <= len(execution_plan["parallel_groups"]):
            next_group_indices = execution_plan["parallel_groups"][current_stage]  # 0-based for next stage
            next_stage_actions = [all_actions[i] for i in next_group_indices]
            
            # ENHANCED: Apply result chaining from previous stages
            enhanced_actions = await self._apply_result_chaining(next_stage_actions)
            
            print(f"[SmartAgent] Executing stage {next_stage}/{self.execution_state.get('total_stages', 1)}: {len(enhanced_actions)} action(s)")
            
            # Generate integration requests for next stage
            integration_requests = await self._create_integration_requests_for_actions(enhanced_actions, context)
            
            # Update execution state
            self.execution_state["current_stage"] = next_stage
            self.execution_state["stage_timestamps"].append(datetime.now().isoformat())
            
            # CLEAN OUTPUT: Only return integration_requests for continuation stages
            return {
                "integration_requests": integration_requests
            }
        
        # Should not reach here, but fallback to final response
        return await self._synthesize_multi_stage_final_response(context)
    
    async def _apply_result_chaining(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply result chaining - inject previous step results into current step parameters"""
        enhanced_actions = []
        
        for action in actions:
            enhanced_action = action.copy()
            action_params = enhanced_action.get('parameters', {})
            
            # Check if this action needs results from previous stages
            execution_plan = self.execution_state.get("execution_plan", {})
            result_deps = execution_plan.get("result_dependencies", {})
            action_id = f"step_{actions.index(action)}"  # Find action index
            
            if action_id in result_deps:
                # This action depends on previous results
                for dep in result_deps[action_id]:
                    source_step = dep["source_step"]
                    target_param = dep["target_param"]
                    
                    # Find the result from previous stages
                    for step_key, step_result in self.execution_state["step_results"].items():
                        if source_step in step_key and step_result.get('success'):
                            # Extract relevant data from previous result
                            result_data = step_result.get('data', {})
                            
                            # Smart result injection based on parameter name
                            if target_param == 'page_id' and 'id' in result_data:
                                action_params[target_param] = result_data['id']
                            elif target_param == 'url' and 'url' in result_data:
                                action_params[target_param] = result_data['url']
                            elif target_param in result_data:
                                action_params[target_param] = result_data[target_param]
                            else:
                                # Fallback: inject entire previous result
                                action_params['previous_result'] = result_data
                            
                            print(f"[SmartAgent] Chained result: {target_param} = {action_params.get(target_param, 'injected')}")
                            break
            
            enhanced_action['parameters'] = action_params
            enhanced_actions.append(enhanced_action)
        
        return enhanced_actions
    
    async def _create_integration_requests_for_actions(self, actions: List[Dict[str, Any]], context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create integration requests for a set of actions"""
        integration_requests = []
        
        for i, action in enumerate(actions):
            tool_name = action.get('tool')
            operation = action.get('operation')
            parameters = action.get('parameters', {})
            
            # Find integration node for this tool
            integration_node_id = None
            for tool_key, tool_info in self.available_tools.items():
                if (tool_key == tool_name or 
                    tool_info.get('original_operation') == operation or
                    tool_name in tool_key):
                    integration_node_id = tool_info['integration_node_id']
                    break
            
            if integration_node_id:
                # Use the actual operation name from the tool info
                actual_operation = tool_info.get('original_operation', operation)
                
                integration_requests.append({
                    "integration_node_id": integration_node_id,
                    "tool_name": tool_name,  # Integration looks for this
                    "operation": actual_operation,  # Fallback for backward compatibility
                    "parameters": parameters,
                    "action_id": f"action_{i}",
                    "stage": self.execution_state.get('current_stage', 1),
                    "metadata": {
                        "tool_name": tool_name,
                        "stage": self.execution_state.get('current_stage', 1),
                        "session_id": self.execution_state.get('session_id', 'default')
                    }
                })
            else:
                print(f"[SmartAgent] Warning: No integration found for tool: {tool_name}")
        
        return integration_requests
    
    async def _synthesize_multi_stage_final_response(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize final response from all stages of multi-stage execution"""

        original_request = self.execution_state.get("original_request", "")
        total_stages = self.execution_state.get("total_stages", 1)
        step_results = self.execution_state.get("step_results", {})
        completed_steps = self.execution_state.get("completed_steps", [])

        # Analyze all results from all stages
        all_results = list(step_results.values())
        successful_results = [r for r in all_results if r.get('success', False)]
        failed_results = [r for r in all_results if not r.get('success', False)]

        print(f"[SmartAgent] Multi-stage execution complete: {len(successful_results)} successful, {len(failed_results)} failed across {total_stages} stage(s)")

        # Build comprehensive synthesis prompt
        agent_style = self.config.get('agent_style', 'professional')
        response_format = self.config.get('response_format', 'conversational')

        # USE EXISTING CONTEXT: Leverage already-analyzed intent and execution data
        original_intent = self.execution_state.get("original_intent", {})
        conversation_history = self.execution_state.get("context_data", {}).get("conversation_history", [])

        # Build conversation context for all cases
        conversation_context = ""
        if conversation_history:
            conversation_context = "Recent conversation context:\n"
            for msg in conversation_history[-2:]:  # Last 2 exchanges for context
                if 'user' in msg and 'agent' in msg:
                    conversation_context += f"User: {msg['user']}\nAgent: {msg['agent']}\n"

        # DECISION: Check if we have actual task results or just conversation
        has_task_results = len(successful_results) > 0 or len(failed_results) > 0

        if not has_task_results:
            # Pure conversation without task execution
            synthesis_prompt = f"""Respond conversationally to the user's request: "{original_request}"

{conversation_context}

This is a conversational interaction without specific task execution.
Provide a helpful, natural response based on the user's query.
Keep the response appropriately sized based on what the user is asking for."""

            synthesis_messages = [
                {"role": "system", "content": "You are a helpful assistant. Respond naturally to user requests."},
                {"role": "user", "content": synthesis_prompt}
            ]
        else:
            # We have task results - use intelligent prompting based on operation type

            # Analyze what operations were performed
            operations_performed = []
            for result in successful_results + failed_results:
                op = result.get('operation', 'unknown')
                operations_performed.append(op)

            # Determine if this is data retrieval or action
            data_operations = ['list', 'get', 'fetch', 'query', 'search', 'retrieve', 'show', 'find', 'view', 'read']
            is_data_retrieval = any(
                any(data_op in op.lower() for data_op in data_operations)
                for op in operations_performed
            )

            # Also check user's request intent
            request_lower = original_request.lower()
            user_wants_data = any(keyword in request_lower for keyword in [
                'show', 'list', 'get', 'fetch', 'find', 'search', 'display',
                'what are', 'give me', 'retrieve', 'view', 'see', 'check'
            ])

            # Build the synthesis prompt
            synthesis_prompt = f"""User request: "{original_request}"

{conversation_context}

Execution Summary:
- Intent detected: {original_intent.get('intent', 'unknown')}
- Operations performed: {', '.join(operations_performed)}
- Successful operations: {len(successful_results)}
- Failed operations: {len(failed_results)}

Complete Results Data:
{json.dumps(step_results, indent=2)}

CRITICAL INSTRUCTIONS FOR RESPONSE:
"""

            if is_data_retrieval or user_wants_data:
                # Data retrieval - show full data
                synthesis_prompt += """
This is a DATA RETRIEVAL request. The user wants to see the actual data.

MANDATORY: Present ALL the data from the results in a well-formatted way:
- For lists/collections: Show every item with all its details
- For payments: Display payment ID, amount (format as ₹), status, method, description, contact, etc.
- For database records: Show all fields and values
- For search results: Display all matching items
- If there are many items (>20), show the first 20 in detail and mention how many more exist

DO NOT SUMMARIZE OR CONDENSE THE DATA. The user explicitly asked to see this information.
Format it clearly using bullet points, tables, or structured lists as appropriate.
Make the data easy to read but COMPLETE."""
            else:
                # Action or mixed operations - provide appropriate response
                synthesis_prompt += """
This request involved performing actions or operations.

Provide an appropriate response that:
- Confirms what actions were successfully completed
- Mentions specific IDs, names, or key details from the results
- Explains any failures and what's needed to fix them
- Keeps the response conversational and appropriately sized
- If data was retrieved as part of the action, include relevant portions

Be specific about outcomes while keeping the tone natural."""

            synthesis_prompt += """

Remember: Adapt your response to what the user actually asked for. If they want data, show it all. If they performed an action, confirm it clearly."""

            synthesis_messages = [
                {"role": "system", "content": "You are a helpful assistant that adapts responses to user needs. For data requests, ALWAYS show the complete data. For actions, provide clear confirmations. Never unnecessarily summarize when full information is requested."},
                {"role": "user", "content": synthesis_prompt}
            ]

        response_text = await self._call_llm(synthesis_messages)

        # Update conversation memory with final response
        await self._update_conversation_memory(response_text, "assistant", context)
        
        return {
            "final_response": {
                "message": response_text,
                "success": len(successful_results) > len(failed_results),
                "format": response_format,
                "style": agent_style,
                "workflow_summary": {
                    "total_stages": total_stages,
                    "successful_operations": len(successful_results),
                    "failed_operations": len(failed_results),
                    "execution_time": self._calculate_total_execution_time(),
                    "completed_steps": completed_steps
                },
                "metadata": {
                    "original_request": original_request,
                    "multi_stage": True,
                    "session_id": self.execution_state.get('session_id'),
                    "timestamp": datetime.now().isoformat()
                }
            }
            # CLEAN OUTPUT: Removed agent_state to ensure clean routing
        }
    
    def _calculate_total_execution_time(self) -> float:
        """Calculate total execution time across all stages"""
        started_at = self.execution_state.get("started_at")
        if started_at:
            from datetime import datetime
            try:
                start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                total_seconds = (datetime.now() - start_time).total_seconds()
                return round(total_seconds, 2)
            except:
                pass
        return 0.0
    
    def _analyze_integration_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze results from integration executions"""
        successful = [r for r in results if r.get('success', False)]
        failed = [r for r in results if not r.get('success', False)]
        
        # Extract data from successful results
        aggregated_data = {}
        for result in successful:
            integration = result.get('integration', 'unknown')
            operation = result.get('operation', 'unknown')
            data = result.get('data', {})
            
            key = f"{integration}_{operation}"
            if key not in aggregated_data:
                aggregated_data[key] = []
            aggregated_data[key].append(data)
        
        return {
            "success_count": len(successful),
            "failure_count": len(failed), 
            "total_count": len(results),
            "success_rate": len(successful) / len(results) if results else 0,
            "successful_operations": successful,
            "failed_operations": failed,
            "aggregated_data": aggregated_data,
            "has_errors": len(failed) > 0
        }
    
    async def _synthesize_final_response(self, intent_analysis: Dict[str, Any], results_analysis: Dict[str, Any], user_message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize final response based on all available information"""
        
        response_format = self.config.get('response_format', 'conversational')
        agent_style = self.config.get('agent_style', 'professional')
        
        # ENHANCED: Check if this was a clarification request
        is_clarification = self._is_clarification_request(intent_analysis)
        clarification_context = ""
        
        if is_clarification and results_analysis['success_count'] > 0:
            clarification_context = """
CLARIFICATION CONTEXT: The user made an ambiguous request (like "this user", "that order") so you showed them available options first.
Now present the options in a user-friendly way and ask them to specify which one they want details for.
Format the list clearly and ask for their choice.
"""

        # ENHANCED: Analyze results for semantic mismatches and follow-up opportunities
        semantic_analysis = self._analyze_semantic_relationships(intent_analysis, results_analysis, user_message)
        
        # Build synthesis prompt
        synthesis_prompt = f"""Synthesize a {response_format} response in {agent_style} style.

Original user request: "{user_message}"
User intent: {intent_analysis.get('intent', 'unknown')}
{clarification_context}
{semantic_analysis.get('context_prompt', '')}

Execution results:
- Success rate: {results_analysis['success_rate']:.1%}  
- Successful operations: {results_analysis['success_count']}
- Failed operations: {results_analysis['failure_count']}

Successful results details:
{json.dumps(results_analysis['successful_operations'], indent=2)}

{f"Failed operations: {json.dumps(results_analysis['failed_operations'], indent=2)}" if results_analysis['has_errors'] else ""}

Generate a {agent_style} response that:
{"1. Present the available options clearly (since user was ambiguous)" if is_clarification else "1. Acknowledges what was accomplished"}
{"2. Ask user to specify which item they want details for" if is_clarification else "2. Presents key information clearly"}
3. Addresses any failures appropriately
4. Maintains {agent_style} tone throughout
{"5. Make it easy for user to specify their choice (use names, not technical IDs)" if is_clarification else ""}
"""

        synthesis_messages = [
            {"role": "system", "content": f"You are a {agent_style} assistant generating {response_format} responses."},
            {"role": "user", "content": synthesis_prompt}
        ]
        
        response_text = await self._call_llm(synthesis_messages)
        
        return {
            "message": response_text,
            "success": results_analysis['success_rate'] > 0.5,
            "format": response_format,
            "style": agent_style,
            "results_summary": f"{results_analysis['success_count']} successful, {results_analysis['failure_count']} failed",
            "metadata": {
                "intent": intent_analysis.get('intent'),
                "success_rate": results_analysis['success_rate'],
                "total_operations": results_analysis['total_count'],
                "timestamp": datetime.now().isoformat()
            }
        }
    
    async def _generate_clarification_request(self, intent_analysis: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a clarification request when missing parameters"""

        actions = intent_analysis.get('actions', [])
        missing_info = []

        for action in actions:
            if action.get('clarification_needed', False):
                tool_name = action.get('tool', '')
                operation = action.get('operation', '')
                parameters = action.get('parameters', {})

                # Find what's missing
                for param_name, param_value in parameters.items():
                    if not param_value:
                        missing_info.append(f"{param_name} for {operation}")

        # Generate natural clarification message
        clarification_prompt = f"""The user wants to: {intent_analysis.get('intent', 'perform an action')}

Required information is missing: {', '.join(missing_info) if missing_info else 'some parameters'}

Generate a helpful, conversational message asking for the missing information.
If there's an alternative that doesn't need parameters (like list_payments instead of get_orders), suggest it.

Be specific about what's needed and offer alternatives."""

        messages = [
            {"role": "system", "content": "You are a helpful assistant. Ask for missing information clearly and suggest alternatives when available."},
            {"role": "user", "content": clarification_prompt}
        ]

        response_text = await self._call_llm(messages)

        return {
            "message": response_text,
            "success": True,
            "format": "conversational",
            "needs_clarification": True,
            "missing_parameters": missing_info,
            "metadata": {
                "intent": intent_analysis.get('intent', 'unknown'),
                "timestamp": datetime.now().isoformat()
            }
        }

    async def _generate_direct_response(self, intent_analysis: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate direct response when no integrations needed"""
        
        agent_style = self.config.get('agent_style', 'professional')
        response_format = self.config.get('response_format', 'conversational')
        
        # Build direct response prompt
        prompt = f"""Provide a helpful {agent_style} response in {response_format} format.

User intent: {intent_analysis.get('intent', 'general')}
Context: {intent_analysis.get('user_context', '')}

The user doesn't need any external integrations for this request.
Provide a helpful, informative response that addresses their need directly."""

        messages = [
            {"role": "system", "content": f"You are a {agent_style} assistant."},
            {"role": "user", "content": prompt}
        ]
        
        response_text = await self._call_llm(messages)
        
        return {
            "message": response_text,
            "success": True,
            "format": response_format,
            "direct_response": True,
            "metadata": {
                "intent": intent_analysis.get('intent'),
                "timestamp": datetime.now().isoformat()
            }
        }
    
    async def _call_llm(self, messages: List[Dict[str, Any]]) -> str:
        """Call the selected LLM provider using configured credentials"""
        
        # Get and validate LLM configuration
        llm_validation = await self._validate_llm_configuration()
        if not llm_validation['valid']:
            raise Exception(f"{llm_validation['error']} {llm_validation['suggestion']}")
        
        # Get the provider configuration
        provider_config = llm_validation['provider_config']
        provider = provider_config.provider.value
        api_key = provider_config.api_key
        
        # Use model override if specified, otherwise use provider's default
        model_override = self.config.get('model_override', '').strip()
        if model_override:
            model = model_override
        else:
            model = provider_config.default_model or 'gpt-4'
        
        print(f"[SmartAgent] Using LLM: {provider} with model {model}")
        
        # Call the appropriate provider
        if provider == 'openai':
            return await self._call_openai(messages, model, api_key, provider_config)
        elif provider == 'anthropic':
            return await self._call_anthropic(messages, model, api_key, provider_config)
        elif provider == 'azure_openai':
            return await self._call_azure_openai(messages, model, api_key, provider_config)
        elif provider == 'google':
            return await self._call_google(messages, model, api_key, provider_config)
        else:
            raise NotImplementedError(f"LLM provider {provider} not implemented in Smart Agent")
    
    async def _call_openai(self, messages: List[Dict[str, Any]], model: str, api_key: str, provider_config: Any) -> str:
        """Call OpenAI API"""
        try:
            import aiohttp
            
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": model,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1000
            }
            
            timeout = aiohttp.ClientTimeout(total=self.config.get('timeout_seconds', 60))
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
                    else:
                        error_text = await response.text()
                        raise Exception(f"OpenAI API error {response.status}: {error_text}")
                        
        except Exception as e:
            self.logger.error(f"OpenAI call failed: {e}")
            return f"I encountered an error processing your request: {str(e)}"
    
    async def _call_anthropic(self, messages: List[Dict[str, Any]], model: str, api_key: str, provider_config: Any) -> str:
        """Call Anthropic API"""
        try:
            import aiohttp
            
            # Convert messages to Anthropic format
            system_message = ""
            user_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    user_messages.append(msg)
            
            headers = {
                "x-api-key": api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            payload = {
                "model": model,
                "max_tokens": 1000,
                "messages": user_messages,
                "system": system_message
            }
            
            timeout = aiohttp.ClientTimeout(total=self.config.get('timeout_seconds', 60))
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    "https://api.anthropic.com/v1/messages",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['content'][0]['text']
                    else:
                        error_text = await response.text()
                        raise Exception(f"Anthropic API error {response.status}: {error_text}")
                        
        except Exception as e:
            self.logger.error(f"Anthropic call failed: {e}")
            return f"I encountered an error processing your request: {str(e)}"
    
    async def _call_azure_openai(self, messages: List[Dict[str, Any]], model: str, api_key: str, provider_config: Any) -> str:
        """Call Azure OpenAI API"""
        try:
            import aiohttp
            
            azure_endpoint = provider_config.azure_endpoint
            deployment_name = provider_config.deployment_name or model
            api_version = provider_config.api_version
            
            if not azure_endpoint:
                raise Exception("Azure endpoint not configured")
            
            headers = {
                "api-key": api_key,
                "Content-Type": "application/json"
            }
            
            url = f"{azure_endpoint}/openai/deployments/{deployment_name}/chat/completions"
            payload = {
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1000
            }
            
            timeout = aiohttp.ClientTimeout(total=self.config.get('timeout_seconds', 60))
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(f"{url}?api-version={api_version}", headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
                    else:
                        error_text = await response.text()
                        raise Exception(f"Azure OpenAI API error {response.status}: {error_text}")
                        
        except Exception as e:
            self.logger.error(f"Azure OpenAI call failed: {e}")
            return f"I encountered an error processing your request: {str(e)}"
    
    async def _call_google(self, messages: List[Dict[str, Any]], model: str, api_key: str, provider_config: Any) -> str:
        """Call Google AI API"""
        try:
            import aiohttp
            
            # Convert messages to Google format
            prompt = ""
            for msg in messages:
                if msg["role"] == "system":
                    prompt += f"Instructions: {msg['content']}\n\n"
                elif msg["role"] == "user":
                    prompt += f"User: {msg['content']}\n"
                elif msg["role"] == "assistant":
                    prompt += f"Assistant: {msg['content']}\n"
            
            headers = {"Content-Type": "application/json"}
            
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 1000
                }
            }
            
            url = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent"
            
            timeout = aiohttp.ClientTimeout(total=self.config.get('timeout_seconds', 60))
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(f"{url}?key={api_key}", headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['candidates'][0]['content']['parts'][0]['text']
                    else:
                        error_text = await response.text()
                        raise Exception(f"Google AI API error {response.status}: {error_text}")
                        
        except Exception as e:
            self.logger.error(f"Google AI call failed: {e}")
            return f"I encountered an error processing your request: {str(e)}"
    
    async def _get_memory_context(self, query: str, context: Dict[str, Any]) -> str:
        """Get relevant context from memory nodes or simple semantic memory"""
        if not self.config.get('memory_enabled', True):
            return ""
        
        # ENHANCED: Try semantic conversation memory first
        semantic_context = await self._get_semantic_conversation_context(query, context)
        if semantic_context:
            return semantic_context
        
        # Fallback to existing memory nodes if available
        if not self.memory_nodes:
            return semantic_context or ""
        
        try:
            # Try memory manager first, then individual memory nodes
            if 'memory_manager' in self.memory_nodes:
                # Use memory manager for intelligent retrieval
                memory_result = await self._call_memory_node(
                    self.memory_nodes['memory_manager'],
                    {
                        'operation': 'retrieve',
                        'content': query,
                        'session_id': context.get('session_id', 'default')
                    },
                    context
                )
            elif 'short_term_memory' in self.memory_nodes:
                # Use short-term memory directly
                memory_result = await self._call_memory_node(
                    self.memory_nodes['short_term_memory'],
                    {
                        'operation': 'retrieve', 
                        'query': query,
                        'session_id': context.get('session_id', 'default')
                    },
                    context
                )
            else:
                return ""
            
            # Format memory context
            if memory_result and memory_result.get('result', {}).get('success'):
                memories = memory_result.get('result', {}).get('memories', [])
                if memories:
                    context_lines = []
                    for memory in memories[:5]:  # Use top 5 memories
                        content = memory.get('content', '')
                        if content and len(content.strip()) > 0:
                            context_lines.append(f"- {content[:100]}...")
                    
                    if context_lines:
                        return f"Relevant context from previous conversations:\n" + "\n".join(context_lines) + "\n\n"
            
        except Exception as e:
            print(f"[SmartAgent] Memory retrieval failed: {e}")
        
        return ""
    
    async def _get_semantic_conversation_context(self, query: str, context: Dict[str, Any]) -> str:
        """Get semantically relevant conversation context using lightweight embedding search"""
        try:
            # Get conversation history from execution state
            conversation_history = self.execution_state.get("context_data", {}).get("conversation_history", [])
            
            if not conversation_history or len(conversation_history) < 2:
                return ""
            
            # Ensure we have embeddings for conversations
            await self._ensure_conversation_embeddings(conversation_history)
            
            if not self.conversation_embeddings:
                return ""
            
            # Generate query embedding using simple method (no external dependencies)
            query_embedding = self._generate_simple_embedding(query)
            
            # Find semantically similar conversations
            relevant_conversations = self._find_similar_conversations(query_embedding, top_k=3)
            
            if relevant_conversations:
                context_parts = ["Relevant conversation context:"]
                for score, conv_text, metadata in relevant_conversations:
                    # Parse the conversation text back to user/agent format
                    if "User:" in conv_text and "Agent:" in conv_text:
                        context_parts.append(f"Previous context (relevance: {score:.2f}):")
                        context_parts.append(conv_text[:300] + "..." if len(conv_text) > 300 else conv_text)
                
                return "\n".join(context_parts) + "\n"
            
            return ""
            
        except Exception as e:
            print(f"[SmartAgent] Semantic conversation context failed: {e}")
            return ""
    
    async def _ensure_conversation_embeddings(self, conversation_history: List[Dict[str, Any]]) -> None:
        """Ensure we have embeddings for all conversations"""
        # Check if we need to generate embeddings for new conversations
        current_count = len(self.conversation_embeddings)
        history_count = len(conversation_history)
        
        if current_count < history_count:
            # Generate embeddings for new conversations
            for i in range(current_count, history_count):
                conv = conversation_history[i]
                user_msg = conv.get('user', '')
                agent_msg = conv.get('agent', '')
                
                # Combine user and agent messages for embedding
                conv_text = f"User: {user_msg}\nAgent: {agent_msg}"
                
                # Generate simple embedding
                embedding = self._generate_simple_embedding(conv_text)
                
                # Store embedding and metadata
                self.conversation_embeddings.append(embedding)
                self.conversation_texts.append(conv_text)
                self.conversation_metadata.append({
                    'timestamp': conv.get('timestamp', ''),
                    'user_message': user_msg,
                    'agent_message': agent_msg,
                    'index': i
                })
    
    def _generate_simple_embedding(self, text: str) -> List[float]:
        """Generate simple embedding using deterministic hash-based approach"""
        import hashlib
        import math
        
        # Create deterministic but varied embedding based on text content
        # This reuses the logic from RAG node but simplified
        
        # Text features
        features = [
            len(text),                    # Text length
            text.count(' '),             # Word count
            text.count('.'),             # Sentence count
            text.count('?'),             # Question count
            text.count('!'),             # Exclamation count
            len(set(text.lower())),      # Unique characters
            text.count('user:'),         # User messages
            text.count('agent:'),        # Agent messages
        ]
        
        # Generate deterministic vector based on text hash
        hash_val = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        
        # Create 64-dimensional embedding (smaller than RAG's 384 for efficiency)
        embedding = []
        for i in range(64):
            # Use hash and position to generate deterministic values
            val = math.sin(hash_val + i * 1000) + (features[i % len(features)] / 1000)
            embedding.append(val)
        
        # Normalize the embedding
        norm = math.sqrt(sum(x*x for x in embedding))
        if norm > 0:
            embedding = [x/norm for x in embedding]
        
        return embedding
    
    def _find_similar_conversations(self, query_embedding: List[float], top_k: int = 3) -> List[tuple]:
        """Find conversations most similar to query using cosine similarity"""
        import math
        
        if not self.conversation_embeddings:
            return []
        
        similarities = []
        
        for i, conv_embedding in enumerate(self.conversation_embeddings):
            # Calculate cosine similarity
            dot_product = sum(a * b for a, b in zip(query_embedding, conv_embedding))
            
            # Normalize (embeddings should already be normalized)
            query_norm = math.sqrt(sum(x*x for x in query_embedding))
            conv_norm = math.sqrt(sum(x*x for x in conv_embedding))
            
            if query_norm > 0 and conv_norm > 0:
                similarity = dot_product / (query_norm * conv_norm)
            else:
                similarity = 0.0
            
            # Only include if above minimum relevance threshold
            if similarity > 0.3:  # Minimum relevance threshold
                similarities.append((
                    similarity,
                    self.conversation_texts[i],
                    self.conversation_metadata[i]
                ))
        
        # Sort by similarity and return top_k
        similarities.sort(key=lambda x: x[0], reverse=True)
        return similarities[:top_k]
    
    def _store_integration_data_persistently(self, session_id: str, results: List[Dict[str, Any]]) -> None:
        """Store integration results persistently across Smart Agent re-initializations"""
        try:
            # Use file-based storage to survive instance re-creation
            storage_dir = Path(__file__).parent.parent.parent / "storage" / "session_data"
            storage_dir.mkdir(parents=True, exist_ok=True)
            storage_file = storage_dir / f"integration_data_{session_id}.json"
            
            # Load existing data
            existing_data = []
            if storage_file.exists():
                try:
                    with open(storage_file, 'r') as f:
                        existing_data = json.load(f)
                except Exception:
                    existing_data = []
            
            # Add new results with timestamps
            for result in results:
                result_with_timestamp = {
                    **result,
                    'stored_at': datetime.now().isoformat()
                }
                existing_data.append(result_with_timestamp)
            
            # Keep only recent results (last 20 for better context)
            recent_data = existing_data[-20:]
            
            # Save back to file
            with open(storage_file, 'w') as f:
                json.dump(recent_data, f, indent=2)
            
            print(f"[SmartAgent] Stored {len(results)} integration results persistently for session {session_id}")
            
        except Exception as e:
            print(f"[SmartAgent] Failed to store persistent integration data: {e}")
    
    def _get_recent_integration_data(self) -> str:
        """Get recent integration results data for reference resolution using persistent file storage"""
        try:
            session_id = self.execution_state.get("session_id", "default")
            
            # First check current execution step_results
            step_results = self.execution_state.get("step_results", {})
            all_results = list(step_results.values())
            
            # Load persistent data from file storage (survives re-initialization)
            storage_dir = Path(__file__).parent.parent.parent / "storage" / "session_data"
            storage_file = storage_dir / f"integration_data_{session_id}.json"
            
            persistent_results = []
            if storage_file.exists():
                try:
                    with open(storage_file, 'r') as f:
                        persistent_results = json.load(f)
                except Exception as e:
                    print(f"[SmartAgent] Failed to load persistent data: {e}")
                    persistent_results = []
            
            # Combine current and persistent results
            all_results.extend(persistent_results)
            
            if not all_results:
                return ""
            
            # Extract comprehensive reference data for LLM
            reference_data = []
            
            for result in all_results[-5:]:  # Last 5 results for reference
                if result.get('success', False):
                    operation = result.get('operation', '')
                    data = result.get('data', {})
                    
                    # Universal data extraction - get detailed item information
                    if isinstance(data, dict) and 'items' in data:
                        items = data['items']
                        operation_summary = f"From {operation}:"
                        
                        for i, item in enumerate(items[:5]):  # Up to 5 items for context
                            if isinstance(item, dict):
                                item_details = self._extract_item_details_universally(item, i + 1)
                                if item_details:
                                    reference_data.append(f"  {item_details}")
                        
                        if reference_data and not reference_data[-1].startswith(operation_summary):
                            reference_data.insert(-len(items[:5]), operation_summary)
            
            if reference_data:
                print(f"[SmartAgent] Providing reference data: {len(reference_data)} items for session {session_id}")
                return "Previous API data for reference resolution:\n" + "\n".join(reference_data[-15:])  # Limit for token efficiency
            
            print(f"[SmartAgent] No reference data available for session {session_id}")
            return ""
            
        except Exception as e:
            print(f"[SmartAgent] Failed to extract recent integration data: {e}")
            return ""
    
    async def _check_autonomous_chaining_in_results(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if integration results should trigger autonomous chaining to related entities"""
        try:
            # Get the original user request to understand what they wanted
            original_request = self.execution_state.get("original_request", "").lower()
            
            print(f"[SmartAgent] Autonomous chaining check: original_request='{original_request}'")
            
            if not original_request:
                print(f"[SmartAgent] No original request found for autonomous chaining")
                return None
            
            # Analyze successful results for chaining opportunities
            for i, result in enumerate(results):
                print(f"[SmartAgent] Analyzing result {i+1}: success={result.get('success', False)}, operation={result.get('operation', 'N/A')}")
                
                if not result.get('success', False):
                    continue
                    
                operation = result.get('operation', '')
                data = result.get('data', {})
                
                # Universal chaining opportunity detection
                chaining_opportunity = self._detect_universal_chaining_opportunity(original_request, operation, data)
                
                if chaining_opportunity:
                    print(f"[SmartAgent] Detected autonomous chaining opportunity: {chaining_opportunity['explanation']}")
                    
                    # Create and return chained integration request
                    return await self._create_chained_integration_request(chaining_opportunity, context)
                else:
                    print(f"[SmartAgent] No chaining opportunity for result {i+1}")
            
            return None
            
        except Exception as e:
            print(f"[SmartAgent] Autonomous chaining in results failed: {e}")
            return None
    
    def _detect_universal_chaining_opportunity(self, user_request: str, operation: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Universally detect chaining opportunities based on user intent vs received data"""
        
        print(f"[SmartAgent] Chaining detection: user_request='{user_request}', operation='{operation}'")
        
        if not isinstance(data, dict):
            print(f"[SmartAgent] Data is not dict, skipping chaining")
            return None
        
        # Universal pattern: look for relationship fields in data structure
        relationship_fields = []
        
        # Check top-level data fields
        for key, value in data.items():
            if key.endswith('_id') and value and key != 'id':
                relationship_fields.append((key, value))
                print(f"[SmartAgent] Found top-level relationship: {key}={value}")
        
        # Check items array (most common structure)
        if 'items' in data and isinstance(data['items'], list):
            print(f"[SmartAgent] Checking {len(data['items'])} items for relationships")
            for i, item in enumerate(data['items'][:3]):  # Check first 3 items
                if isinstance(item, dict):
                    for key, value in item.items():
                        if key.endswith('_id') and value and key != 'id':
                            relationship_fields.append((key, value))
                            print(f"[SmartAgent] Found item-level relationship: {key}={value}")
        
        # Analyze each relationship field for chaining opportunities
        for key, value in relationship_fields:
            entity_type = key.replace('_id', '')
            print(f"[SmartAgent] Analyzing relationship: {key}={value}, entity_type='{entity_type}'")
            
            # Check if user's original request mentioned this entity type
            if entity_type in user_request:
                print(f"[SmartAgent] User requested '{entity_type}' details - checking available tools")
                
                # Find if there's a tool that can get details for this entity type
                for tool_name, tool_info in self.available_tools.items():
                    tool_operation = tool_info.get('original_operation', '')
                    tool_description = tool_info.get('description', '').lower()
                    
                    print(f"[SmartAgent] Checking tool: {tool_name} -> {tool_operation}")
                    
                    # Universal matching: tool that can get details for this entity type
                    if (entity_type in tool_operation or 
                        f"get {entity_type}" in tool_description or
                        f"retrieve {entity_type}" in tool_description or
                        f"{entity_type} details" in tool_description):
                        
                        print(f"[SmartAgent] MATCH FOUND! Tool {tool_name} can get {entity_type} details")
                        
                        return {
                            "chain_to_operation": tool_operation,
                            "chain_to_tool": tool_name,
                            "parameter_name": key,
                            "parameter_value": value,
                            "entity_type": entity_type,
                            "explanation": f"User wanted {entity_type} details, found {key}={value} in {operation} data, chaining to {tool_operation}"
                        }
                    else:
                        print(f"[SmartAgent] No match: {tool_name} doesn't handle {entity_type} details")
            else:
                print(f"[SmartAgent] Entity type '{entity_type}' not mentioned in user request")
        
        print(f"[SmartAgent] No chaining opportunities found")
        return None
    
    async def _create_chained_integration_request(self, chaining_opportunity: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Create integration request for autonomous chaining"""
        try:
            tool_name = chaining_opportunity["chain_to_tool"]
            operation = chaining_opportunity["chain_to_operation"]
            param_name = chaining_opportunity["parameter_name"]
            param_value = chaining_opportunity["parameter_value"]
            
            # Find the target integration node
            target_integration = None
            for available_tool_name, tool_info in self.available_tools.items():
                if available_tool_name == tool_name:
                    target_integration = tool_info['integration_node_id']
                    break
            
            if not target_integration:
                return None
            
            # Create chained integration request
            chained_request = {
                "integration_node_id": target_integration,
                "operation": operation,
                "parameters": {param_name: param_value},
                "action_id": "autonomous_chain",
                "metadata": {
                    "autonomous_chaining": True,
                    "explanation": chaining_opportunity["explanation"]
                }
            }
            
            print(f"[SmartAgent] Executing autonomous chain: {operation} with {param_name}={param_value}")
            
            # Update execution state to indicate chaining
            self.execution_state["autonomous_chaining"] = True
            self.execution_state["chained_operation"] = operation
            self.execution_state["chaining_stage"] = "awaiting_chained_results"
            
            print(f"[SmartAgent] Returning chained integration request - expecting one more execution cycle")
            
            return {
                "integration_requests": [chained_request]
            }
            
        except Exception as e:
            print(f"[SmartAgent] Failed to create chained request: {e}")
            return None
    
    def _extract_item_details_universally(self, item: Dict[str, Any], position: int) -> str:
        """Extract item details universally for any data structure"""
        if not isinstance(item, dict):
            return ""
        
        details = [f"Item {position}:"]
        
        # Extract primary ID (the main identifier)
        primary_id = item.get('id', '')
        if primary_id:
            details.append(f"ID={primary_id}")
        
        # Extract all relationship IDs (parent entities)
        for key, value in item.items():
            if key.endswith('_id') and value and key != 'id':
                entity_type = key.replace('_id', '')
                details.append(f"{entity_type}={value}")
        
        # Extract key descriptive fields
        descriptive_fields = ['name', 'email', 'title', 'status', 'amount', 'description', 'type']
        for field in descriptive_fields:
            if field in item and item[field]:
                details.append(f"{field}={item[field]}")
        
        return " ".join(details) if len(details) > 1 else ""
    
    async def _update_conversation_memory(self, message: str, role: str, context: Dict[str, Any]) -> None:
        """Update conversation memory if memory nodes are available"""
        if not self.config.get('memory_enabled', True) or not self.memory_nodes:
            return
        
        try:
            memory_data = {
                "content": message,
                "metadata": {
                    "role": role,
                    "timestamp": datetime.now().isoformat(),
                    "importance": 0.8 if role == "user" else 0.6
                }
            }
            
            # Store in appropriate memory node
            if 'memory_manager' in self.memory_nodes:
                await self._call_memory_node(
                    self.memory_nodes['memory_manager'],
                    {
                        'operation': 'store',
                        'content': message,
                        'metadata': memory_data['metadata'],
                        'session_id': context.get('session_id', 'default')
                    },
                    context
                )
            elif 'short_term_memory' in self.memory_nodes:
                await self._call_memory_node(
                    self.memory_nodes['short_term_memory'], 
                    {
                        'operation': 'store',
                        'data': memory_data,
                        'session_id': context.get('session_id', 'default')
                    },
                    context
                )
                
        except Exception as e:
            print(f"[SmartAgent] Failed to update memory: {e}")
    
    async def _call_memory_node(self, node_id: str, inputs: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Call a memory node (simulation - would integrate with workflow runtime)"""
        # This would integrate with the actual workflow runtime to execute memory nodes
        # For now, returning a mock response
        return {
            "result": {"success": True, "memories": []},
            "context": {}
        }
    
    async def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "final_response": {
                "message": f"I apologize, but I encountered an issue: {error_message}",
                "success": False,
                "error": error_message,
                "timestamp": datetime.now().isoformat()
            },
            "agent_state": {
                "status": "error",
                "error": error_message,
                "timestamp": datetime.now().isoformat()
            }
        }
    
    async def _handle_error(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle execution errors gracefully"""
        error_msg = str(error)
        self.logger.error(f"Smart Agent error: {error_msg}")
        
        # Try to provide helpful error message based on error type
        if "api_key" in error_msg.lower():
            helpful_msg = "Please check your LLM API key configuration."
        elif "timeout" in error_msg.lower():
            helpful_msg = "The operation timed out. Please try again or increase the timeout setting."
        elif "integration" in error_msg.lower():
            helpful_msg = "There was an issue with one of the connected integrations."
        else:
            helpful_msg = "Please try rephrasing your request or check the agent configuration."
        
        return await self._create_error_response(f"{helpful_msg} (Error: {error_msg})")
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the final agent"""
        config = self.config
        provider = config.get('llm_provider', 'openai')
        model = config.get('model', 'gpt-4')
        style = config.get('agent_style', 'professional')
        
        return f'''
# Smart Agent initialization
smart_agent = SmartAgent(
    llm_provider="{provider}",
    model="{model}",
    agent_style="{style}",
    reasoning_enabled={config.get('reasoning_enabled', True)},
    planning_enabled={config.get('planning_enabled', True)},
    memory_enabled={config.get('memory_enabled', True)}
)

# Auto-discovery of integrations
discovered_tools = smart_agent.discover_integrations(workflow_context)
print(f"Discovered {{len(discovered_tools)}} tools from integrations")

# Process user input with complete AI pipeline
async def handle_user_request(user_input, session_id="default"):
    # Smart agent handles everything:
    # 1. Intent analysis with reasoning
    # 2. Memory retrieval and context  
    # 3. Task planning if needed
    # 4. Integration routing and execution
    # 5. Response synthesis
    # 6. Memory updates
    
    result = await smart_agent.process_complete(
        user_input=user_input,
        session_id=session_id,
        context={{
            "integrations": discovered_tools,
            "memory": memory_config,
            "style": "{style}"
        }}
    )
    
    return result["final_response"]["message"]

# Example usage
response = await handle_user_request(
    "Create a Notion page for John's order worth $500"
)
print(response)
'''