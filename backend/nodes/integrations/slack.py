"""
Slack Integration Node
======================
Slack-specific integration for messaging and workspace interactions.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class SlackIntegrationNode(BaseNode):
    """Slack-specific integration node for messaging"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="slack_integration",
            name="Slack Integration",
            category=NodeCategory.INTEGRATION,
            description="Send messages, notifications, and interact with Slack",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the Slack action"
                ),
                NodePort(
                    id="message",
                    name="Message",
                    type="string",
                    required=False,
                    description="Message content"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Slack action result"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error if action fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "action": {
                            "type": "string",
                            "title": "Action",
                            "enum": [
                                "send_message",
                                "send_file",
                                "update_message",
                                "delete_message",
                                "create_channel",
                                "invite_to_channel",
                                "get_user_info",
                                "set_status"
                            ],
                            "default": "send_message",
                            "description": "Slack action to perform"
                        },
                        "bot_token": {
                            "type": "string",
                            "title": "Bot Token",
                            "format": "password",
                            "description": "Slack bot token (starts with xoxb-)"
                        },
                        "default_channel": {
                            "type": "string",
                            "title": "Default Channel",
                            "description": "Default channel ID or name (e.g., #general)"
                        },
                        "message_format": {
                            "type": "string",
                            "title": "Message Format",
                            "enum": ["plain", "markdown", "blocks"],
                            "default": "markdown",
                            "description": "Format for messages"
                        }
                    },
                    "required": ["action", "bot_token"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Slack integration with comprehensive messaging capabilities"""
        import aiohttp
        import json
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        trigger = inputs.get('trigger')
        message = inputs.get('message', '')
        
        # Get configuration
        action = self.config.get('action', 'send_message')
        bot_token = self.config.get('bot_token', '')
        default_channel = self.config.get('default_channel', '#general')
        message_format = self.config.get('message_format', 'markdown')
        
        if not bot_token:
            return {
                'success': False,
                'error': 'Missing required Slack bot token'
            }
        
        try:
            headers = {
                'Authorization': f'Bearer {bot_token}',
                'Content-Type': 'application/json'
            }
            
            # Extract parameters from inputs
            params = inputs.copy()
            if message:
                params['message'] = message
            
            async with aiohttp.ClientSession() as session:
                if action == 'send_message':
                    return await self._send_message(session, headers, params, default_channel, message_format)
                elif action == 'get_user_info':
                    return await self._get_user_info(session, headers, params)
                elif action == 'create_channel':
                    return await self._create_channel(session, headers, params)
                else:
                    return {
                        'success': False,
                        'error': f'Unknown Slack action: {action}'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'Slack integration failed: {str(e)}',
                'action': action
            }
    
    async def _send_message(self, session, headers, params, default_channel, message_format):
        """Send a message to Slack"""
        channel = params.get('channel', default_channel)
        text = params.get('message', params.get('text', ''))
        
        if not text:
            return {'success': False, 'error': 'Message text is required'}
        
        message_data = {
            'channel': channel,
            'text': text
        }
        
        if message_format == 'markdown':
            message_data['mrkdwn'] = True
        
        if 'blocks' in params:
            message_data['blocks'] = params['blocks']
        
        async with session.post('https://slack.com/api/chat.postMessage', headers=headers, json=message_data) as response:
            result = await response.json()
            
            if result.get('ok'):
                return {
                    'success': True,
                    'message_ts': result['ts'],
                    'channel': result['channel'],
                    'action': 'send_message'
                }
            else:
                return {
                    'success': False,
                    'error': f'Slack API error: {result.get("error", "Unknown error")}',
                    'action': 'send_message'
                }
    
    async def _get_user_info(self, session, headers, params):
        """Get user information"""
        user_id = params.get('user_id', params.get('user'))
        if not user_id:
            return {'success': False, 'error': 'user_id is required for get_user_info action'}
        
        async with session.get(f'https://slack.com/api/users.info?user={user_id}', headers=headers) as response:
            result = await response.json()
            
            if result.get('ok'):
                return {
                    'success': True,
                    'user': result['user'],
                    'action': 'get_user_info'
                }
            else:
                return {
                    'success': False,
                    'error': f'Slack API error: {result.get("error", "Unknown error")}',
                    'action': 'get_user_info'
                }
    
    async def _create_channel(self, session, headers, params):
        """Create a new channel"""
        channel_name = params.get('name')
        if not channel_name:
            return {'success': False, 'error': 'Channel name is required for create_channel action'}
        
        channel_data = {
            'name': channel_name,
            'is_private': params.get('is_private', False)
        }
        
        async with session.post('https://slack.com/api/conversations.create', headers=headers, json=channel_data) as response:
            result = await response.json()
            
            if result.get('ok'):
                return {
                    'success': True,
                    'channel': result['channel'],
                    'action': 'create_channel'
                }
            else:
                return {
                    'success': False,
                    'error': f'Slack API error: {result.get("error", "Unknown error")}',
                    'action': 'create_channel'
                }
    
    def generate_code(self, language: str = "python") -> str:
        action = self.config.get('action', 'send_message')
        bot_token = self.config.get('bot_token', '')
        default_channel = self.config.get('default_channel', '#general')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute Slack {action}"""
    slack = context.get('integrations', {{}}).get('slack')
    
    if not slack:
        return {{'success': False, 'error': 'Slack integration not found'}}
    
    try:
        params = {{**input_data, 'channel': '{default_channel}'}}
        result = await slack.{action}(params)
        return {{'success': True, 'result': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''