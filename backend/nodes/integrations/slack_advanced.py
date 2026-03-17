"""
Slack Advanced Integration Node
===============================
Comprehensive Slack API integration for advanced messaging and workspace interactions.
"""

from enum import Enum
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False


class SlackOperations(Enum):
    LIST_CONVERSATIONS = "list_conversations"
    CREATE_CONVERSATION = "create_conversation"
    GET_CONVERSATION_INFO = "get_conversation_info"
    GET_CONVERSATION_MEMBERS = "get_conversation_members"
    JOIN_CONVERSATION = "join_conversation"
    LEAVE_CONVERSATION = "leave_conversation"
    ARCHIVE_CONVERSATION = "archive_conversation"
    UNARCHIVE_CONVERSATION = "unarchive_conversation"
    CLOSE_CONVERSATION = "close_conversation"
    GET_CONVERSATION_HISTORY = "get_conversation_history"
    GET_CONVERSATION_REPLIES = "get_conversation_replies"
    SET_CONVERSATION_PURPOSE = "set_conversation_purpose"
    SET_CONVERSATION_TOPIC = "set_conversation_topic"
    RENAME_CONVERSATION = "rename_conversation"
    INVITE_TO_CONVERSATION = "invite_to_conversation"
    KICK_FROM_CONVERSATION = "kick_from_conversation"
    MARK_CONVERSATION = "mark_conversation"
    SEND_MESSAGE = "send_message"
    SEND_EPHEMERAL_MESSAGE = "send_ephemeral_message"
    UPDATE_MESSAGE = "update_message"
    DELETE_MESSAGE = "delete_message"
    SEND_ME_MESSAGE = "send_me_message"
    GET_MESSAGE_PERMALINK = "get_message_permalink"
    SCHEDULE_MESSAGE = "schedule_message"
    DELETE_SCHEDULED_MESSAGE = "delete_scheduled_message"
    LIST_SCHEDULED_MESSAGES = "list_scheduled_messages"
    LIST_USERS = "list_users"
    GET_USER_INFO = "get_user_info"
    GET_USER_IDENTITY = "get_user_identity"
    SET_USER_PRESENCE = "set_user_presence"


class SlackAdvancedIntegrationNode(BaseNode):
    """Comprehensive Slack API integration node"""
    
    BASE_URL = "https://slack.com/api"
    
    OPERATIONS = {
        SlackOperations.LIST_CONVERSATIONS: "/conversations.list",
        SlackOperations.CREATE_CONVERSATION: "/conversations.create",
        SlackOperations.GET_CONVERSATION_INFO: "/conversations.info",
        SlackOperations.GET_CONVERSATION_MEMBERS: "/conversations.members",
        SlackOperations.JOIN_CONVERSATION: "/conversations.join",
        SlackOperations.LEAVE_CONVERSATION: "/conversations.leave",
        SlackOperations.ARCHIVE_CONVERSATION: "/conversations.archive",
        SlackOperations.UNARCHIVE_CONVERSATION: "/conversations.unarchive",
        SlackOperations.CLOSE_CONVERSATION: "/conversations.close",
        SlackOperations.GET_CONVERSATION_HISTORY: "/conversations.history",
        SlackOperations.GET_CONVERSATION_REPLIES: "/conversations.replies",
        SlackOperations.SET_CONVERSATION_PURPOSE: "/conversations.setPurpose",
        SlackOperations.SET_CONVERSATION_TOPIC: "/conversations.setTopic",
        SlackOperations.RENAME_CONVERSATION: "/conversations.rename",
        SlackOperations.INVITE_TO_CONVERSATION: "/conversations.invite",
        SlackOperations.KICK_FROM_CONVERSATION: "/conversations.kick",
        SlackOperations.MARK_CONVERSATION: "/conversations.mark",
        SlackOperations.SEND_MESSAGE: "/chat.postMessage",
        SlackOperations.SEND_EPHEMERAL_MESSAGE: "/chat.postEphemeral",
        SlackOperations.UPDATE_MESSAGE: "/chat.update",
        SlackOperations.DELETE_MESSAGE: "/chat.delete",
        SlackOperations.SEND_ME_MESSAGE: "/chat.meMessage",
        SlackOperations.GET_MESSAGE_PERMALINK: "/chat.getPermalink",
        SlackOperations.SCHEDULE_MESSAGE: "/chat.scheduleMessage",
        SlackOperations.DELETE_SCHEDULED_MESSAGE: "/chat.deleteScheduledMessage",
        SlackOperations.LIST_SCHEDULED_MESSAGES: "/chat.scheduledMessages.list",
        SlackOperations.LIST_USERS: "/users.list",
        SlackOperations.GET_USER_INFO: "/users.info",
        SlackOperations.GET_USER_IDENTITY: "/users.identity",
        SlackOperations.SET_USER_PRESENCE: "/users.setPresence",
    }

    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="slack_advanced_integration",
            name="Slack Advanced Integration",
            category=NodeCategory.INTEGRATION,
            description="Comprehensive Slack API Integration with full operation support",
            icon="💬",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the Slack operation"
                ),
                NodePort(
                    id="params",
                    name="Parameters",
                    type="object",
                    required=False,
                    description="Operation-specific parameters"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Operation result from Slack API"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error information if operation failed"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "api_token": {
                            "type": "string",
                            "title": "Slack Bot Token",
                            "description": "Slack Bot User OAuth Token (starts with xoxb-)",
                            "format": "password"
                        },
                        "operation": {
                            "type": "string",
                            "title": "Operation",
                            "enum": [op.value for op in SlackOperations],
                            "description": "The Slack API operation to perform",
                            "default": "send_message"
                        },
                        "default_channel": {
                            "type": "string", 
                            "title": "Default Channel",
                            "description": "Default channel ID or name (e.g., #general)",
                            "default": "#general"
                        }
                    },
                    "required": ["api_token", "operation"]
                },
                examples=[
                    {
                        "name": "Send Message",
                        "description": "Send a message to a Slack channel",
                        "config": {
                            "operation": "send_message",
                            "default_channel": "#general"
                        }
                    },
                    {
                        "name": "Get User Info",
                        "description": "Get information about a Slack user",
                        "config": {
                            "operation": "get_user_info"
                        }
                    },
                    {
                        "name": "List Conversations",
                        "description": "List all conversations in the workspace",
                        "config": {
                            "operation": "list_conversations"
                        }
                    }
                ]
            )
        )

    async def make_request(self, session: aiohttp.ClientSession, operation: SlackOperations, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make authenticated request to Slack API"""
        headers = {
            "Authorization": f"Bearer {self.config['api_token']}",
            "Content-Type": "application/json; charset=utf-8"
        }
        
        endpoint = self.OPERATIONS[operation]
        url = f"{self.BASE_URL}{endpoint}"

        try:
            async with session.post(url, json=params, headers=headers) as response:
                result = await response.json()
                
                if not result.get("ok"):
                    error_msg = result.get("error", "Unknown error")
                    raise Exception(f"Slack API error: {error_msg}")
                    
                return result
                
        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the Slack API operation"""
        try:
            # Check if aiohttp is available
            if not AIOHTTP_AVAILABLE:
                return {
                    'result': None,
                    'error': {
                        'type': 'dependency_error',
                        'message': 'aiohttp library is required but not installed. Please install it with: pip install aiohttp'
                    }
                }
            
            # Get inputs from context
            inputs = context.get('inputs', {})
            trigger = inputs.get('trigger')
            params = inputs.get('params', {})
            
            # Get configuration
            operation = SlackOperations(self.config["operation"])
            default_channel = self.config.get('default_channel', '#general')
            
            # Validate required token
            if not self.config.get('api_token'):
                return {
                    'result': None,
                    'error': {
                        'type': 'configuration_error',
                        'message': 'Slack API token is required'
                    }
                }
            
            # Add default channel if not specified and operation needs it
            if operation in [SlackOperations.SEND_MESSAGE, SlackOperations.SEND_EPHEMERAL_MESSAGE] and 'channel' not in params:
                params['channel'] = default_channel
            
            # Validate operation-specific parameters
            self.validate_params(operation, params)
            
            # Make the API request
            async with aiohttp.ClientSession() as session:
                result = await self.make_request(session, operation, params)
                
                return {
                    "result": result,
                    "error": None
                }
                
        except ValueError as e:
            return {
                "result": None,
                "error": {
                    "type": "validation_error",
                    "message": str(e)
                }
            }
        except Exception as e:
            return {
                "result": None,
                "error": {
                    "type": "execution_error", 
                    "message": str(e)
                }
            }

    def validate_params(self, operation: SlackOperations, params: Dict[str, Any]) -> None:
        """Validate operation-specific parameters"""
        required_params = {
            SlackOperations.SEND_MESSAGE: ["channel", "text"],
            SlackOperations.SEND_EPHEMERAL_MESSAGE: ["channel", "text", "user"],
            SlackOperations.UPDATE_MESSAGE: ["channel", "ts", "text"],
            SlackOperations.DELETE_MESSAGE: ["channel", "ts"],
            SlackOperations.GET_CONVERSATION_INFO: ["channel"],
            SlackOperations.INVITE_TO_CONVERSATION: ["channel", "users"],
            SlackOperations.KICK_FROM_CONVERSATION: ["channel", "user"],
            SlackOperations.GET_USER_INFO: ["user"],
            SlackOperations.CREATE_CONVERSATION: ["name"],
            SlackOperations.RENAME_CONVERSATION: ["channel", "name"],
            SlackOperations.SET_CONVERSATION_TOPIC: ["channel", "topic"],
            SlackOperations.SET_CONVERSATION_PURPOSE: ["channel", "purpose"],
            SlackOperations.GET_CONVERSATION_HISTORY: ["channel"],
            SlackOperations.GET_CONVERSATION_REPLIES: ["channel", "ts"],
            SlackOperations.SCHEDULE_MESSAGE: ["channel", "text", "post_at"],
            SlackOperations.DELETE_SCHEDULED_MESSAGE: ["channel", "scheduled_message_id"],
            SlackOperations.GET_MESSAGE_PERMALINK: ["channel", "message_ts"],
        }
        
        if operation in required_params:
            missing = [p for p in required_params[operation] if p not in params]
            if missing:
                raise ValueError(f"Missing required parameters for {operation.value}: {', '.join(missing)}")

    def generate_code(self, language: str = "python") -> str:
        operation = self.config.get('operation', 'send_message')
        api_token = self.config.get('api_token', '')
        default_channel = self.config.get('default_channel', '#general')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute Slack {operation}"""
    import aiohttp
    
    params = input_data.get('params', {{}})
    headers = {{
        "Authorization": "Bearer {api_token}",
        "Content-Type": "application/json"
    }}
    
    # Add default channel for message operations
    if '{operation}' in ['send_message', 'send_ephemeral_message'] and 'channel' not in params:
        params['channel'] = '{default_channel}'
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://slack.com/api/{self.OPERATIONS.get(SlackOperations(operation), '').lstrip('/')}", 
                json=params, 
                headers=headers
            ) as response:
                result = await response.json()
                
                if result.get("ok"):
                    return {{'result': result, 'error': None}}
                else:
                    return {{'result': None, 'error': result.get("error", "Unknown error")}}
                    
    except Exception as e:
        return {{'result': None, 'error': str(e)}}
'''