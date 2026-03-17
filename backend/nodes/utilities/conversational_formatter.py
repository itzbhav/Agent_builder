"""
Conversational Formatter Node
=============================
Formats all responses in a natural, conversational style based on context.
"""

from typing import Dict, Any, List, Optional
import json
import random
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ConversationalFormatterNode(BaseNode):
    """Formats responses conversationally based on context and result type"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="conversational_formatter",
            name="Conversational Formatter",
            category=NodeCategory.UTILITY,
            description="Formats all responses in a natural, conversational style",
            icon="▶️",
            inputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="any",
                    required=True,
                    description="The operation result (success or error)"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    required=True,
                    description="Conversation context from ConversationContext node"
                ),
                NodePort(
                    id="operation_type",
                    name="Operation Type",
                    type="string",
                    required=False,
                    description="Type of operation performed"
                )
            ],
            outputs=[
                NodePort(
                    id="formatted_response",
                    name="Formatted Response",
                    type="object",
                    description="Conversationally formatted response"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "personality": {
                            "type": "string",
                            "title": "Agent Personality",
                            "enum": ["friendly", "professional", "casual", "technical", "empathetic"],
                            "default": "friendly",
                            "description": "The conversational style of the agent"
                        },
                        "response_templates": {
                            "type": "object",
                            "title": "Response Templates",
                            "description": "Templates for different response types",
                            "properties": {
                                "success_variations": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "default": [
                                        "Great! I've successfully {action} for you.",
                                        "All done! I've {action} as requested.",
                                        "Perfect! Your {target} has been {action}.",
                                        "Success! I've completed the {action} operation."
                                    ]
                                },
                                "error_variations": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "default": [
                                        "I ran into a small issue while trying to {action}: {error}",
                                        "Hmm, I couldn't {action} because: {error}",
                                        "I'm having trouble with that request: {error}",
                                        "Something went wrong while attempting to {action}: {error}"
                                    ]
                                },
                                "greeting_variations": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "default": [
                                        "Hello! How can I help you today?",
                                        "Hi there! What can I do for you?",
                                        "Hey! I'm here to help. What do you need?",
                                        "Welcome! How may I assist you?"
                                    ]
                                }
                            }
                        },
                        "use_context_awareness": {
                            "type": "boolean",
                            "title": "Context Awareness",
                            "default": True,
                            "description": "Use conversation context to personalize responses"
                        },
                        "include_suggestions": {
                            "type": "boolean",
                            "title": "Include Suggestions",
                            "default": True,
                            "description": "Add helpful suggestions based on context"
                        },
                        "adapt_to_sentiment": {
                            "type": "boolean",
                            "title": "Adapt to User Sentiment",
                            "default": True,
                            "description": "Adjust tone based on detected user sentiment"
                        },
                        "use_dynamic_generation": {
                            "type": "boolean",
                            "title": "Dynamic Generation",
                            "default": True,
                            "description": "Use LLM for complex response generation"
                        },
                        "llm_provider": {
                            "type": "string",
                            "title": "LLM Provider",
                            "default": "openai",
                            "description": "LLM provider for response generation"
                        },
                        "llm_model": {
                            "type": "string",
                            "title": "LLM Model",
                            "default": "gpt-4o",
                            "description": "LLM model for response generation"
                        },
                        "llm_temperature": {
                            "type": "number",
                            "title": "LLM Temperature",
                            "default": 0.7,
                            "minimum": 0.0,
                            "maximum": 2.0,
                            "description": "Temperature for LLM response generation"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Format response conversationally using LLM"""
        # Store context for use in other methods
        self.context = context
        
        inputs = context.get('inputs', {})
        result = inputs.get('result', {})
        conversation_context = inputs.get('context', {})
        operation_type = inputs.get('operation_type', self._infer_operation_type(result))
        
        print(f"[ConversationalFormatter] Raw inputs: {inputs}")
        print(f"[ConversationalFormatter] Raw result input: {result}")
        print(f"[ConversationalFormatter] Operation type: {operation_type}")
        
        # Get workflow state for additional context
        workflow_state = context.get('workflow_state')
        
        # Determine if this is a success or error
        is_success = self._determine_success(result)
        
        # Get personality configuration
        personality = self.config.get('personality', 'friendly')
        
        # Extract relevant context information
        user_message = conversation_context.get('original_message', '')
        sentiment = conversation_context.get('sentiment', {})
        entities = conversation_context.get('entities', {})
        characteristics = conversation_context.get('characteristics', {})
        preferences = conversation_context.get('user_preferences', {})
        
        # Use LLM for response generation if enabled
        use_llm = self.config.get('use_dynamic_generation', True)
        response_text = ""
        
        if use_llm:
            response_text = await self._generate_llm_response(
                result, operation_type, user_message, personality, conversation_context, is_success
            )
        
        # Fallback to template-based generation if LLM fails or is disabled
        if not response_text:
            if is_success:
                response_text = self._generate_success_response(
                    result, operation_type, user_message, personality, conversation_context
                )
            else:
                response_text = self._generate_error_response(
                    result, operation_type, user_message, personality, conversation_context
                )
        
        # Add contextual enhancements
        if self.config.get('use_context_awareness', True):
            response_text = self._enhance_with_context(response_text, conversation_context)
        
        # Add suggestions if configured
        suggestions = []
        if self.config.get('include_suggestions', True):
            suggestions = self._generate_suggestions(result, operation_type, conversation_context)
        
        # Adapt tone based on sentiment if configured
        if self.config.get('adapt_to_sentiment', True) and sentiment:
            response_text = self._adapt_to_sentiment(response_text, sentiment, personality)
        
        # Create formatted response
        formatted_response = {
            'response': response_text,
            'success': is_success,
            'agent_id': workflow_state.variables.get('agent_id', 'agent') if workflow_state else 'agent',
            'tool_used': operation_type,
            'confidence': 0.95,
            'metadata': {
                'personality': personality,
                'sentiment_adapted': self.config.get('adapt_to_sentiment', True),
                'context_aware': self.config.get('use_context_awareness', True),
                'llm_generated': bool(use_llm and response_text),
                'timestamp': datetime.now().isoformat()
            }
        }
        
        # Add suggestions if any
        if suggestions:
            formatted_response['suggestions'] = suggestions
        
        # Add conversation continuity
        if characteristics.get('is_greeting'):
            formatted_response['conversation_state'] = 'greeting'
        elif characteristics.get('is_farewell'):
            formatted_response['conversation_state'] = 'farewell'
        else:
            formatted_response['conversation_state'] = 'active'
        
        return {'formatted_response': formatted_response}
    
    async def _generate_llm_response(self, result: Any, operation: str, user_message: str, 
                                   personality: str, context: Dict[str, Any], is_success: bool) -> str:
        """Generate response using LLM"""
        try:
            # Import LLM components
            from ..ai.llm import LLMIntentProcessorNode
            from core.llm_providers import LLMRegistry
            
            # Get LLM configuration
            llm_provider = self.config.get('llm_provider', 'openai')
            model = self.config.get('llm_model', 'gpt-4o')
            temperature = self.config.get('llm_temperature', 0.7)
            
            # Check if LLM is available
            registry = LLMRegistry()
            provider_config = registry.get_provider_config(llm_provider)
            
            if not provider_config or not provider_config.get('enabled', False):
                print(f"[ConversationalFormatter] LLM provider {llm_provider} not available, falling back to templates")
                return ""
            
            # Create system prompt for response generation
            status = "successfully completed" if is_success else "encountered an error with"
            
            # Extract specific details about what was done
            operation_details = self._extract_operation_details(result, operation, user_message)
            
            system_prompt = f"""You are a {personality} AI assistant helping with Notion workspace management.

The user requested: "{user_message}"
The operation: {operation} has {status}
Operation details: {operation_details}

Generate a natural, conversational response that:
1. Acknowledges what the user requested
2. Confirms what was accomplished (or explain the error if failed)
3. Uses a {personality} tone
4. Is concise but informative
5. Includes specific details when relevant

Context about the user:
- Sentiment: {context.get('sentiment', {}).get('sentiment', 'neutral')}
- Communication style: {context.get('user_preferences', {}).get('communication_style', 'balanced')}

Respond naturally as if you're having a conversation with the user."""

            # Create LLM instance for response generation
            llm_node = LLMIntentProcessorNode()
            llm_node.config = {
                'llm_provider': llm_provider,
                'model': model,
                'temperature': temperature,
                'system_prompt': system_prompt
            }
            
            # Generate response
            llm_context = {
                'inputs': {'user_input': f"Generate a response for: {user_message}"},
                'workflow_state': self.context.get('workflow_state'),
                'execution_context': self.context.get('execution_context')
            }
            
            response_result = await llm_node.execute(llm_context)
            
            if response_result and 'response' in response_result:
                generated_response = response_result['response']
                if isinstance(generated_response, str) and generated_response.strip():
                    print(f"[ConversationalFormatter] Generated LLM response: {generated_response}")
                    return generated_response.strip()
            
            print(f"[ConversationalFormatter] LLM response generation failed or empty")
            return ""
            
        except Exception as e:
            print(f"[ConversationalFormatter] Error generating LLM response: {e}")
            return ""
    
    def _extract_operation_details(self, result: Any, operation: str, user_message: str) -> str:
        """Extract specific details about what operation was performed"""
        details = []
        
        if isinstance(result, dict):
            # For Notion operations
            if 'results' in result and isinstance(result['results'], list):
                count = len(result['results'])
                if operation == 'create_content':
                    details.append(f"Created {count} item(s)")
                elif operation == 'search_content':
                    details.append(f"Found {count} matching item(s)")
                elif operation == 'update_content':
                    details.append(f"Updated {count} item(s)")
            
            # Extract specific items created/modified
            if 'title' in result:
                details.append(f"Title: '{result['title']}'")
            elif 'name' in result:
                details.append(f"Name: '{result['name']}'")
            
            # Extract from nested results
            if 'result' in result and isinstance(result['result'], dict):
                nested = result['result']
                if 'results' in nested and isinstance(nested['results'], list) and nested['results']:
                    first_item = nested['results'][0]
                    if 'properties' in first_item and 'Name' in first_item['properties']:
                        name_prop = first_item['properties']['Name']
                        if 'title' in name_prop and name_prop['title']:
                            title_text = name_prop['title'][0].get('plain_text', '')
                            if title_text:
                                details.append(f"Item: '{title_text}'")
        
        # Try to extract from user message for creation operations
        if operation == 'create_content' and not details:
            import re
            # Look for quoted text or task names
            patterns = [
                r'called\s+["\']([^"\']+)["\']',
                r'named\s+["\']([^"\']+)["\']',
                r'["\']([^"\']+)["\']'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, user_message, re.IGNORECASE)
                if match:
                    details.append(f"Task: '{match.group(1)}'")
                    break
        
        return "; ".join(details) if details else f"Performed {operation} operation"
    
    def _determine_success(self, result: Any) -> bool:
        """Determine if the result indicates success"""
        if isinstance(result, dict):
            # Check various success indicators
            if 'success' in result:
                return result['success']
            if 'error' in result or 'error_type' in result:
                return False
            if 'status' in result:
                return result['status'] in ['success', 'completed', 'ok']
            # If result has data, assume success
            if 'data' in result or 'results' in result:
                return True
        return True  # Default to success for non-dict results
    
    def _infer_operation_type(self, result: Any) -> str:
        """Infer operation type from result"""
        if isinstance(result, dict):
            # Check for explicit operation indicators
            if 'operation' in result:
                return result['operation']
            if 'tool_used' in result:
                return result['tool_used']
            if 'action' in result:
                return result['action']
            if 'intent' in result:
                return result['intent']
            
            # Check nested result structure (from Notion integration)
            if 'result' in result and isinstance(result['result'], dict):
                nested = result['result']
                if 'operation' in nested:
                    return nested['operation']
            
            # Check workflow state for current route
            workflow_state = self.context.get('workflow_state') if hasattr(self, 'context') else None
            if workflow_state and hasattr(workflow_state, 'variables'):
                current_route = workflow_state.variables.get('_current_route', '')
                if current_route:
                    return current_route
            
            # Infer from result structure
            if 'created' in result or 'page_id' in result:
                return 'create_content'
            if 'results' in result or 'items' in result:
                return 'search_content'
            if 'updated' in result:
                return 'update_content'
        
        return 'unknown_operation'
    
    def _generate_success_response(self, result: Any, operation: str, user_message: str, 
                                 personality: str, context: Dict[str, Any]) -> str:
        """Generate a conversational success response"""
        templates = self.config.get('response_templates', {}).get('success_variations', [])
        if not templates:
            templates = self._get_default_success_templates(personality)
        
        # Extract action details from context
        action_items = context.get('action_items', [])
        entities = context.get('entities', {})
        
        # Determine what was done
        action_performed = self._describe_action(operation, action_items, user_message)
        target = self._extract_target(entities, user_message, result)
        
        # Select a template variation
        template = random.choice(templates)
        
        # Fill in the template
        try:
            response = template.format(
                action=action_performed,
                target=target,
                count=self._extract_count(result)
            )
        except KeyError as e:
            # Fallback if template has missing placeholders
            response = template.replace('{action}', action_performed)
            response = response.replace('{target}', target)
            response = response.replace('{count}', str(self._extract_count(result)))
        
        # Add specific details based on operation
        details = self._add_operation_details(operation, result, personality)
        if details:
            response += f" {details}"
        
        return response
    
    def _generate_error_response(self, result: Any, operation: str, user_message: str,
                               personality: str, context: Dict[str, Any]) -> str:
        """Generate a conversational error response"""
        templates = self.config.get('response_templates', {}).get('error_variations', [])
        if not templates:
            templates = self._get_default_error_templates(personality)
        
        # Extract error details
        error_message = self._extract_error_message(result)
        action_attempted = self._describe_action(operation, context.get('action_items', []), user_message)
        
        # Select a template variation
        template = random.choice(templates)
        
        # Fill in the template
        response = template.format(
            action=action_attempted,
            error=error_message
        )
        
        # Add helpful suggestions based on error type
        suggestion = self._get_error_suggestion(error_message, operation)
        if suggestion:
            response += f" {suggestion}"
        
        return response
    
    def _describe_action(self, operation: str, action_items: List[Dict], user_message: str) -> str:
        """Describe the action in natural language"""
        action_map = {
            'create_content': 'created your task',
            'search_content': 'searched for content',
            'update_content': 'updated the content',
            'delete_content': 'deleted the content',
            'query_database': 'queried the database',
            'conversation': 'processed your request'
        }
        
        # Use action items if available
        if action_items:
            first_action = action_items[0]
            action_type = first_action.get('type', '')
            target = first_action.get('target', '')
            if target:
                return f"{action_type} {target}"
        
        # For create operations, try to extract what was created from user message
        if operation == 'create_content':
            # Look for quoted text or "create" followed by content
            import re
            # Try to find what they want to create
            create_patterns = [
                r'create(?:\s+a)?\s+(?:new\s+)?(?:task\s+called\s+)?["\']([^"\']+)["\']',
                r'create(?:\s+a)?\s+(?:new\s+)?task\s+called\s+(.+)',
                r'create\s+(.+)',
                r'add\s+(.+)',
                r'make\s+(.+)'
            ]
            
            for pattern in create_patterns:
                match = re.search(pattern, user_message, re.IGNORECASE)
                if match:
                    content = match.group(1).strip()
                    if content:
                        return f'created the task "{content}"'
            
            return 'created your task'
        
        # Fallback to operation type
        return action_map.get(operation, 'processed your request')
    
    def _extract_target(self, entities: Dict, user_message: str, result: Any) -> str:
        """Extract what was being operated on"""
        # Check entities for names
        if 'names' in entities and entities['names']:
            return entities['names'][0]
        
        # Check result for title or name
        if isinstance(result, dict):
            if 'title' in result:
                return result['title']
            if 'name' in result:
                return result['name']
        
        # Extract from user message
        import re
        quoted = re.findall(r'"([^"]*)"', user_message)
        if quoted:
            return quoted[0]
        
        return "request"
    
    def _extract_count(self, result: Any) -> int:
        """Extract count from search results"""
        if isinstance(result, dict):
            if 'total_results' in result:
                return result['total_results']
            if 'count' in result:
                return result['count']
            if 'results' in result and isinstance(result['results'], list):
                return len(result['results'])
        return 0
    
    def _extract_error_message(self, result: Any) -> str:
        """Extract user-friendly error message"""
        if isinstance(result, dict):
            if 'response' in result and not result.get('success'):
                return result['response']
            if 'error' in result:
                if isinstance(result['error'], dict):
                    return result['error'].get('message', str(result['error']))
                return str(result['error'])
            if 'message' in result:
                return result['message']
        return "there was an unexpected issue"
    
    def _add_operation_details(self, operation: str, result: Any, personality: str) -> str:
        """Add operation-specific details"""
        if operation == 'search_content':
            count = self._extract_count(result)
            if count == 0:
                return "I couldn't find any matching items."
            elif count == 1:
                return "I found exactly what you were looking for."
            else:
                return f"I found {count} items that match your criteria."
        
        elif operation == 'create_content':
            if isinstance(result, dict) and 'url' in result:
                if personality == 'friendly':
                    return "You can access it right away!"
                elif personality == 'professional':
                    return "The item has been created and is ready for use."
        
        return ""
    
    def _enhance_with_context(self, response: str, context: Dict[str, Any]) -> str:
        """Enhance response with contextual information"""
        characteristics = context.get('characteristics', {})
        
        # Add greeting acknowledgment
        if characteristics.get('is_greeting'):
            greeting_ack = ["Hello to you too! ", "Hi there! ", "Hey! "]
            response = random.choice(greeting_ack) + response
        
        # Acknowledge politeness
        if characteristics.get('politeness_level') == 'very_polite':
            polite_ack = ["Thank you for asking so nicely. ", "I appreciate your politeness. ", ""]
            response = random.choice(polite_ack) + response
        
        return response
    
    def _generate_suggestions(self, result: Any, operation: str, context: Dict[str, Any]) -> List[str]:
        """Generate helpful follow-up suggestions"""
        suggestions = []
        
        if operation == 'create_content' and self._determine_success(result):
            suggestions.extend([
                "Would you like me to add more details to it?",
                "I can help you share this with others if needed.",
                "Let me know if you'd like to create another one."
            ])
        elif operation == 'search_content':
            count = self._extract_count(result)
            if count > 10:
                suggestions.append("I can help you filter these results further if needed.")
            elif count == 0:
                suggestions.append("Try different keywords or I can help you create what you're looking for.")
        
        return suggestions[:2]  # Limit to 2 suggestions
    
    def _adapt_to_sentiment(self, response: str, sentiment: Dict[str, Any], personality: str) -> str:
        """Adapt response tone based on user sentiment"""
        user_sentiment = sentiment.get('sentiment', 'neutral')
        
        if user_sentiment == 'negative' and personality == 'empathetic':
            empathy_phrases = [
                "I understand this might be frustrating. ",
                "I know this isn't ideal. ",
                "I can see why this would be concerning. "
            ]
            response = random.choice(empathy_phrases) + response
        
        elif user_sentiment == 'positive':
            positive_phrases = [
                "Great to hear from you! ",
                "Happy to help! ",
                "Wonderful! "
            ]
            if personality in ['friendly', 'casual']:
                response = random.choice(positive_phrases) + response
        
        # Handle urgency
        if sentiment.get('is_urgent'):
            response = "I'll handle this right away. " + response
        
        return response
    
    def _get_default_success_templates(self, personality: str) -> List[str]:
        """Get default templates based on personality"""
        templates = {
            'friendly': [
                "Great! I've {action}.",
                "All done! I {action}.",
                "Perfect! I've {action}.",
                "Awesome! I successfully {action}."
            ],
            'professional': [
                "I have {action}.",
                "Successfully {action}.",
                "Task completed: {action}.",
                "Operation successful: {action}."
            ],
            'casual': [
                "Done! I {action}.",
                "All set! I {action}.",
                "Got it! I {action}.",
                "No problem! I {action}."
            ]
        }
        return templates.get(personality, templates['friendly'])
    
    def _get_default_error_templates(self, personality: str) -> List[str]:
        """Get default error templates based on personality"""
        templates = {
            'friendly': [
                "Oops! I ran into an issue while trying to {action}: {error}",
                "I'm having a bit of trouble with that: {error}",
                "Hmm, something went wrong when I tried to {action}: {error}"
            ],
            'professional': [
                "I encountered an error while attempting to {action}: {error}",
                "The {action} operation could not be completed: {error}",
                "Unable to {action} due to: {error}"
            ],
            'casual': [
                "Uh oh, couldn't {action}: {error}",
                "Hit a snag trying to {action}: {error}",
                "No luck with that one: {error}"
            ]
        }
        return templates.get(personality, templates['friendly'])
    
    def _get_error_suggestion(self, error_message: str, operation: str) -> str:
        """Get helpful suggestion based on error type"""
        error_lower = error_message.lower()
        
        if 'permission' in error_lower or 'unauthorized' in error_lower:
            return "You might need to check your permissions or authentication settings."
        elif 'not found' in error_lower:
            return "Double-check that the item exists or try searching with different terms."
        elif 'validation' in error_lower or 'invalid' in error_lower:
            return "Please check the format of your request and try again."
        elif 'limit' in error_lower or 'quota' in error_lower:
            return "You might have hit a usage limit. Try again in a few moments."
        
        return "Would you like me to try a different approach?"
    
    def generate_code(self, language: str = "python") -> str:
        personality = self.config.get('personality', 'friendly')
        return f'''
async def {self.node_id.replace('-', '_')}(result, context, operation_type, config):
    """Format response conversationally"""
    import random
    
    # Determine success
    is_success = result.get('success', True) if isinstance(result, dict) else True
    
    # Generate response
    if is_success:
        templates = [
            "Great! I've successfully completed that for you.",
            "All done! Everything worked perfectly.",
            "Success! Your request has been processed."
        ]
        response = random.choice(templates)
    else:
        error = result.get('error', 'Unknown error') if isinstance(result, dict) else str(result)
        templates = [
            f"I encountered an issue: {{error}}",
            f"Something went wrong: {{error}}",
            f"I couldn't complete that: {{error}}"
        ]
        response = random.choice(templates).format(error=error)
    
    return {{
        'formatted_response': {{
            'response': response,
            'success': is_success,
            'agent_id': 'agent',
            'tool_used': operation_type or 'unknown',
            'confidence': 0.95,
            'personality': '{personality}'
        }}
    }}
'''