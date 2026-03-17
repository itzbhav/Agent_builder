"""
Notification Nodes
==================
Nodes for sending notifications via various channels.
"""

from typing import Dict, Any
from datetime import datetime
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class NotificationNode(BaseNode):
    """Send notifications via various channels"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="notification",
            name="Notification",
            category=NodeCategory.ACTION,
            description="Send notifications via email, webhook, etc.",
            icon="▶️",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the notification"
                )
            ],
            outputs=[
                NodePort(
                    id="sent",
                    name="Sent",
                    type="object",
                    description="Notification result"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "channel": {
                            "type": "string",
                            "title": "Channel",
                            "enum": ["email", "webhook", "slack", "teams"],
                            "default": "email"
                        },
                        "recipients": {
                            "type": "array",
                            "title": "Recipients",
                            "items": {"type": "string"}
                        },
                        "subject": {
                            "type": "string",
                            "title": "Subject/Title"
                        },
                        "message": {
                            "type": "string",
                            "title": "Message",
                            "format": "textarea"
                        },
                        "webhook_url": {
                            "type": "string",
                            "title": "Webhook URL"
                        }
                    },
                    "required": ["channel", "message"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Send notifications via various channels"""
        import smtplib
        import aiohttp
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        from datetime import datetime
        
        try:
            # Get inputs from context
            inputs = context.get('inputs', {})
            input_data = inputs.get('data', {})
            
            # Get configuration
            channel = self.config.get('channel', 'email')
            message = self.config.get('message', '')
            subject = self.config.get('subject', 'Notification')
            recipients = self.config.get('recipients', [])
            
            # Variable substitution in message
            if isinstance(input_data, dict):
                for key, value in input_data.items():
                    message = message.replace(f'{{{{{key}}}}}', str(value))
                    subject = subject.replace(f'{{{{{key}}}}}', str(value))
            
            # Add timestamp if not present
            if '{{timestamp}}' in message:
                message = message.replace('{{timestamp}}', datetime.now().isoformat())
            
            # Route to appropriate notification method
            if channel == 'email':
                return await self._send_email(message, subject, recipients)
            elif channel == 'webhook':
                return await self._send_webhook(message, subject, input_data)
            elif channel == 'slack':
                return await self._send_slack(message, subject)
            elif channel == 'console':
                return await self._send_console(message, subject)
            else:
                return {
                    'sent': False,
                    'error': f'Unsupported notification channel: {channel}',
                    'channel': channel
                }
                
        except Exception as e:
            return {
                'sent': False,
                'error': f'Notification failed: {str(e)}',
                'channel': channel
            }
    
    async def _send_email(self, message: str, subject: str, recipients: list) -> dict:
        """Send email notification (basic SMTP)"""
        try:
            # Get email configuration
            smtp_server = self.config.get('smtp_server', 'localhost')
            smtp_port = self.config.get('smtp_port', 587)
            smtp_username = self.config.get('smtp_username', '')
            smtp_password = self.config.get('smtp_password', '')
            from_email = self.config.get('from_email', 'noreply@localhost')
            
            if not recipients:
                return {'sent': False, 'error': 'No recipients specified', 'channel': 'email'}
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            msg.attach(MIMEText(message, 'plain'))
            
            # Send email (basic implementation)
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if smtp_username and smtp_password:
                    server.starttls()
                    server.login(smtp_username, smtp_password)
                
                server.send_message(msg)
            
            return {
                'sent': True,
                'channel': 'email',
                'recipients': recipients,
                'message_size': len(message)
            }
            
        except Exception as e:
            return {
                'sent': False,
                'error': f'Email sending failed: {str(e)}',
                'channel': 'email'
            }
    
    async def _send_webhook(self, message: str, subject: str, data: dict) -> dict:
        """Send webhook notification"""
        try:
            webhook_url = self.config.get('webhook_url', '')
            if not webhook_url:
                return {'sent': False, 'error': 'No webhook URL configured', 'channel': 'webhook'}
            
            payload = {
                'message': message,
                'subject': subject,
                'timestamp': datetime.now().isoformat(),
                'data': data
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload) as response:
                    if response.status < 400:
                        return {
                            'sent': True,
                            'channel': 'webhook',
                            'webhook_url': webhook_url,
                            'response_status': response.status
                        }
                    else:
                        return {
                            'sent': False,
                            'error': f'Webhook returned status {response.status}',
                            'channel': 'webhook'
                        }
                        
        except Exception as e:
            return {
                'sent': False,
                'error': f'Webhook sending failed: {str(e)}',
                'channel': 'webhook'
            }
    
    async def _send_slack(self, message: str, subject: str) -> dict:
        """Send Slack notification"""
        try:
            webhook_url = self.config.get('slack_webhook_url', '')
            if not webhook_url:
                return {'sent': False, 'error': 'No Slack webhook URL configured', 'channel': 'slack'}
            
            payload = {
                'text': f"*{subject}*\n{message}",
                'username': self.config.get('username', 'Workflow Bot'),
                'icon_emoji': self.config.get('icon', ':robot_face:')
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload) as response:
                    if response.status == 200:
                        return {
                            'sent': True,
                            'channel': 'slack',
                            'response_status': response.status
                        }
                    else:
                        return {
                            'sent': False,
                            'error': f'Slack API returned status {response.status}',
                            'channel': 'slack'
                        }
                        
        except Exception as e:
            return {
                'sent': False,
                'error': f'Slack notification failed: {str(e)}',
                'channel': 'slack'
            }
    
    async def _send_console(self, message: str, subject: str) -> dict:
        """Send console notification (for development/testing)"""
        try:
            print(f"\n=== NOTIFICATION ===")
            print(f"Subject: {subject}")
            print(f"Message: {message}")
            print(f"Time: {datetime.now().isoformat()}")
            print("===================\n")
            
            return {
                'sent': True,
                'channel': 'console',
                'message_length': len(message)
            }
            
        except Exception as e:
            return {
                'sent': False,
                'error': f'Console notification failed: {str(e)}',
                'channel': 'console'
            }
    
    def generate_code(self, language: str = "python") -> str:
        channel = self.config.get('channel', 'email')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Send notification"""
    channel = '{channel}'
    config = {json.dumps(self.config)}
    
    # Replace variables in message
    message = config['message']
    if isinstance(input_data, dict):
        for key, value in input_data.items():
            message = message.replace(f'{{{{data.{key}}}}}', str(value))
    
    if channel == 'webhook':
        webhook_integration = context.get('integrations', {{}}).get('webhook')
        if webhook_integration:
            result = await webhook_integration.execute('send', {{
                'url': config.get('webhook_url'),
                'payload': {{
                    'subject': config.get('subject', 'Notification'),
                    'message': message,
                    'data': input_data
                }}
            }})
            return {{'sent': True, 'result': result}}
    
    # For other channels, would need specific integrations
    return {{'sent': False, 'error': f'Channel {{channel}} not implemented'}}
'''