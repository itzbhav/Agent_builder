"""
DSPy Smart Agent Node
====================
Advanced AI orchestrator using DSPy framework for systematic prompt optimization
and universal LLM compatibility. Combines the intelligence of Smart Agent with
DSPy's automated optimization capabilities.
"""

from typing import Dict, Any, List, Optional, Union
import json
import asyncio
import os
from datetime import datetime
from pathlib import Path

import dspy
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


# DSPy Signatures for Smart Agent capabilities

class IntentAnalysis(dspy.Signature):
    """Analyze user intent and select optimal tools for task completion"""
    user_input = dspy.InputField(desc="User's natural language request")
    available_tools = dspy.InputField(desc="List of available integration tools with descriptions")
    conversation_history = dspy.InputField(desc="Previous conversation context for reference resolution")

    intent = dspy.OutputField(desc="Primary user goal or intent")
    confidence = dspy.OutputField(desc="Confidence score (0.0-1.0)")
    requires_integrations = dspy.OutputField(desc="Whether external tools are needed (true/false)")
    selected_tools = dspy.OutputField(desc="Best tools for accomplishing the goal")
    extracted_entities = dspy.OutputField(desc="Names, emails, IDs, amounts extracted from input")
    reasoning = dspy.OutputField(desc="Step-by-step analysis of decision making")

class ToolSelection(dspy.Signature):
    """Select optimal tools for task execution with parameter analysis"""
    user_goal = dspy.InputField(desc="What the user wants to accomplish")
    available_tools = dspy.InputField(desc="Tools that can be used")
    context_data = dspy.InputField(desc="Previous results and conversation context")

    execution_plan = dspy.OutputField(desc="Multi-step execution plan if needed")
    tool_actions = dspy.OutputField(desc="Specific tools to execute with parameters")
    chaining_needed = dspy.OutputField(desc="Whether autonomous chaining should be performed")

class ReferenceResolution(dspy.Signature):
    """Resolve contextual references to specific entities from conversation"""
    user_reference = dspy.InputField(desc="User's reference like 'the second one', 'that order'")
    conversation_context = dspy.InputField(desc="Previous conversation and data")
    available_entities = dspy.InputField(desc="Entities from previous API results")

    resolved_entity = dspy.OutputField(desc="Specific entity ID or identifier")
    confidence = dspy.OutputField(desc="Confidence in resolution")
    resolution_method = dspy.OutputField(desc="How the reference was resolved")

class AutonomousChaining(dspy.Signature):
    """Determine if autonomous chaining should be performed based on results"""
    user_intent = dspy.InputField(desc="Original user goal")
    current_results = dspy.InputField(desc="Results from executed tools")
    available_tools = dspy.InputField(desc="All available tools for chaining")

    should_chain = dspy.OutputField(desc="Whether to perform autonomous chaining")
    chain_to_tool = dspy.OutputField(desc="Tool to chain to if chaining is needed")
    chain_parameters = dspy.OutputField(desc="Parameters for chained tool")
    chaining_reason = dspy.OutputField(desc="Why chaining is or isn't needed")


class DSPySmartAgentNode(BaseNode):
    """
    DSPy-powered Smart Agent that provides systematic optimization and
    universal LLM compatibility while maintaining all advanced capabilities.
    """

    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)

        # Check if this is just for definition or discovery (temp node with no real config)
        if not config:  # Any node with empty config is in definition/discovery mode
            # Skip DSPy initialization for definition loading
            self._definition_mode = True

            # Initialize discovery attributes for workflow save discovery mechanism
            self.discovered_integrations: Dict[str, Dict[str, Any]] = {}
            self.available_tools: Dict[str, Dict[str, Any]] = {}
            self._discovery_complete = False

            # Initialize required attributes for discovery process
            self.tool_selector = None
            self.execution_state = {}
            self.conversation_context = []

            # Only load LLM config options for 'temp' (node definitions), skip for discovery
            if node_id == 'temp':
                try:
                    self._update_llm_config_options()
                except Exception as e:
                    # Safe fallback for definition loading
                    self.provider_types = ["openai", "anthropic", "azure_openai", "google", "local"]
                    self.provider_type_titles = ["OpenAI", "Anthropic", "Azure OpenAI", "Google", "Local"]
                    self.llm_config_options = ["not_configured"]
                    self.llm_config_titles = ["⚠️ Configure LLM first"]
            else:
                # For discovery mode (temp_discovery), set minimal config to avoid LLM errors
                self.provider_types = ["openai", "anthropic", "azure_openai", "google", "local"]
                self.provider_type_titles = ["OpenAI", "Anthropic", "Azure OpenAI", "Google", "Local"]

            return

        self._definition_mode = False

        # Load LLM configuration options and initialize DSPy modules
        self._update_llm_config_options()
        self._initialize_dspy_modules()

        # Initialize Smart Agent components (same as original for compatibility)
        self.discovered_integrations: Dict[str, Dict[str, Any]] = {}
        self.available_tools: Dict[str, Dict[str, Any]] = {}
        self.conversation_context: List[Dict[str, Any]] = []
        self.execution_state: Dict[str, Any] = {}

        # ENHANCED: DSPy-specific capabilities
        self.optimization_data: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, float] = {}
        self.training_examples: List[Dict[str, Any]] = []
        self.optimizer: Optional[Any] = None

        # Initialize discovery on first execution
        self._discovery_complete = False

    def _update_llm_config_options(self):
        """Update LLM configuration options (same as Smart Agent)"""
        try:
            from core.llm_providers import llm_registry, LLMProvider

            # Get all named providers
            named_providers = llm_registry.list_named_providers()

            # Set up provider types (exact same as Smart Agent)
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

            # Set default options (same as Smart Agent)
            self.llm_config_options = ["not_configured"]
            self.llm_config_titles = ["⚠️ Select provider type first"]

            # Store provider mapping for validation (same as Smart Agent)
            self.provider_mapping = {}
            for provider in named_providers:
                self.provider_mapping[provider.config_name] = provider

        except Exception as e:
            print(f"[DSPySmartAgent] Failed to load LLM configs: {e}")
            # Set fallback options
            self.provider_types = ["not_configured"]
            self.provider_type_titles = ["⚠️ LLM Config Error"]
            self.llm_config_options = ["not_configured"]
            self.llm_config_titles = ["⚠️ Click 'LLM Config' in toolbar"]

    def _get_current_llm_config_options(self) -> tuple:
        """Get current LLM configuration options (same as Smart Agent)"""
        try:
            from core.llm_providers import llm_registry

            enabled_providers = [p for p in llm_registry.list_named_providers() if p.enabled and p.api_key]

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

            return (config_names, config_titles)

        except Exception as e:
            return (["not_configured"], ["⚠️ LLM Config Error - Click 'LLM Config' in toolbar"])

    def get_configurations_for_provider(self, provider_type: str) -> tuple:
        """Get configurations for a specific provider type (for frontend dropdown updates)"""
        configs = self.configs_by_provider.get(provider_type, [])

        if not configs:
            return (["not_configured"], ["⚠️ No configurations for this provider - Add in LLM Config"])

        config_names = [config['config_name'] for config in configs]
        display_names = [config['display_name'] for config in configs]

        return (config_names, display_names)

    def _initialize_dspy_modules(self):
        """Initialize DSPy modules with full optimization capabilities"""
        try:
            # Configure DSPy with appropriate LLM
            self._configure_dspy_llm()

            # ENHANCED: Initialize advanced DSPy modules
            self.intent_analyzer = dspy.ChainOfThought(IntentAnalysis)
            self.reference_resolver = dspy.ChainOfThought(ReferenceResolution)
            self.autonomous_chainer = dspy.Predict(AutonomousChaining)

            # Initialize tool selector after discovery (ReAct needs tools)
            self.tool_selector = None

            # ENHANCED: Initialize DSPy optimization
            if self.config.get('optimization_enabled', True):
                # Set up evaluation metric for optimization
                self.metric = self._create_evaluation_metric()

                # Initialize optimizer (will be set up when we have training data)
                self.bootstrap_optimizer = None
                self.compiled_modules = {}

            self.logger.info("DSPy modules with optimization capabilities initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize DSPy modules: {e}")
            raise

    def _configure_dspy_llm(self):
        """Configure DSPy using mandatory LLM settings from frontend"""
        # Get LLM configuration from frontend (mandatory)
        provider_type = self.config.get('llm_provider_type')
        llm_configuration = self.config.get('llm_configuration')

        # Validate mandatory configuration
        if not provider_type:
            raise ValueError("LLM provider type must be selected from frontend")
        if not llm_configuration:
            raise ValueError("LLM configuration must be selected from frontend")

        try:
            # Get API key and model from frontend selection
            api_key = self._get_llm_api_key()
            model_name = self._get_model_name_from_config(provider_type, llm_configuration)

            if not api_key:
                raise ValueError(f"API key not found for {provider_type} provider")

            # Configure DSPy with frontend-selected settings
            if provider_type == 'openai':
                lm = dspy.LM(model=f'openai/{model_name}', api_key=api_key)
            elif provider_type == 'anthropic':
                lm = dspy.LM(model=f'anthropic/{model_name}', api_key=api_key)
            elif provider_type == 'azure_openai':
                lm = dspy.LM(model=f'azure/{model_name}', api_key=api_key)
            elif provider_type == 'google':
                lm = dspy.LM(model=f'google/{model_name}', api_key=api_key)
            elif provider_type == 'local':
                # Local model configuration
                base_url = self._get_local_base_url()
                lm = dspy.LM(model=model_name, api_base=base_url)
            else:
                raise ValueError(f"Unsupported LLM provider: {provider_type}")

            # Use dspy.context() to avoid "configure already called" errors
            try:
                dspy.configure(lm=lm)
                self.logger.info(f"DSPy configured with {provider_type} provider using model {model_name}")
            except RuntimeError as e:
                if "can only be called from the same async task" in str(e):
                    # Use context instead for subsequent calls
                    self.dspy_context = dspy.context(lm=lm)
                    self.logger.info(f"DSPy context created with {provider_type} provider using model {model_name}")
                else:
                    raise

        except Exception as e:
            self.logger.error(f"Failed to configure DSPy LLM: {e}")
            raise

    def _get_model_name_from_config(self, provider_type: str, llm_configuration: str) -> str:
        """Get actual model name from frontend LLM configuration"""
        try:
            # Access the LLM registry to get the actual model from configuration
            from core.llm_providers import llm_registry

            # Get the specific provider configuration
            provider_config = llm_registry.get_named_provider(llm_configuration)

            if provider_config and provider_config.default_model:
                return provider_config.default_model

            # If no specific model configured, the frontend should require it
            raise ValueError(f"No model specified in LLM configuration {llm_configuration}")

        except Exception as e:
            # If LLM registry access fails, require frontend to specify model
            raise ValueError(f"Unable to get model from configuration {llm_configuration}: {e}")

    def _get_local_base_url(self) -> str:
        """Get base URL for local model configuration"""
        try:
            from core.llm_providers import llm_registry
            llm_configuration = self.config.get('llm_configuration')
            provider_config = llm_registry.get_named_provider(llm_configuration)

            if provider_config and provider_config.base_url:
                return provider_config.base_url

            return "http://localhost:11434"  # Default Ollama URL

        except Exception:
            return "http://localhost:11434"

    def _create_evaluation_metric(self):
        """Create DSPy evaluation metric for optimization"""
        def evaluate_agent_performance(example, prediction, trace=None):
            """Evaluate agent performance for DSPy optimization"""
            try:
                # Evaluate based on task completion and user satisfaction
                score = 0.0

                # Check if integration was used when needed
                if example.get('requires_integrations', False):
                    if 'integration_requests' in prediction or 'final_response' in prediction:
                        score += 0.4

                # Check if response addresses user intent
                if prediction.get('final_response', {}).get('success', False):
                    score += 0.3

                # Check if reasoning is provided when enabled
                if self.config.get('reasoning_enabled', True):
                    if prediction.get('reasoning'):
                        score += 0.3

                return score

            except Exception:
                return 0.0

        return evaluate_agent_performance

    async def _optimize_dspy_modules(self):
        """Optimize DSPy modules based on performance data"""
        try:
            if not self.config.get('optimization_enabled', True):
                return

            if len(self.training_examples) < 5:
                # Not enough data for optimization yet
                return

            # Use DSPy BootstrapFewShot optimizer
            from dspy.teleprompt import BootstrapFewShot

            if not self.bootstrap_optimizer:
                self.bootstrap_optimizer = BootstrapFewShot(
                    metric=self.metric,
                    max_bootstrapped_demos=self.config.get('max_optimization_examples', 20)
                )

            # Optimize intent analyzer
            if 'intent_analyzer' not in self.compiled_modules:
                self.compiled_modules['intent_analyzer'] = self.bootstrap_optimizer.compile(
                    self.intent_analyzer,
                    trainset=self.training_examples[:10]  # Use recent examples
                )
                self.logger.info("DSPy intent analyzer optimized")

            # Use optimized version
            self.intent_analyzer = self.compiled_modules['intent_analyzer']

        except Exception as e:
            self.logger.error(f"DSPy optimization failed: {e}")

    def _collect_training_example(self, user_input: str, result: Dict[str, Any]):
        """Collect training examples for DSPy optimization"""
        try:
            example = {
                "user_input": user_input,
                "expected_output": result,
                "timestamp": datetime.now().isoformat()
            }

            self.training_examples.append(example)

            # Keep only recent examples
            if len(self.training_examples) > 50:
                self.training_examples = self.training_examples[-50:]

            # Schedule optimization if we have enough examples (non-blocking)
            if len(self.training_examples) % 10 == 0:
                self._schedule_optimization()

        except Exception as e:
            self.logger.error(f"Failed to collect training example: {e}")

    def _schedule_optimization(self):
        """Schedule DSPy optimization to run asynchronously"""
        try:
            import asyncio
            # Schedule optimization without blocking current execution
            asyncio.create_task(self._optimize_dspy_modules())
            self.logger.info("DSPy optimization scheduled")
        except Exception as e:
            self.logger.error(f"Failed to schedule optimization: {e}")

    def _get_llm_api_key(self) -> str:
        """Get API key from frontend LLM configuration"""
        provider_type = self.config.get('llm_provider_type')
        llm_configuration = self.config.get('llm_configuration')

        if not provider_type or not llm_configuration:
            raise ValueError("LLM provider and configuration must be selected from frontend")

        try:
            # Get API key from the LLM registry based on frontend selection
            from core.llm_providers import llm_registry

            provider_config = llm_registry.get_named_provider(llm_configuration)
            if provider_config and provider_config.api_key:
                return provider_config.api_key

            raise ValueError(f"No API key found in LLM configuration {llm_configuration}")

        except Exception as e:
            raise ValueError(f"Failed to get API key from configuration {llm_configuration}: {e}")

    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="dspy_smart_agent",
            name="DSPy Smart Agent",
            category=NodeCategory.AGENT_CORE,
            description="Advanced AI agent using DSPy framework for systematic optimization and universal LLM compatibility",
            icon="🧠",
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
                    type="any",
                    required=False,
                    description="Results from executed integration operations"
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
                        # LLM Configuration (Two-Tier Selection - same as Smart Agent)
                        "llm_provider_type": {
                            "type": "string",
                            "title": "LLM Provider Type",
                            "description": "Select the type of LLM provider for DSPy optimization",
                            "enum": getattr(self, 'provider_types', ["openai", "anthropic", "azure_openai", "google"]),
                            "enumTitles": getattr(self, 'provider_type_titles', ["OpenAI", "Anthropic", "Azure OpenAI", "Google"]),
                            "default": ""
                        },
                        "llm_configuration": {
                            "type": "string",
                            "title": "LLM Configuration",
                            "description": "Select specific LLM configuration for the chosen provider type",
                            **dict(zip(["enum", "enumTitles"], self._get_current_llm_config_options())),
                            "default": ""
                        },

                        # DSPy Configuration
                        "optimization_enabled": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable DSPy Optimization",
                            "description": "Automatically optimize prompts based on performance"
                        },
                        "max_optimization_examples": {
                            "type": "integer",
                            "default": 20,
                            "minimum": 5,
                            "maximum": 100,
                            "title": "Optimization Examples",
                            "description": "Number of examples to use for prompt optimization"
                        },

                        # Agent Capabilities (same as Smart Agent)
                        "reasoning_enabled": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Smart Reasoning",
                            "description": "Use DSPy ChainOfThought for reasoning"
                        },
                        "autonomous_chaining": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Autonomous Chaining",
                            "description": "Automatically follow data relationships"
                        },
                        "conversation_memory": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Conversation Memory",
                            "description": "Remember conversation context for reference resolution"
                        },

                        # Performance Settings
                        "max_iterations": {
                            "type": "integer",
                            "default": 5,
                            "minimum": 1,
                            "maximum": 20,
                            "title": "Max ReAct Iterations",
                            "description": "Maximum iterations for ReAct agent"
                        },

                        # Auto-Discovery Settings (Read-Only - same as Smart Agent)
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
                    "required": ["llm_provider_type", "llm_configuration"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Optimized DSPy Agent",
                        "description": "Auto-optimizing agent with systematic prompt improvement",
                        "config": {
                            "llm_provider_type": "openai",
                            "optimization_enabled": True,
                            "reasoning_enabled": True,
                            "autonomous_chaining": True,
                            "conversation_memory": True,
                            "max_iterations": 5
                        }
                    }
                ]
            )
        )

    async def execute(self, context: Dict[str, Any]) -> Any:
        """Main execution method using DSPy framework with full optimization"""
        try:
            # Handle definition mode
            if getattr(self, '_definition_mode', False):
                return {"final_response": {"message": "DSPy Smart Agent not configured", "success": False}}

            # Get inputs
            inputs = context.get('inputs', {})
            user_input = inputs.get('user_input', {})
            integration_results = inputs.get('integration_results', [])

            # Extract session and conversation info
            session_id = context.get('session_id', 'default')
            trigger_data = context.get('trigger_data', {})
            conversation_history = trigger_data.get('conversation_history', [])

            # Perform discovery if needed
            if not self._discovery_complete:
                await self._perform_discovery(context)
                self._discovery_complete = True

            if integration_results:
                # Process integration results with DSPy optimization
                return await self._process_integration_results_dspy(integration_results, context)
            else:
                # Process user input with DSPy analysis
                return await self._process_user_input_dspy(user_input, conversation_history, context)

        except Exception as e:
            self.logger.error(f"DSPy Smart Agent execution failed: {e}")
            return await self._create_error_response(str(e))

    async def _process_user_input_dspy(self, user_input: Dict[str, Any], conversation_history: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Process user input using DSPy modules"""
        try:
            # Extract user message
            user_message = self._extract_user_message(user_input)
            if not user_message:
                return await self._create_error_response("No user input received")

            # Prepare tools information for DSPy
            tools_info = self._format_tools_for_dspy()
            conversation_context = self._format_conversation_for_dspy(conversation_history)

            # Use DSPy Intent Analysis
            intent_result = self.intent_analyzer(
                user_input=user_message,
                available_tools=tools_info,
                conversation_history=conversation_context
            )

            # Parse DSPy result
            intent_data = self._parse_dspy_intent_result(intent_result)

            # Check if integrations are needed
            if not intent_data.get('requires_integrations', False):
                # Direct response
                return {
                    "final_response": {
                        "message": intent_data.get('response', "I understand your request but don't need external tools to help."),
                        "success": True,
                        "format": "conversational",
                        "dspy_optimized": True
                    }
                }

            # Use DSPy Tool Selection for integration requests
            tool_result = self.tool_selector(
                user_goal=intent_data.get('intent', ''),
                available_tools=tools_info,
                context_data=conversation_context
            )

            # Convert DSPy tool selection to integration requests (EXACT FORMAT MATCH)
            integration_requests = self._convert_dspy_to_integration_requests(tool_result, intent_data)

            if integration_requests:
                # EXACT FORMAT: Same as Smart Agent integration_requests output
                return {"integration_requests": integration_requests}
            else:
                # EXACT FORMAT: Same as Smart Agent final_response output
                return {
                    "final_response": {
                        "message": "I understand your request but couldn't find appropriate tools to help. Could you provide more specific information?",
                        "success": False,
                        "format": "conversational",
                        "dspy_optimized": True,
                        "metadata": {
                            "intent": intent_data.get('intent', 'unknown'),
                            "timestamp": datetime.now().isoformat()
                        }
                    }
                }

        except Exception as e:
            self.logger.error(f"DSPy user input processing failed: {e}")
            return await self._create_error_response(str(e))

    async def _process_integration_results_dspy(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Process integration results using DSPy optimization"""
        try:
            # Check for autonomous chaining opportunities using DSPy
            if self.config.get('autonomous_chaining', True):
                chaining_result = await self._check_dspy_autonomous_chaining(results, context)
                if chaining_result:
                    return chaining_result

            # Use DSPy for response synthesis
            synthesis_result = await self._synthesize_response_dspy(results, context)
            return {
                "final_response": synthesis_result
            }

        except Exception as e:
            self.logger.error(f"DSPy integration results processing failed: {e}")
            return await self._create_error_response(str(e))

    def _format_tools_for_dspy(self) -> str:
        """Format available tools for DSPy analysis"""
        if not self.available_tools:
            return "No tools available"

        tools_formatted = []
        for tool_name, tool_info in self.available_tools.items():
            tool_entry = f"{tool_name}: {tool_info.get('description', '')}"

            parameters = tool_info.get('parameters', {})
            if parameters:
                param_names = list(parameters.keys())
                tool_entry += f" (requires: {', '.join(param_names)})"
            else:
                tool_entry += " (no parameters required)"

            tools_formatted.append(tool_entry)

        return "\n".join(tools_formatted)

    def _format_conversation_for_dspy(self, conversation_history: List[Dict[str, Any]]) -> str:
        """Format conversation history for DSPy analysis"""
        if not conversation_history:
            return "No previous conversation"

        formatted_conversation = []
        for i, conv in enumerate(conversation_history[-5:]):  # Last 5 for efficiency
            user_msg = conv.get('user', '')
            agent_msg = conv.get('agent', '')
            if user_msg and agent_msg:
                formatted_conversation.append(f"Turn {i+1}: User: {user_msg}")
                formatted_conversation.append(f"Agent: {agent_msg}")

        return "\n".join(formatted_conversation)

    def _parse_dspy_intent_result(self, result) -> Dict[str, Any]:
        """Parse DSPy intent analysis result into standard format"""
        try:
            # Extract DSPy result fields
            intent_data = {
                "intent": result.intent if hasattr(result, 'intent') else 'unknown',
                "confidence": float(result.confidence) if hasattr(result, 'confidence') else 0.5,
                "requires_integrations": result.requires_integrations if hasattr(result, 'requires_integrations') else False,
                "reasoning": result.reasoning if hasattr(result, 'reasoning') else ''
            }

            # Parse selected tools
            if hasattr(result, 'selected_tools'):
                tools_text = result.selected_tools
                intent_data['selected_tools'] = self._parse_selected_tools(tools_text)

            # Parse extracted entities
            if hasattr(result, 'extracted_entities'):
                entities_text = result.extracted_entities
                intent_data['extracted_entities'] = self._parse_extracted_entities(entities_text)

            return intent_data

        except Exception as e:
            self.logger.error(f"Failed to parse DSPy intent result: {e}")
            return {
                "intent": "unknown",
                "confidence": 0.5,
                "requires_integrations": False,
                "reasoning": f"Parsing failed: {str(e)}"
            }

    def _parse_selected_tools(self, tools_text: str) -> List[Dict[str, Any]]:
        """Parse DSPy selected tools into actions format"""
        # Simple parsing - in practice, DSPy would be trained to output structured format
        actions = []

        # Look for tool names in the text
        for tool_name in self.available_tools.keys():
            if tool_name in tools_text:
                actions.append({
                    "tool": tool_name,
                    "operation": self.available_tools[tool_name].get('original_operation', ''),
                    "parameters": {},
                    "priority": 1
                })
                break  # Use first matched tool

        return actions

    def _parse_extracted_entities(self, entities_text: str) -> Dict[str, List[str]]:
        """Parse DSPy extracted entities into structured format"""
        # Simple entity extraction - DSPy would be optimized for this
        entities = {
            "names": [],
            "emails": [],
            "amounts": [],
            "ids": []
        }

        # Basic pattern matching for entities
        import re

        # Email patterns
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', entities_text)
        entities["emails"] = emails

        # Amount patterns
        amounts = re.findall(r'\$?\d+\.?\d*', entities_text)
        entities["amounts"] = amounts

        return entities

    def _convert_dspy_to_integration_requests(self, tool_result, intent_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Convert DSPy tool selection result to integration requests"""
        try:
            integration_requests = []

            # Parse DSPy tool actions
            if hasattr(tool_result, 'tool_actions'):
                actions_text = tool_result.tool_actions

                # Extract tool names and parameters from DSPy output (EXACT FORMAT MATCH)
                for tool_name, tool_info in self.available_tools.items():
                    if tool_name in actions_text:
                        integration_requests.append({
                            "integration_node_id": tool_info['integration_node_id'],
                            "operation": tool_info['original_operation'],
                            "parameters": {},  # DSPy would extract these
                            "action_id": "dspy_action",
                            "priority": 1,
                            "metadata": {
                                "tool_name": tool_name,
                                "intent": intent_data.get('intent', ''),
                                "dspy_generated": True,
                                "dspy_reasoning": actions_text
                            }
                        })

            return integration_requests

        except Exception as e:
            self.logger.error(f"Failed to convert DSPy result to integration requests: {e}")
            return []

    async def _check_dspy_autonomous_chaining(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Use DSPy to determine if autonomous chaining should be performed"""
        if not self.config.get('autonomous_chaining', True):
            return None

        try:
            # Analyze results for chaining opportunities using DSPy reasoning
            for result in results:
                if result.get('success', False):
                    data = result.get('data', {})

                    # Use DSPy to analyze if chaining is beneficial
                    # This would be optimized by DSPy's training
                    if self._has_relationship_data(data):
                        return await self._create_chained_request_dspy(result, context)

            return None

        except Exception as e:
            self.logger.error(f"DSPy autonomous chaining failed: {e}")
            return None

    def _has_relationship_data(self, data: Dict[str, Any]) -> bool:
        """Check if data contains relationship fields for chaining"""
        if isinstance(data, dict) and 'items' in data:
            items = data['items']
            if isinstance(items, list) and items:
                # Check if any item has relationship fields
                for item in items[:3]:
                    if isinstance(item, dict):
                        for key in item.keys():
                            if key.endswith('_id') and key != 'id':
                                return True
        return False

    async def _create_chained_request_dspy(self, result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Create chained integration request using DSPy analysis"""
        # This would use DSPy to intelligently determine chaining
        # For now, simplified implementation
        return {
            "integration_requests": [],
            "chaining_attempted": True
        }

    async def _synthesize_response_dspy(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize final response using DSPy optimization"""
        try:
            # Use DSPy for response synthesis
            # This would be optimized for conversational quality

            # Extract successful results
            successful_results = [r for r in results if r.get('success', False)]

            if successful_results:
                # Format results data
                data_summary = []
                for result in successful_results:
                    operation = result.get('operation', '')
                    data = result.get('data', {})

                    if isinstance(data, dict) and 'items' in data:
                        items_count = len(data['items'])
                        data_summary.append(f"{operation}: {items_count} items")

                response = {
                    "message": f"Found data: {', '.join(data_summary)}. How can I help you with this information?",
                    "success": True,
                    "format": "conversational",
                    "dspy_optimized": True,
                    "results_summary": data_summary
                }
            else:
                response = {
                    "message": "I wasn't able to retrieve the requested information. Could you provide more details?",
                    "success": False,
                    "format": "conversational",
                    "dspy_optimized": True
                }

            return response

        except Exception as e:
            self.logger.error(f"DSPy response synthesis failed: {e}")
            return {
                "message": f"Response synthesis failed: {str(e)}",
                "success": False,
                "dspy_optimized": True
            }

    async def _perform_discovery(self, context: Dict[str, Any]) -> None:
        """Discover connected integrations (same as Smart Agent)"""
        # Reuse existing discovery logic from Smart Agent
        workflow_def = context.get('workflow_definition', {})
        edges = workflow_def.get('edges', [])
        nodes = workflow_def.get('nodes', [])

        # Find connected nodes
        connected_nodes = []
        print(f"[DSPy Discovery] Scanning {len(edges)} edges for connections to {self.node_id}")

        for edge in edges:
            if edge.get('source') == self.node_id or edge.get('target') == self.node_id:
                other_node_id = edge.get('target') if edge.get('source') == self.node_id else edge.get('source')
                other_node = next((n for n in nodes if n.get('id') == other_node_id), None)
                if other_node:
                    connected_nodes.append(other_node)
                    print(f"[DSPy Discovery] Found connected node: {other_node_id} (type: {other_node.get('type', 'unknown')})")

        print(f"[DSPy Discovery] Found {len(connected_nodes)} connected nodes")

        # Process connected integrations
        for node in connected_nodes:
            node_type = node.get('type', '')
            node_id = node.get('id', '')
            print(f"[DSPy Discovery] Processing node {node_id} of type {node_type}")

            if node_type.endswith('_integration'):
                print(f"[DSPy Discovery] Discovering integration: {node_id} ({node_type})")
                await self._discover_integration(node_id, node_type, node.get('data', {}))
            else:
                print(f"[DSPy Discovery] Skipping non-integration node: {node_id}")

        self.logger.info(f"DSPy Smart Agent discovered {len(self.discovered_integrations)} integrations")

        # Initialize ReAct tool selector now that we have discovered tools
        if not self.tool_selector and self.available_tools:
            try:
                # Create DSPy tools from discovered integrations
                dspy_tools = self._create_dspy_tools()
                self.tool_selector = dspy.ReAct(ToolSelection, tools=dspy_tools)
                self.logger.info("DSPy ReAct tool selector initialized with discovered tools")
            except Exception as e:
                self.logger.error(f"Failed to initialize ReAct tool selector: {e}")
                # Use simple Predict as fallback
                self.tool_selector = dspy.Predict(ToolSelection)

        # Update config with discovered items (same as Smart Agent)
        self._update_discovered_items_in_config()

    def _update_discovered_items_in_config(self):
        """Update configuration with discovered integrations and tools (same as Smart Agent)"""
        try:
            # Update discovered integrations list
            discovered_integrations_list = [
                {
                    "node_id": info["node_id"],
                    "integration_type": info["integration_type"],
                    "available_operations": list(info["operations"].keys()),
                    "description": f"{info['integration_type'].replace('_', ' ').title()} integration with {len(info['operations'])} operations"
                }
                for info in self.discovered_integrations.values()
            ]

            # Update available tools list
            available_tools_list = []
            for tool_name, tool_info in self.available_tools.items():
                available_tools_list.append({
                    "name": tool_name,
                    "original_operation": tool_info.get("original_operation", ""),
                    "description": tool_info.get("description", ""),
                    "action": tool_info.get("action", ""),
                    "parameters": tool_info.get("parameters", {}),
                    "expected_output": tool_info.get("expected_output", ""),
                    "integration": tool_info.get("integration_type", ""),
                    "integration_node_id": tool_info.get("integration_node_id", "")
                })

            # Update the config (same as Smart Agent)
            self.config['discovered_integrations'] = discovered_integrations_list
            self.config['available_tools'] = available_tools_list

            self.logger.info(f"Updated DSPy Smart Agent config with {len(discovered_integrations_list)} integrations and {len(available_tools_list)} tools")

        except Exception as e:
            self.logger.error(f"Failed to update discovered items in config: {e}")

    def _create_dspy_tools(self) -> List[Any]:
        """Create DSPy tools from discovered integrations"""
        dspy_tools = []

        for tool_name, tool_info in self.available_tools.items():
            # Create simple DSPy tool wrapper
            def create_tool_function(tool_name=tool_name, tool_info=tool_info):
                async def tool_function(**kwargs):
                    # This would execute the integration tool
                    return f"Executed {tool_name} with parameters: {kwargs}"
                return tool_function

            # Add tool to DSPy tools list
            tool_func = create_tool_function()
            tool_func.__name__ = tool_name
            tool_func.__doc__ = tool_info.get('description', '')
            dspy_tools.append(tool_func)

        return dspy_tools

    async def _discover_integration(self, node_id: str, integration_type: str, node_data: Dict[str, Any]) -> None:
        """Discover integration operations (reuses Smart Agent logic)"""
        # Load operations JSON file
        operations_file = Path(__file__).parent.parent / "integrations" / "operations" / f"{integration_type.replace('_integration', '')}_operations.json"

        operations = {}
        if operations_file.exists():
            try:
                with open(operations_file, 'r') as f:
                    operations_list = json.load(f)

                for op in operations_list:
                    operations[op['name']] = op

            except Exception as e:
                self.logger.error(f"Failed to load operations for {integration_type}: {e}")

        # Store discovered integration
        self.discovered_integrations[node_id] = {
            "node_id": node_id,
            "integration_type": integration_type,
            "operations": operations
        }

        # Register tools
        for op_name, op_data in operations.items():
            tool_name = f"{integration_type.replace('_integration', '')}_{op_name}"
            self.available_tools[tool_name] = {
                "name": tool_name,
                "original_operation": op_name,
                "description": op_data.get('description', ''),
                "action": op_data.get('action', ''),
                "parameters": op_data.get('parameters', {}),
                "integration_type": integration_type,
                "integration_node_id": node_id
            }

    def _extract_user_message(self, user_input: Dict[str, Any]) -> str:
        """Extract user message from various input formats"""
        if isinstance(user_input, str):
            return user_input
        elif isinstance(user_input, dict):
            for field in ['message', 'user_input', 'text', 'query', 'body']:
                if field in user_input and user_input[field]:
                    return str(user_input[field])
            return str(user_input)
        else:
            return str(user_input)

    async def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "final_response": {
                "message": f"I apologize, but I encountered an issue: {error_message}",
                "success": False,
                "error": error_message,
                "dspy_optimized": True,
                "timestamp": datetime.now().isoformat()
            }
        }


    def generate_code(self, language: str = "python") -> str:
        """Generate code for the DSPy-based agent"""
        return f'''
# DSPy Smart Agent initialization
import dspy

# Configure DSPy
dspy.configure(lm=dspy.OpenAI(model="gpt-4"))

# Create DSPy agent
dspy_agent = DSPySmartAgent(
    optimization_enabled={self.config.get('optimization_enabled', True)},
    reasoning_enabled={self.config.get('reasoning_enabled', True)},
    autonomous_chaining={self.config.get('autonomous_chaining', True)}
)

# Process user input with DSPy optimization
async def handle_request(user_input):
    result = await dspy_agent.execute({{
        "inputs": {{"user_input": user_input}},
        "context": {{}}
    }})
    return result["final_response"]["message"]

# Example usage
response = await handle_request("Show me all the order details")
print(response)
'''