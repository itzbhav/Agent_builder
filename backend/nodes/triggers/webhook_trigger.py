"""
Webhook Trigger Node
===================
Triggers workflow when webhook is received.
"""

from typing import Dict, Any, List, Optional
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class WebhookTriggerNode(BaseNode):
    """
    Webhook trigger node that receives HTTP requests and triggers workflows.
    """

    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="webhook_trigger",
            name="Webhook Trigger",
            category=NodeCategory.TRIGGER,
            description="Receive webhook events from external services",
            icon="⚡",
            inputs=[],
            outputs=[
                NodePort(
                    id="payload",
                    name="Payload",
                    type="object",
                    description="Webhook payload data"
                ),
                NodePort(
                    id="headers",
                    name="Headers",
                    type="object",
                    description="HTTP headers from webhook"
                ),
                NodePort(
                    id="metadata",
                    name="Metadata",
                    type="object",
                    description="Request metadata"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "webhook_path": {
                            "type": "string",
                            "title": "Webhook Path",
                            "default": "/webhook",
                            "description": "URL path for this webhook"
                        },
                        "method": {
                            "type": "string",
                            "title": "HTTP Method",
                            "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"],
                            "default": "POST",
                            "description": "Allowed HTTP method"
                        },
                        "auth_required": {
                            "type": "boolean",
                            "title": "Authentication Required",
                            "default": False,
                            "description": "Whether authentication is required"
                        },
                        "auth_header": {
                            "type": "string",
                            "title": "Auth Header Name",
                            "default": "Authorization",
                            "description": "Authorization header name"
                        }
                    },
                    "required": ["webhook_path", "method"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute webhook trigger"""
        return {"payload": {"test": "data"}, "headers": {}, "metadata": {}}
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        webhook_path = config.get('webhook_path', '/webhook')
        method = config.get('method', 'POST')
        
        return f'''
# Webhook endpoint handler
@app.route('{webhook_path}', methods=['{method}'])
async def {self.node_id.replace('-', '_')}():
    """Handle incoming webhook"""
    from flask import request, jsonify
    
    # Get request data
    headers = dict(request.headers)
    
    if request.method == 'POST':
        payload = request.get_json()
    else:
        payload = dict(request.args)
    
    # Process webhook data
    webhook_data = {{
        'payload': payload,
        'headers': headers,
        'method': request.method,
        'path': request.path
    }}
    
    # Trigger workflow with webhook data
    result = await process_webhook_trigger(webhook_data)
    
    return jsonify({{'received': True, 'data': result}})
'''