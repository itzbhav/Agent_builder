"""
OrgGPT Adapter Node
==================
Adapts OrgGPT request format to AgentBuilder's expected format.
This ensures compatibility between OrgGPT's remote agent calls and AgentBuilder workflows.
"""

from typing import Dict, Any, Optional
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class OrgGPTAdapterNode(BaseNode):
    """
    Transforms OrgGPT's /process endpoint format to AgentBuilder's internal format.
    
    OrgGPT sends:
    {
        "message": "user message",
        "session_id": "session-123",
        "context": {...},
        "intent": "detected_intent",
        "entities": {...},
        "capability": "capability_name",
        "parameters": {...}
    }
    
    This node extracts and transforms it for downstream nodes.
    """
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="orggpt_adapter",
            name="OrgGPT Adapter",
            category=NodeCategory.UTILITY,
            description="Adapts OrgGPT request format to AgentBuilder format",
            icon="▶️",
            inputs=[
                NodePort(
                    id="request",
                    name="OrgGPT Request",
                    type="object",
                    description="Full request from OrgGPT /process endpoint"
                )
            ],
            outputs=[
                NodePort(
                    id="message",
                    name="Message",
                    type="string",
                    description="Extracted user message"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    description="Full context including session, user, and metadata"
                ),
                NodePort(
                    id="intent_data",
                    name="Intent Data",
                    type="object",
                    description="Intent, entities, and parameters"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "extract_mode": {
                            "type": "string",
                            "title": "Extraction Mode",
                            "description": "How to extract the message",
                            "enum": ["auto", "orggpt", "agentbuilder", "custom"],
                            "default": "auto"
                        },
                        "message_path": {
                            "type": "string",
                            "title": "Message Path",
                            "description": "JSONPath to message field (for custom mode)",
                            "default": "$.message"
                        },
                        "preserve_original": {
                            "type": "boolean",
                            "title": "Preserve Original",
                            "description": "Include original request in context",
                            "default": True
                        },
                        "merge_context": {
                            "type": "boolean",
                            "title": "Merge Context",
                            "description": "Merge all context data into single object",
                            "default": True
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Extract and transform OrgGPT request format"""
        
        print(f"[OrgGPTAdapter] Starting execution")
        print(f"[OrgGPTAdapter] Context keys: {list(context.keys())}")
        
        # Get configuration
        config = context.get('config', {})
        extract_mode = config.get('extract_mode', 'auto')
        preserve_original = config.get('preserve_original', True)
        merge_context = config.get('merge_context', True)
        
        # Get input request - also check trigger_data for HTTP endpoint context
        request_data = context.get('inputs', {}).get('request', {})
        trigger_data = context.get('trigger_data', {})
        
        # Merge trigger data if available (contains session_id from HTTP endpoint)
        if trigger_data:
            request_data.update(trigger_data)
        
        print(f"[OrgGPTAdapter] Request data: {request_data}")
        print(f"[OrgGPTAdapter] Trigger data: {trigger_data}")
        
        # Handle different extraction modes
        if extract_mode == 'auto':
            # Auto-detect format
            if self._is_orggpt_format(request_data):
                message, ctx, intent_data = self._extract_orggpt_format(request_data)
            elif self._is_agentbuilder_format(request_data):
                message, ctx, intent_data = self._extract_agentbuilder_format(request_data)
            else:
                # Fallback to simple extraction
                message = self._extract_message_fallback(request_data)
                ctx = request_data
                intent_data = {}
                
        elif extract_mode == 'orggpt':
            message, ctx, intent_data = self._extract_orggpt_format(request_data)
            
        elif extract_mode == 'agentbuilder':
            message, ctx, intent_data = self._extract_agentbuilder_format(request_data)
            
        else:  # custom
            message_path = config.get('message_path', '$.message')
            message = self._extract_by_path(request_data, message_path)
            ctx = request_data
            intent_data = {}
        
        # Build context object with better field extraction
        if merge_context:
            import datetime
            merged_context = {
                'session_id': request_data.get('session_id'),
                'user_id': request_data.get('user_id'),
                'timestamp': request_data.get('timestamp') or datetime.datetime.now().isoformat(),
                'user_message': message,  # Preserve the user message
                **(request_data.get('context', {}))
            }
            
            if preserve_original:
                merged_context['original_request'] = request_data
                
            ctx = merged_context
        
        print(f"[OrgGPTAdapter] Final output - message: {message}")
        print(f"[OrgGPTAdapter] Final output - context: {ctx}")
        
        # Store original user message in workflow state for downstream nodes
        workflow_state = context.get('workflow_state')
        if workflow_state and hasattr(workflow_state, 'variables'):
            workflow_state.variables['_original_user_input'] = message
            workflow_state.variables['_initial_message'] = message
            print(f"[OrgGPTAdapter] Stored original user input in workflow state: '{message}'")
        
        return {
            'message': message,
            'context': ctx,
            'intent_data': intent_data
        }
    
    def _is_orggpt_format(self, data: Dict[str, Any]) -> bool:
        """Check if data matches OrgGPT format"""
        required_fields = {'message', 'session_id', 'context'}
        optional_fields = {'intent', 'entities', 'capability', 'parameters'}
        
        # Check required fields
        if not all(field in data for field in required_fields):
            return False
            
        # Check if it has some optional fields (indicates OrgGPT format)
        return any(field in data for field in optional_fields)
    
    def _is_agentbuilder_format(self, data: Dict[str, Any]) -> bool:
        """Check if data matches AgentBuilder test format"""
        # AgentBuilder test format has user_input instead of message
        return 'user_input' in data and 'session_id' in data
    
    def _extract_orggpt_format(self, data: Dict[str, Any]) -> tuple:
        """Extract from OrgGPT format"""
        message = data.get('message', '')
        
        context = {
            'session_id': data.get('session_id'),
            'user_id': data.get('user_id'),
            **(data.get('context', {}))
        }
        
        intent_data = {
            'intent': data.get('intent'),
            'entities': data.get('entities', {}),
            'capability': data.get('capability'),
            'parameters': data.get('parameters', {})
        }
        
        return message, context, intent_data
    
    def _extract_agentbuilder_format(self, data: Dict[str, Any]) -> tuple:
        """Extract from AgentBuilder test format"""
        message = data.get('user_input', '')
        
        context = {
            'session_id': data.get('session_id'),
            'conversation_history': data.get('conversation_history', [])
        }
        
        # No intent data in test format
        intent_data = {}
        
        return message, context, intent_data
    
    def _extract_message_fallback(self, data: Dict[str, Any]) -> str:
        """Fallback message extraction"""
        # Try common field names
        for field in ['message', 'user_input', 'text', 'query', 'input']:
            if field in data:
                value = data[field]
                if isinstance(value, str):
                    return value
                    
        # If data is a string itself
        if isinstance(data, str):
            return data
            
        # Last resort - convert to string
        return str(data)
    
    def _extract_by_path(self, data: Dict[str, Any], path: str) -> Any:
        """Extract value by JSONPath-like notation"""
        # Simple implementation - can be enhanced with proper JSONPath library
        path = path.strip('$.')
        parts = path.split('.')
        
        result = data
        for part in parts:
            if isinstance(result, dict) and part in result:
                result = result[part]
            else:
                return None
                
        return result
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the adapter"""
        if language == "python":
            return '''
# OrgGPT Adapter - Extract message and context
orggpt_request = inputs.get('request', {})

# Extract message
message = orggpt_request.get('message', '')
if not message and 'user_input' in orggpt_request:
    message = orggpt_request['user_input']

# Extract context
context = {
    'session_id': orggpt_request.get('session_id'),
    'user_id': orggpt_request.get('user_id'),
    **orggpt_request.get('context', {})
}

# Extract intent data
intent_data = {
    'intent': orggpt_request.get('intent'),
    'entities': orggpt_request.get('entities', {}),
    'capability': orggpt_request.get('capability'),
    'parameters': orggpt_request.get('parameters', {})
}

return {
    'message': message,
    'context': context,
    'intent_data': intent_data
}
'''
        else:
            return f"// {language} implementation not available"