"""
Conversation Context Node
=========================
Extracts and maintains conversation context throughout the workflow.
"""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ConversationContextNode(BaseNode):
    """Extracts and enriches conversation context from user input"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="conversation_context",
            name="Conversation Context",
            category=NodeCategory.UTILITY,
            description="Extracts entities, intent, and context from user input for conversational responses",
            icon="▶️",
            inputs=[
                NodePort(
                    id="user_input",
                    name="User Input",
                    type="string",
                    required=True,
                    description="The original user message"
                ),
                NodePort(
                    id="session_data",
                    name="Session Data",
                    type="object",
                    required=False,
                    description="Session information including history"
                )
            ],
            outputs=[
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    description="Enriched conversation context"
                ),
                NodePort(
                    id="user_input_passthrough",
                    name="User Input",
                    type="string",
                    description="Original user input passed through"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "extract_entities": {
                            "type": "boolean",
                            "title": "Extract Entities",
                            "default": True,
                            "description": "Extract named entities from user input"
                        },
                        "entity_types": {
                            "type": "array",
                            "title": "Entity Types to Extract",
                            "items": {
                                "type": "string",
                                "enum": ["names", "dates", "numbers", "urls", "emails", "mentions"]
                            },
                            "default": ["names", "dates", "numbers"],
                            "description": "Types of entities to extract"
                        },
                        "maintain_history": {
                            "type": "boolean",
                            "title": "Maintain Conversation History",
                            "default": True,
                            "description": "Keep track of conversation history"
                        },
                        "history_limit": {
                            "type": "number",
                            "title": "History Limit",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 50,
                            "description": "Maximum number of previous messages to maintain"
                        },
                        "detect_sentiment": {
                            "type": "boolean",
                            "title": "Detect Sentiment",
                            "default": True,
                            "description": "Analyze user sentiment (positive, neutral, negative)"
                        },
                        "extract_action_items": {
                            "type": "boolean",
                            "title": "Extract Action Items",
                            "default": True,
                            "description": "Identify specific actions requested by user"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Extract and enrich conversation context"""
        print(f"[ConversationContext] Executing...")
        inputs = context.get('inputs', {})
        user_input = inputs.get('user_input', '')
        session_data = inputs.get('session_data', {})
        print(f"[ConversationContext] User input: {user_input}")
        print(f"[ConversationContext] Session data: {session_data}")
        
        # Get workflow state for additional context
        workflow_state = context.get('workflow_state')
        
        # Initialize conversation context
        conversation_context = {
            'original_message': user_input,
            'timestamp': datetime.now().isoformat(),
            'session_id': session_data.get('session_id', 'unknown'),
            'message_length': len(user_input),
            'word_count': len(user_input.split()),
        }
        
        # Extract entities if configured
        if self.config.get('extract_entities', True):
            entities = self._extract_entities(user_input)
            conversation_context['entities'] = entities
        
        # Detect sentiment if configured
        if self.config.get('detect_sentiment', True):
            sentiment = self._detect_sentiment(user_input)
            conversation_context['sentiment'] = sentiment
        
        # Extract action items if configured
        if self.config.get('extract_action_items', True):
            action_items = self._extract_action_items(user_input)
            conversation_context['action_items'] = action_items
        
        # Analyze message characteristics
        conversation_context['characteristics'] = self._analyze_characteristics(user_input)
        
        # Handle conversation history
        if self.config.get('maintain_history', True):
            history = self._process_history(session_data, user_input)
            conversation_context['history'] = history
            conversation_context['conversation_turn'] = len(history)
        
        # Extract user preferences and patterns
        conversation_context['user_preferences'] = self._extract_preferences(user_input, session_data)
        
        # Store context in workflow state for other nodes
        if workflow_state and hasattr(workflow_state, 'variables'):
            workflow_state.variables['_conversation_context'] = conversation_context
        
        return {
            'context': conversation_context,
            'user_input_passthrough': user_input
        }
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract named entities from text"""
        entities = {}
        entity_types = self.config.get('entity_types', ['names', 'dates', 'numbers'])
        
        if 'names' in entity_types:
            # Simple name extraction (proper nouns)
            names = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
            if names:
                entities['names'] = names
        
        if 'dates' in entity_types:
            # Extract various date formats
            date_patterns = [
                r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b',
                r'\b(?:today|tomorrow|yesterday)\b',
                r'\b(?:next|last) (?:week|month|year)\b'
            ]
            dates = []
            for pattern in date_patterns:
                dates.extend(re.findall(pattern, text, re.IGNORECASE))
            if dates:
                entities['dates'] = dates
        
        if 'numbers' in entity_types:
            # Extract numbers and quantities
            numbers = re.findall(r'\b\d+(?:\.\d+)?\b', text)
            if numbers:
                entities['numbers'] = numbers
        
        if 'urls' in entity_types:
            # Extract URLs
            urls = re.findall(r'https?://[^\s]+', text)
            if urls:
                entities['urls'] = urls
        
        if 'emails' in entity_types:
            # Extract email addresses
            emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
            if emails:
                entities['emails'] = emails
        
        if 'mentions' in entity_types:
            # Extract @mentions
            mentions = re.findall(r'@\w+', text)
            if mentions:
                entities['mentions'] = mentions
        
        return entities
    
    def _detect_sentiment(self, text: str) -> Dict[str, Any]:
        """Simple sentiment detection based on keywords and patterns"""
        positive_words = ['good', 'great', 'excellent', 'happy', 'thanks', 'please', 'love', 'awesome', 'perfect']
        negative_words = ['bad', 'error', 'fail', 'wrong', 'issue', 'problem', 'hate', 'terrible', 'awful']
        question_words = ['what', 'how', 'why', 'when', 'where', 'who', 'which']
        
        text_lower = text.lower()
        
        # Count sentiment indicators
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        question_count = sum(1 for word in question_words if word in text_lower.split())
        
        # Detect urgency
        urgent_patterns = ['urgent', 'asap', 'immediately', 'now', 'quick', '!']
        is_urgent = any(pattern in text_lower for pattern in urgent_patterns)
        
        # Determine overall sentiment
        if positive_count > negative_count:
            sentiment = 'positive'
            confidence = min(positive_count * 0.3, 1.0)
        elif negative_count > positive_count:
            sentiment = 'negative'
            confidence = min(negative_count * 0.3, 1.0)
        else:
            sentiment = 'neutral'
            confidence = 0.5
        
        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'is_question': question_count > 0,
            'is_urgent': is_urgent,
            'indicators': {
                'positive': positive_count,
                'negative': negative_count,
                'questions': question_count
            }
        }
    
    def _extract_action_items(self, text: str) -> List[Dict[str, str]]:
        """Extract specific actions requested by the user"""
        action_patterns = [
            (r'\b(?:create|make|add|build)\s+(?:a\s+)?(\w+(?:\s+\w+)*)', 'create'),
            (r'\b(?:update|edit|modify|change)\s+(?:the\s+)?(\w+(?:\s+\w+)*)', 'update'),
            (r'\b(?:delete|remove|destroy)\s+(?:the\s+)?(\w+(?:\s+\w+)*)', 'delete'),
            (r'\b(?:find|search|get|show|list)\s+(?:all\s+)?(\w+(?:\s+\w+)*)', 'search'),
            (r'\b(?:help|assist|guide)\s+(?:me\s+)?(?:with\s+)?(\w+(?:\s+\w+)*)', 'help'),
        ]
        
        actions = []
        for pattern, action_type in action_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                actions.append({
                    'type': action_type,
                    'target': match.strip(),
                    'raw_text': text
                })
        
        return actions
    
    def _analyze_characteristics(self, text: str) -> Dict[str, Any]:
        """Analyze message characteristics"""
        return {
            'is_greeting': bool(re.search(r'\b(?:hi|hello|hey|greetings)\b', text, re.IGNORECASE)),
            'is_farewell': bool(re.search(r'\b(?:bye|goodbye|see you|thanks)\b', text, re.IGNORECASE)),
            'is_question': text.strip().endswith('?'),
            'is_command': bool(re.search(r'^(?:please\s+)?(?:can you|could you|would you|do|make|create|find)', text, re.IGNORECASE)),
            'has_quotations': '"' in text or "'" in text,
            'all_caps': text.isupper() and len(text) > 3,
            'politeness_level': self._assess_politeness(text)
        }
    
    def _assess_politeness(self, text: str) -> str:
        """Assess the politeness level of the message"""
        polite_words = ['please', 'thank', 'could', 'would', 'kindly', 'appreciate']
        text_lower = text.lower()
        
        polite_count = sum(1 for word in polite_words if word in text_lower)
        
        if polite_count >= 2:
            return 'very_polite'
        elif polite_count == 1:
            return 'polite'
        else:
            return 'neutral'
    
    def _process_history(self, session_data: Dict[str, Any], current_message: str) -> List[Dict[str, str]]:
        """Process conversation history"""
        history = session_data.get('conversation_history', [])
        limit = self.config.get('history_limit', 10)
        
        # Keep only recent history
        if len(history) > limit:
            history = history[-limit:]
        
        # Format history for context
        formatted_history = []
        for entry in history:
            formatted_history.append({
                'role': 'user' if 'user' in entry else 'agent',
                'message': entry.get('user') or entry.get('agent', ''),
                'timestamp': entry.get('timestamp', '')
            })
        
        return formatted_history
    
    def _extract_preferences(self, text: str, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract user preferences from current and historical messages"""
        preferences = {
            'communication_style': 'unknown',
            'preferred_format': 'text',
            'detail_level': 'medium'
        }
        
        # Analyze current message
        if len(text) < 20:
            preferences['communication_style'] = 'brief'
        elif len(text) > 100:
            preferences['communication_style'] = 'detailed'
        else:
            preferences['communication_style'] = 'balanced'
        
        # Check for format preferences
        if 'list' in text.lower() or 'bullet' in text.lower():
            preferences['preferred_format'] = 'list'
        elif 'table' in text.lower():
            preferences['preferred_format'] = 'table'
        elif 'summary' in text.lower():
            preferences['preferred_format'] = 'summary'
        
        # Analyze detail level preference
        if any(word in text.lower() for word in ['detailed', 'comprehensive', 'everything', 'all']):
            preferences['detail_level'] = 'high'
        elif any(word in text.lower() for word in ['brief', 'quick', 'summary', 'short']):
            preferences['detail_level'] = 'low'
        
        return preferences
    
    def generate_code(self, language: str = "python") -> str:
        return f'''
async def {self.node_id.replace('-', '_')}(user_input, session_data, context):
    """Extract conversation context"""
    import re
    from datetime import datetime
    
    conversation_context = {{
        'original_message': user_input,
        'timestamp': datetime.now().isoformat(),
        'session_id': session_data.get('session_id', 'unknown')
    }}
    
    # Extract entities
    names = re.findall(r'\\b[A-Z][a-z]+(?:\\s+[A-Z][a-z]+)*\\b', user_input)
    if names:
        conversation_context['entities'] = {{'names': names}}
    
    # Detect sentiment
    positive_words = ['good', 'great', 'thanks', 'please']
    negative_words = ['bad', 'error', 'fail', 'problem']
    
    text_lower = user_input.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count:
        conversation_context['sentiment'] = 'positive'
    elif negative_count > positive_count:
        conversation_context['sentiment'] = 'negative'
    else:
        conversation_context['sentiment'] = 'neutral'
    
    return {{
        'context': conversation_context,
        'user_input_passthrough': user_input
    }}
'''