"""
LLM Integration Nodes
=====================
Large Language Model integration for intent processing and text generation.
"""

from typing import Dict, Any, List
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig



class LLMIntentProcessorNode(BaseNode):
    """LLM-powered intent detection and processing node"""
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        print(f"[LLMIntentProcessorNode] INIT - Node created with id: {node_id}")
        print(f"[LLMIntentProcessorNode] INIT - Config: {config}")
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="llm_intent_processor",
            name="LLM Intent Processor",
            category=NodeCategory.AGENT_CORE,
            description="Process user input using LLM to extract intent and parameters",
            icon="🧠",
            inputs=[
                NodePort(
                    id="user_input",
                    name="User Input",
                    type="string",
                    required=True,
                    description="Raw user input text"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    required=False,
                    description="Optional conversation context"
                )
            ],
            outputs=[
                NodePort(
                    id="intent",
                    name="Intent",
                    type="string",
                    description="Detected intent/action"
                ),
                NodePort(
                    id="parameters",
                    name="Parameters",
                    type="object",
                    description="Extracted parameters"
                ),
                NodePort(
                    id="confidence",
                    name="Confidence",
                    type="number",
                    description="Confidence score (0-1)"
                ),
                NodePort(
                    id="response",
                    name="Response",
                    type="string",
                    description="Generated conversational response"
                ),
                NodePort(
                    id="fallback",
                    name="Fallback",
                    type="any",
                    description="Triggers when confidence is too low"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "llm_provider": {
                            "type": "string",
                            "title": "LLM Provider",
                            "enum": ["openai", "anthropic", "azure_openai", "google", "local"],
                            "default": "openai",
                            "description": "Choose the LLM provider"
                        },
                        "model": {
                            "type": "string",
                            "title": "Model",
                            "default": "gpt-3.5-turbo",
                            "description": "Model to use (provider-specific)"
                        },
                        "temperature": {
                            "type": "number",
                            "title": "Temperature",
                            "minimum": 0,
                            "maximum": 2,
                            "default": 0.1,
                            "description": "Randomness in responses (0 = deterministic)"
                        },
                        "confidence_threshold": {
                            "type": "number",
                            "title": "Confidence Threshold",
                            "minimum": 0,
                            "maximum": 1,
                            "default": 0.7,
                            "description": "Minimum confidence to proceed (0-1)"
                        },
                        "available_tools": {
                            "type": "array",
                            "title": "Available Tools",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "description": {"type": "string"},
                                    "parameters": {"type": "object"}
                                }
                            },
                            "description": "List of tools the agent can use"
                        },
                        "intent_aliases": {
                            "type": "object",
                            "title": "Intent Aliases",
                            "description": "Map of user phrases to tool names",
                            "additionalProperties": {"type": "string"}
                        },
                        "system_prompt": {
                            "type": "string",
                            "title": "System Prompt",
                            "format": "textarea",
                            "description": "Custom system prompt for intent detection"
                        },
                        "enable_fallback_patterns": {
                            "type": "boolean",
                            "title": "Enable Fallback Patterns",
                            "default": True,
                            "description": "Use regex patterns when LLM confidence is low"
                        }
                    },
                    "required": ["llm_provider", "model", "available_tools"]
                },
                defaults={
                    "llm_provider": "openai",
                    "model": "gpt-3.5-turbo",
                    "temperature": 0.1,
                    "confidence_threshold": 0.7,
                    "available_tools": [],
                    "intent_aliases": {},
                    "enable_fallback_patterns": True
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute LLM intent detection on user input"""
        print(f"[LLMIntentProcessor] ===== EXECUTE CALLED =====")
        print(f"[LLMIntentProcessor] Context keys: {list(context.keys())}")
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        user_input = inputs.get('user_input', '')
        conversation_context = inputs.get('context', {})
        
        # Check if this is a success response - but still process through LLM for conversational formatting
        is_success_response = self._is_success_response(user_input)
        if is_success_response:
            print(f"[LLMIntentProcessor] Success response detected, will format conversationally for node: {self.node_id}")
        
        # CRITICAL FIX: Extract user message from multiple possible sources
        trigger_data = context.get('trigger_data', {})
        workflow_state = context.get('workflow_state')
        
        # Get actual user message from various sources
        actual_user_message = None
        operation_result = None
        
        # If this is a success response, extract both user message and operation result
        if is_success_response and isinstance(user_input, dict):
            operation_result = user_input
            print(f"[LLMIntentProcessor] Extracted operation result: {list(operation_result.keys())}")
        
        # CRITICAL: Detect if user_input contains routing data (dict with route/intent keys)
        is_routing_data = False
        if isinstance(user_input, str) and (user_input.startswith("{'") and ('route' in user_input or 'intent' in user_input)):
            is_routing_data = True
            print(f"[LLMIntentProcessor] Detected routing data string in user_input, looking for original message")
        elif isinstance(user_input, dict) and ('route' in user_input or 'intent' in user_input or 'routed' in user_input):
            is_routing_data = True
            print(f"[LLMIntentProcessor] Detected routing dict in user_input, looking for original message")
        
        # 1. Always prioritize trigger_data (HTTP endpoint) - this is the most reliable source
        if trigger_data and 'user_input' in trigger_data and trigger_data['user_input'] not in ['', '...']:
            actual_user_message = trigger_data['user_input']
            print(f"[LLMIntentProcessor] Using user input from trigger_data: '{actual_user_message}'")
            
        # 2. Try from inputs only if not routing data and no trigger_data
        elif user_input and user_input not in ['', '...'] and not is_routing_data:
            actual_user_message = user_input
            print(f"[LLMIntentProcessor] Using user input from inputs: '{actual_user_message}'")
            
        # 3. Try from trigger_data message field
        elif not actual_user_message and trigger_data and 'message' in trigger_data:
            actual_user_message = trigger_data['message']
            
        # 4. Try from context
        elif not actual_user_message and conversation_context and 'user_message' in conversation_context:
            actual_user_message = conversation_context['user_message']
            
        # 5. Try from workflow state variables - look for original user input
        elif not actual_user_message and workflow_state and hasattr(workflow_state, 'variables'):
            variables = workflow_state.variables
            # First try original/initial message fields
            for key in ['_original_user_input', '_initial_message', 'original_message']:
                if key in variables and variables[key] and variables[key] not in ['', '...']:
                    actual_user_message = variables[key]
                    break
            # Then try regular message fields
            if not actual_user_message:
                for key in ['user_input', 'message', 'user_message', 'current_message']:
                    if key in variables and variables[key] and variables[key] not in ['', '...']:
                        # Skip if this looks like routing data
                        if isinstance(variables[key], str) and not (variables[key].startswith("{'") and 'route' in variables[key]):
                            actual_user_message = variables[key]
                            break
        
        print(f"[LLMIntentProcessor] Extracted user message: '{actual_user_message}'")
        print(f"[LLMIntentProcessor] From source - user_input: '{user_input}', trigger_data keys: {list(trigger_data.keys()) if trigger_data else []}")
        
        if not actual_user_message or actual_user_message in ['', '...']:
            print(f"[LLMIntentProcessor] ERROR: No actual user message found!")
            return {
                "route": "fallback", 
                "intent": "unknown",
                "parameters": {},
                "confidence": 0.0,
                "error": f"No user input provided - user_input: '{user_input}', trigger_data: {bool(trigger_data)}"
            }
        
        # Get conversation history from various sources
        conversation_history = []
        
        # Try from context first
        if conversation_context and 'conversation_history' in conversation_context:
            conversation_history = conversation_context['conversation_history']
        # Try from workflow state
        elif workflow_state and hasattr(workflow_state, 'variables') and 'conversation_history' in workflow_state.variables:
            conversation_history = workflow_state.variables['conversation_history']
        # Try from trigger_data
        elif trigger_data and 'conversation_history' in trigger_data:
            conversation_history = trigger_data['conversation_history']
            
        print(f"[LLMIntentProcessor] Found conversation history with {len(conversation_history) if conversation_history else 0} messages")
        
        self.logger.debug(f"Processing user input of type: {type(actual_user_message).__name__}")
        
        # Use actual_user_message instead of user_input from here on
        user_input = actual_user_message
        
        # Store original input for response generation
        original_user_input = user_input
        
        # Extract user input from dict if needed
        if isinstance(user_input, dict):
            # Try to get user_input from the dict
            user_input = user_input.get('user_input', user_input.get('body', user_input.get('message', '')))
            # If still a dict, convert to string
            if isinstance(user_input, dict):
                user_input = str(user_input)
        
        # Get configuration - check multiple sources
        # First check self.config (from node initialization)
        config = self.config or {}
        
        # Also check if config is in context
        if not config and 'config' in context:
            config = context.get('config', {})
            # DEBUG: print(f"[LLMIntentProcessor] Using config from context: {list(config.keys())}")
        
        # Also check workflow_state for node configs
        if not config and 'workflow_state' in context:
            workflow_state = context.get('workflow_state')
            if hasattr(workflow_state, 'nodes') and hasattr(workflow_state, 'workflow'):
                # Try to find our node config in the workflow
                for node in workflow_state.workflow.get('nodes', []):
                    if node.get('id') == self.node_id:
                        config = node.get('data', {}).get('config', {})
                        print(f"[LLMIntentProcessor] Found config in workflow state")
                        break
        
        # Only log essential info
        self.logger.debug(f"Config loaded with {len(config.get('available_tools', []))} available tools")
        
        llm_provider = config.get('llm_provider', 'openai')
        model = config.get('model', 'gpt-3.5-turbo')
        temperature = config.get('temperature', 0.1)
        threshold = config.get('confidence_threshold', 0.7)
        available_tools = config.get('available_tools', [])
        intent_aliases = config.get('intent_aliases', {})
        system_prompt = config.get('system_prompt', '')
        
        # Ensure user_input is a string before checking aliases
        if isinstance(user_input, dict):
            user_input = user_input.get('user_input', user_input.get('body', user_input.get('message', str(user_input))))
        
        # Check if user input matches any intent aliases  
        user_input_lower = str(user_input).lower().strip()
        for alias, intent in intent_aliases.items():
            if alias.lower() in user_input_lower:
                return {
                    "route": "intent",
                    "intent": intent,
                    "parameters": {},
                    "confidence": 0.95,
                    "reasoning": f"Matched alias '{alias}'"
                }
        
        # Get LLM registry
        try:
            print(f"[LLMIntentProcessor] Getting LLM registry...")
            from core.llm_providers import llm_registry
            
            # Check if provider is configured
            provider_config = llm_registry.get_provider(llm_provider)
            print(f"[LLMIntentProcessor] Provider config found: {provider_config is not None}")
            print(f"[LLMIntentProcessor] Provider enabled: {provider_config.enabled if provider_config else False}")
            
            if not provider_config or not provider_config.enabled:
                # LLM provider not configured
                print(f"[LLMIntentProcessor] LLM provider {llm_provider} not configured or enabled")
                return {
                    "route": "intent", 
                    "intent": "conversation",
                    "tool_name": "conversation",
                    "parameters": {
                        "intent": "general",
                        "message": user_input
                    },
                    "confidence": 0.5,
                    "reasoning": f"LLM provider {llm_provider} not configured - routing to conversation"
                }
            
            # Build system prompt - ALWAYS include available_tools
            if not system_prompt:
                tool_descriptions = '\\n'.join([f"- {tool['name']}: {tool['description']}" 
                                              for tool in available_tools])
                system_prompt = f"""You are an intent classifier for an agent that can perform these actions:
{tool_descriptions}

Extract the intent and parameters from user input. Return JSON in this format:
{{
    "intent": "tool_name",
    "parameters": {{}},
    "confidence": 0.0-1.0,
    "reasoning": "explanation"
}}

If unsure, set confidence below {threshold}."""
            
            # CRITICAL FIX: Always append available_tools information to system prompt
            if available_tools:
                import json
                tools_info = "\\n\\nAvailable tools with exact parameter specifications:\\n"
                for tool in available_tools:
                    tools_info += f"\\n{tool['name']}:"
                    tools_info += f"\\n  Description: {tool['description']}"
                    if 'parameters' in tool:
                        tools_info += f"\\n  Parameters: {json.dumps(tool['parameters'], indent=4)}"
                
                tools_info += "\\n\\nCRITICAL: You MUST use the exact parameter names specified above. Never create your own parameter names like 'page_name', 'name', etc. Always use the exact names from the parameters specification."
                
                system_prompt += tools_info
            
            # Check if this is response generation mode (based on system prompt)
            is_response_generation = ("Generate natural, conversational responses" in system_prompt or 
                                   "Respond directly with the conversational message" in system_prompt or
                                   "Generate natural, intelligent responses" in system_prompt or
                                   self.node_id in ['conversational_formatter', 'knowledge_synthesizer', 'conversation_llm'])
            
            print(f"[LLMIntentProcessor] Node {self.node_id}: is_response_generation = {is_response_generation}")
            
            # Debug info - only enable when debugging
            # print(f"[LLMIntentProcessor] DEBUG - is_response_generation: {is_response_generation}")
            # print(f"[LLMIntentProcessor] DEBUG - user_input type: {type(user_input)}")
            # print(f"[LLMIntentProcessor] DEBUG - user_input is dict: {isinstance(user_input, dict)}")
            # print(f"[LLMIntentProcessor] DEBUG - conversation_context type: {type(conversation_context)}")
            
            # Prepare user input for LLM with conversation history
            # For response generation, use original input; for intent detection, use processed string
            input_for_processing = original_user_input if is_response_generation else user_input
            
            # Format conversation history for LLM context
            conversation_context_text = ""
            if conversation_history and len(conversation_history) > 0:
                print(f"[LLMIntentProcessor] Including {len(conversation_history)} previous messages in context")
                conversation_context_text = "Previous conversation:\n"
                for msg in conversation_history[-5:]:  # Include last 5 messages
                    if isinstance(msg, dict):
                        user_msg = msg.get('user', '')
                        agent_msg = msg.get('agent', '')
                        if user_msg:
                            conversation_context_text += f"User: {user_msg}\n"
                        if agent_msg:
                            conversation_context_text += f"Assistant: {agent_msg}\n"
                conversation_context_text += "\nCurrent message:\n"
            else:
                print(f"[LLMIntentProcessor] No conversation history available")
            
            if isinstance(input_for_processing, dict):
                # For response generation, format the data more clearly
                if is_response_generation:
                    print(f"[LLMIntentProcessor] RESPONSE GENERATION MODE - Input type: {type(input_for_processing)}")
                    print(f"[LLMIntentProcessor] RESPONSE GENERATION MODE - Input keys: {list(input_for_processing.keys()) if isinstance(input_for_processing, dict) else 'not dict'}")
                    print(f"[LLMIntentProcessor] RESPONSE GENERATION MODE - Context keys: {list(conversation_context.keys()) if isinstance(conversation_context, dict) else 'not dict'}")
                    
                    # Get original user request from conversation context
                    original_request = conversation_context.get('original_message', '') if isinstance(conversation_context, dict) else ''
                    print(f"[LLMIntentProcessor] Original user request: {original_request}")
                    
                    # Extract key information for response generation
                    user_message = ""
                    
                    # Look for nested success structure first
                    if isinstance(input_for_processing, dict):
                        print(f"[LLMIntentProcessor] Processing dict input_for_processing with keys: {list(input_for_processing.keys())}")
                        
                        # First check for wrapped error context with successful result (generic for any integration)
                        if 'raw' in input_for_processing and isinstance(input_for_processing['raw'], dict):
                            raw_data = input_for_processing['raw']
                            if 'result' in raw_data and isinstance(raw_data['result'], dict):
                                result = raw_data['result']
                                if result.get('success'):
                                    operation = result.get('operation', 'unknown')
                                    print(f"[LLMIntentProcessor] Found successful {operation} operation in raw data")
                                    # Use this as success_data for processing below
                                    success_data = {'result': result}
                                    input_for_processing['success'] = success_data
                        
                        # Check for success result structure from any tool/integration operations
                        if 'success' in input_for_processing and isinstance(input_for_processing['success'], dict):
                            success_data = input_for_processing['success']
                            print(f"[LLMIntentProcessor] Found success data with keys: {list(success_data.keys())}")
                            print(f"[LLMIntentProcessor] Success data content: {success_data}")
                            
                            if 'result' in success_data:
                                result_data = success_data['result']
                                operation = result_data.get('operation', 'create_page')
                                success = result_data.get('success', True)
                                
                                print(f"[LLMIntentProcessor] Operation: {operation}, Success: {success}")
                                
                                # Generic handling for ANY successful tool/integration execution
                                if success:
                                    # Build a generic success message that works for any integration
                                    # Extract any available details from the result
                                    details = []
                                    
                                    # Common fields to look for in any integration response
                                    if 'id' in result_data or 'page_id' in result_data:
                                        item_id = result_data.get('id', result_data.get('page_id', ''))
                                        if item_id:
                                            details.append(f"ID: {item_id[:8]}...")
                                    
                                    if 'url' in result_data:
                                        details.append("URL created")
                                    
                                    if 'total_results' in result_data:
                                        details.append(f"{result_data['total_results']} results found")
                                    
                                    if 'results' in result_data and isinstance(result_data['results'], list):
                                        details.append(f"{len(result_data['results'])} items")
                                    
                                    # Try to extract title/name from various possible locations
                                    title = None
                                    # Check page_data properties (common in content management integrations)
                                    if 'page_data' in result_data:
                                        page_data = result_data['page_data']
                                        if 'properties' in page_data:
                                            # Try common property names
                                            for prop_name in ['Name', 'Title', 'name', 'title']:
                                                if prop_name in page_data['properties']:
                                                    prop = page_data['properties'][prop_name]
                                                    if 'title' in prop and isinstance(prop['title'], list) and len(prop['title']) > 0:
                                                        title = prop['title'][0].get('plain_text', '')
                                                        break
                                    
                                    # Check direct title field
                                    if not title:
                                        title = result_data.get('title', result_data.get('name', ''))
                                    
                                    if title:
                                        details.insert(0, f"'{title}'")
                                    
                                    details_str = ", ".join(details) if details else ""
                                    
                                    # Create a generic but informative prompt
                                    user_message = f"SYSTEM: A tool/integration has successfully completed an operation. Operation type: {operation}. {details_str}. The user's request was: '{original_request}'. Generate a brief, conversational response that confirms the operation was completed successfully. Be specific about what was done based on the user's request. IMPORTANT: Do NOT provide manual instructions or steps - the operation has already been completed via API."
                                    
                                    print(f"[LLMIntentProcessor] Successful {operation} - Details: {details_str}")
                                else:
                                    # Handle failed operations
                                    error_msg = result_data.get('error', result_data.get('message', 'Unknown error'))
                                    error_code = result_data.get('error_code', result_data.get('status_code', ''))
                                    
                                    # Extract additional error context if available
                                    error_details = []
                                    if error_code:
                                        error_details.append(f"Error code: {error_code}")
                                    
                                    if 'hint' in result_data:
                                        error_details.append(f"Hint: {result_data['hint']}")
                                    
                                    if 'suggestion' in result_data:
                                        error_details.append(f"Suggestion: {result_data['suggestion']}")
                                    
                                    error_context = ". ".join(error_details) if error_details else ""
                                    
                                    user_message = f"SYSTEM: A tool/integration operation failed. Operation type: {operation}. Error: {error_msg}. {error_context}. The user's request was: '{original_request}'. Generate a helpful, conversational response that: 1) Acknowledges the operation couldn't be completed, 2) Explains the error in simple terms, 3) Suggests what the user can do next or offers to try a different approach. Be empathetic and solution-oriented."
                                    
                                    print(f"[LLMIntentProcessor] Failed {operation} - Error: {error_msg}")
                            else:
                                user_message = f"The user said: '{original_request}' and an operation completed. Generate an appropriate friendly response acknowledging their request."
                        else:
                            # Try to extract from other patterns - check for direct tool/integration result
                            if 'result' in input_for_processing and isinstance(input_for_processing['result'], dict):
                                result = input_for_processing['result']
                                if result.get('success'):
                                    operation = result.get('operation', 'unknown')
                                    # Build generic success message
                                    details = []
                                    if 'id' in result or 'page_id' in result:
                                        item_id = result.get('id', result.get('page_id', ''))
                                        if item_id:
                                            details.append(f"ID: {item_id[:8]}...")
                                    
                                    # Try to extract name/title from request
                                    import re
                                    match = re.search(r'"([^"]+)"', original_request)
                                    if match:
                                        item_name = match.group(1)
                                        details.insert(0, f"'{item_name}'")
                                    
                                    details_str = ", ".join(details) if details else ""
                                    user_message = f"SYSTEM: Tool/integration successfully completed. Operation: {operation}. {details_str}. User request: '{original_request}'. Generate a conversational response confirming the operation was completed. Do NOT provide manual instructions."
                                else:
                                    user_message = f"The user said: '{original_request}' and an operation was completed. Generate a friendly response acknowledging their request."
                            else:
                                user_message = f"The user said: '{original_request}' and an operation was completed. Generate a friendly response acknowledging their request."
                    
                    # Fallback if no message was generated
                    if not user_message:
                        user_message = f"The user said: '{original_request}'. Generate a friendly response acknowledging their request."
                else:
                    # For intent detection, include conversation context + current message
                    user_message = f"{conversation_context_text}User: {user_input}"
            else:
                if is_response_generation:
                    # Fallback for response generation with non-dict input
                    original_request = conversation_context.get('original_message', '') if isinstance(conversation_context, dict) else ''
                    user_message = f"{conversation_context_text}User: {original_request or user_input}\n\nGenerate a friendly, conversational response to continue the conversation."
                else:
                    # For intent detection, include conversation context + current message
                    user_message = f"{conversation_context_text}User: {user_input}"
            
            print(f"[LLMIntentProcessor] Prepared user message: {user_message[:200] if len(user_message) > 200 else user_message}...")
            
            # Call LLM
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
            
            # Try to use actual LLM first
            try:
                # Use OpenAI directly
                print(f"[LLMIntentProcessor] Attempting to use OpenAI...")
                
                # Get OpenAI API key from llm config
                openai_api_key = None
                if hasattr(llm_registry, 'providers'):
                    for provider, config in llm_registry.providers.items():
                        if provider.value == 'openai' and config.enabled and config.api_key:
                            openai_api_key = config.api_key
                            break
                
                if openai_api_key:
                    print(f"[LLMIntentProcessor] Found OpenAI API key, making request...")
                    import aiohttp
                    import json
                    
                    headers = {
                        "Authorization": f"Bearer {openai_api_key}",
                        "Content-Type": "application/json"
                    }
                    
                    # Use the same is_response_generation flag from above
                    
                    payload = {
                        "model": model,
                        "messages": messages,
                        "temperature": temperature
                    }
                    
                    # Only use JSON format if the system prompt explicitly asks for JSON
                    # This prevents OpenAI API errors when JSON isn't mentioned in the prompt
                    if not is_response_generation and "json" in system_prompt.lower():
                        payload["response_format"] = {"type": "json_object"}
                    
                    # Set a timeout to prevent hanging
                    timeout = aiohttp.ClientTimeout(total=30)
                    async with aiohttp.ClientSession(timeout=timeout) as session:
                        async with session.post(
                            "https://api.openai.com/v1/chat/completions",
                            headers=headers,
                            json=payload
                        ) as response:
                            if response.status == 200:
                                data = await response.json()
                                raw_response = data['choices'][0]['message']['content']
                                
                                print(f"[LLMIntentProcessor] Raw LLM response: {raw_response}")
                                
                                # Use the same is_response_generation flag from above
                                e
                                if is_response_generation:
                                    # For response generation, return the text directly
                                    result = {
                                        "response": raw_response.strip(),
                                        "success": True,
                                        "confidence": 0.95,
                                        "mode": "response_generation"
                                    }
                                    
                                    # Set output ports for workflow
                                    self.outputs['response'] = raw_response.strip()
                                    self.outputs['intent'] = result
                                    self.outputs['confidence'] = 0.95
                                    
                                    print(f"[LLMIntentProcessor] Response generation mode - returning: {result}")
                                    return result
                                else:
                                    # For intent detection, parse as JSON
                                    try:
                                        result = json.loads(raw_response)
                                    except json.JSONDecodeError:
                                        # If not valid JSON, treat as response text
                                        result = {
                                            "response": raw_response.strip(),
                                            "confidence": 0.8,
                                            "intent": "conversation"
                                        }
                                    
                                    # Add route field if not present
                                    if 'route' not in result:
                                        result['route'] = 'intent' if result.get('confidence', 0) >= threshold else 'fallback'
                                    
                                    # Ensure we have the tool_name field
                                    if 'tool_name' in result and 'intent' not in result:
                                        result['intent'] = result['tool_name']
                                    
                                    # Set output ports for workflow
                                    self.outputs['intent'] = result
                                    self.outputs['parameters'] = result.get('parameters', {})
                                    self.outputs['confidence'] = result.get('confidence', 0)
                                    
                                    print(f"[LLMIntentProcessor] Intent detection mode - returning: {result}")
                                    return result
                            else:
                                error_text = await response.text()
                                print(f"[LLMIntentProcessor] OpenAI API error: {response.status} - {error_text}")
                else:
                    print(f"[LLMIntentProcessor] No OpenAI API key found")
                    
            except Exception as llm_error:
                print(f"[LLMIntentProcessor] LLM call failed: {llm_error}, falling back to pattern matching")
                import traceback
                traceback.print_exc()
            
            # If LLM fails, return a fallback response
            print(f"[LLMIntentProcessor] LLM unavailable, returning fallback response")
            
            # For conversational fallback, we can at least try to be helpful
            fallback_response = {
                "route": "intent",
                "intent": "conversation",
                "tool_name": "conversation",
                "parameters": {
                    "intent": "general",
                    "message": user_input
                },
                "confidence": 0.5,
                "reasoning": "LLM unavailable - routing to conversation handler for general response"
            }
            
            # Set output ports for workflow
            self.outputs['intent'] = fallback_response
            self.outputs['parameters'] = fallback_response.get('parameters', {})
            self.outputs['confidence'] = fallback_response.get('confidence', 0)
            
            print(f"[LLMIntentProcessor] Returning fallback: {fallback_response}")
            return fallback_response
            
        except Exception as e:
            print(f"[LLMIntentProcessor] ERROR in execute: {e}")
            import traceback
            traceback.print_exc()
            return {
                "route": "fallback",
                "intent": "error",
                "parameters": {},
                "confidence": 0.0,
                "error": str(e)
            }
    
    def _is_success_response(self, user_input: Any) -> bool:
        """Check if the input is actually a success response, not a user message"""
        if isinstance(user_input, dict):
            # Check for success response indicators from ErrorContextNode
            if user_input.get('success_type') or user_input.get('operation_successful'):
                return True
            
            # Check for enriched response structure
            if 'original_response' in user_input and 'context' in user_input:
                return True
                
            # Check for standard success response
            if user_input.get('success') is True and 'response' in user_input:
                return True
        
        elif isinstance(user_input, str):
            # Check for stringified success response 
            if '"success": true' in user_input and '"operation"' in user_input:
                return True
        
        return False
    
    def _handle_success_bypass(self, success_response: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle success response - DEPRECATED: Now all responses go through LLM for conversational formatting"""
        # This function is kept for compatibility but should not be called anymore
        print(f"[LLMIntentProcessor] WARNING: _handle_success_bypass called for {self.node_id} - this should not happen anymore")
        return success_response
    
    def generate_code(self, language: str = "python") -> str:
        config = self.config
        provider = config.get('llm_provider', 'openai')
        model = config.get('model', 'gpt-3.5-turbo')
        temperature = config.get('temperature', 0.1)
        threshold = config.get('confidence_threshold', 0.7)
        tools = config.get('available_tools', [])
        aliases = config.get('intent_aliases', {})
        system_prompt = config.get('system_prompt', '')
        enable_fallback = config.get('enable_fallback_patterns', True)
        
        return f'''
async def {self.node_id.replace('-', '_')}(user_input, context=None):
    """Process user input to extract intent and parameters using LLM"""
    import re
    import json
    
    # Available tools
    available_tools = {json.dumps(tools, indent=4)}
    
    # Intent aliases for fallback
    intent_aliases = {json.dumps(aliases, indent=4)}
    
    # System prompt for intent detection
    system_prompt = """{system_prompt or f'''
You are an intent classifier for an agent that can perform these actions:
{chr(10).join(f"- {tool['name']}: {tool['description']}" for tool in tools)}

Extract the intent and parameters from user input. Return JSON in this format:
{{
    "intent": "tool_name",
    "parameters": {{}},
    "confidence": 0.0-1.0,
    "reasoning": "explanation"
}}

If unsure, set confidence below 0.7.
'''}"""
    
    try:
        # LLM Processing
        if '{provider}' == 'openai':
            import openai
            client = openai.OpenAI()
            
            response = client.chat.completions.create(
                model='{model}',
                temperature={temperature},
                messages=[
                    {{"role": "system", "content": system_prompt}},
                    {{"role": "user", "content": user_input}}
                ]
            )
            
            result_text = response.choices[0].message.content.strip()
            
        elif '{provider}' == 'anthropic':
            import anthropic
            client = anthropic.Anthropic()
            
            response = client.messages.create(
                model='{model}',
                max_tokens=1000,
                temperature={temperature},
                messages=[
                    {{"role": "user", "content": f"{{system_prompt}}\\n\\nUser input: {{user_input}}"}}
                ]
            )
            
            result_text = response.content[0].text.strip()
            
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
        
        # Parse LLM response
        try:
            # Extract JSON from response
            if '```json' in result_text:
                json_start = result_text.find('```json') + 7
                json_end = result_text.find('```', json_start)
                result_text = result_text[json_start:json_end].strip()
            elif '{{' in result_text:
                json_start = result_text.find('{{')
                json_end = result_text.rfind('}}') + 2
                result_text = result_text[json_start:json_end]
            
            llm_result = json.loads(result_text)
            intent = llm_result.get('intent', '')
            parameters = llm_result.get('parameters', {{}})
            confidence = llm_result.get('confidence', 0.0)
            
        except (json.JSONDecodeError, KeyError):
            confidence = 0.0
            intent = ''
            parameters = {{}}
        
        # Fallback to pattern matching if confidence is low
        if confidence < {threshold} and {str(enable_fallback).lower()}:
            user_input_lower = str(user_input).lower()
            
            # Check intent aliases
            for phrase, tool_name in intent_aliases.items():
                if phrase.lower() in user_input_lower:
                    intent = tool_name
                    confidence = 0.8
                    break
            
            # Extract common parameters
            if intent:
                # Simple parameter extraction patterns
                parameters = {{}}
                
                # Extract ID patterns
                id_match = re.search(r'(?:id|#)\\s*:?\\s*(\\w+)', user_input_lower)
                if id_match:
                    parameters['id'] = id_match.group(1)
                
                # Extract numbers
                number_matches = re.findall(r'\\b\\d+\\b', user_input)
                if number_matches:
                    parameters['number'] = int(number_matches[0])
        
        # Route based on confidence
        if confidence >= {threshold}:
            return {{
                'route': 'intent',
                'intent': intent,
                'parameters': parameters,
                'confidence': confidence
            }}
        else:
            return {{
                'route': 'fallback',
                'original_input': user_input,
                'confidence': confidence,
                'reason': 'Low confidence intent detection'
            }}
            
    except Exception as e:
        return {{
            'route': 'fallback',
            'original_input': user_input,
            'confidence': 0.0,
            'error': str(e)
        }}
'''

