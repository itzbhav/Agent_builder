"""
Email Integration Node
======================
Email integration for sending and receiving emails via SMTP/IMAP.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class EmailIntegrationNode(BaseNode):
    """Email integration node for sending and receiving emails"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="email_integration",
            name="Email Integration",
            category=NodeCategory.INTEGRATION,
            description="Send and receive emails via SMTP/IMAP",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the email action"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Email action result"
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
                                "send_email",
                                "receive_emails",
                                "search_emails",
                                "mark_as_read",
                                "delete_email"
                            ],
                            "description": "Email action to perform"
                        },
                        "smtp_server": {
                            "type": "string",
                            "title": "SMTP Server",
                            "description": "SMTP server hostname"
                        },
                        "smtp_port": {
                            "type": "integer",
                            "title": "SMTP Port",
                            "default": 587,
                            "description": "SMTP server port"
                        },
                        "imap_server": {
                            "type": "string",
                            "title": "IMAP Server",
                            "description": "IMAP server hostname"
                        },
                        "imap_port": {
                            "type": "integer",
                            "title": "IMAP Port",
                            "default": 993,
                            "description": "IMAP server port"
                        },
                        "username": {
                            "type": "string",
                            "title": "Username",
                            "description": "Email account username"
                        },
                        "password": {
                            "type": "string",
                            "title": "Password",
                            "format": "password",
                            "description": "Email account password"
                        },
                        "from_email": {
                            "type": "string",
                            "title": "From Email",
                            "description": "Default sender email address"
                        }
                    },
                    "required": ["action", "username", "password"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute email integration"""
        # Get inputs from context
        inputs = context.get('inputs', {})
        trigger = inputs.get('trigger', {})
        
        # Get configuration
        action = self.config.get('action')
        smtp_server = self.config.get('smtp_server', 'smtp.gmail.com')
        smtp_port = self.config.get('smtp_port', 587)
        username = self.config.get('username', '')
        password = self.config.get('password', '')
        from_email = self.config.get('from_email', username)
        
        if not all([action, username, password]):
            return {
                'success': False,
                'error': 'Missing required email configuration'
            }
        
        try:
            if action == 'send_email':
                return await self._send_email(smtp_server, smtp_port, username, password, from_email, trigger)
            elif action == 'receive_emails':
                return await self._receive_emails(username, password, trigger)
            else:
                return {
                    'success': False,
                    'error': f'Unknown email action: {action}'
                }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'Email integration failed: {str(e)}'
            }
    
    async def _send_email(self, smtp_server, smtp_port, username, password, from_email, params):
        """Send an email"""
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        from email.mime.base import MIMEBase
        from email import encoders
        import asyncio
        
        to_email = params.get('to', params.get('to_email', ''))
        subject = params.get('subject', 'No Subject')
        body = params.get('body', params.get('message', ''))
        is_html = params.get('is_html', False)
        
        if not to_email:
            return {'success': False, 'error': 'Recipient email is required'}
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MIMEText(body, 'html' if is_html else 'plain'))
            
            # Handle attachments if provided
            if 'attachments' in params:
                for attachment in params['attachments']:
                    if isinstance(attachment, dict) and 'filename' in attachment and 'content' in attachment:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(attachment['content'])
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', f'attachment; filename= {attachment["filename"]}')
                        msg.attach(part)
            
            # Send email using asyncio to avoid blocking
            def send_sync():
                with smtplib.SMTP(smtp_server, smtp_port) as server:
                    server.starttls()
                    server.login(username, password)
                    server.send_message(msg)
                    return True
            
            # Run synchronous SMTP in thread pool
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, send_sync)
            
            return {
                'success': True,
                'message': f'Email sent successfully to {to_email}',
                'action': 'send_email'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to send email: {str(e)}',
                'action': 'send_email'
            }
    
    async def _receive_emails(self, username, password, params):
        """Receive emails (simplified implementation)"""
        import imaplib
        import email
        import asyncio
        
        imap_server = self.config.get('imap_server', 'imap.gmail.com')
        imap_port = self.config.get('imap_port', 993)
        mailbox = params.get('mailbox', 'INBOX')
        limit = params.get('limit', 10)
        
        try:
            def fetch_sync():
                with imaplib.IMAP4_SSL(imap_server, imap_port) as mail:
                    mail.login(username, password)
                    mail.select(mailbox)
                    
                    # Search for emails
                    result, messages = mail.search(None, 'ALL')
                    if result == 'OK':
                        message_ids = messages[0].split()[-limit:]  # Get latest emails
                        emails = []
                        
                        for msg_id in message_ids:
                            result, msg_data = mail.fetch(msg_id, '(RFC822)')
                            if result == 'OK':
                                email_body = msg_data[0][1]
                                email_message = email.message_from_bytes(email_body)
                                
                                emails.append({
                                    'id': msg_id.decode(),
                                    'from': email_message['From'],
                                    'to': email_message['To'],
                                    'subject': email_message['Subject'],
                                    'date': email_message['Date'],
                                    'body': str(email_message.get_payload())
                                })
                        
                        return emails
                    else:
                        return []
            
            # Run synchronous IMAP in thread pool
            loop = asyncio.get_event_loop()
            emails = await loop.run_in_executor(None, fetch_sync)
            
            return {
                'success': True,
                'emails': emails,
                'count': len(emails),
                'action': 'receive_emails'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to receive emails: {str(e)}',
                'action': 'receive_emails'
            }
    
    def generate_code(self, language: str = "python") -> str:
        action = self.config.get('action')
        from_email = self.config.get('from_email', '')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute Email {action}"""
    email_service = context.get('integrations', {{}}).get('email')
    
    if not email_service:
        return {{'success': False, 'error': 'Email integration not found'}}
    
    try:
        params = {{**input_data, 'from_email': '{from_email}'}}
        result = await email_service.{action}(params)
        return {{'success': True, 'result': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''