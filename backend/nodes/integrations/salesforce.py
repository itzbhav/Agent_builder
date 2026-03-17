"""
Salesforce Integration Node
===========================
Salesforce-specific integration for CRM operations.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class SalesforceIntegrationNode(BaseNode):
    """Salesforce-specific integration node for CRM operations"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="salesforce_integration",
            name="Salesforce Integration",
            category=NodeCategory.INTEGRATION,
            description="Salesforce CRM operations like managing leads, contacts, opportunities",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the Salesforce action"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Salesforce action result"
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
                                "create_lead",
                                "update_lead",
                                "get_lead",
                                "create_contact",
                                "update_contact",
                                "get_contact",
                                "create_opportunity",
                                "update_opportunity",
                                "get_opportunity",
                                "query_records"
                            ],
                            "description": "Salesforce action to perform"
                        },
                        "instance_url": {
                            "type": "string",
                            "title": "Instance URL",
                            "description": "Salesforce instance URL"
                        },
                        "access_token": {
                            "type": "string",
                            "title": "Access Token",
                            "format": "password",
                            "description": "Salesforce access token"
                        }
                    },
                    "required": ["action", "instance_url", "access_token"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Salesforce integration"""
        import aiohttp
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        trigger = inputs.get('trigger', {})
        
        # Get configuration
        action = self.config.get('action')
        instance_url = self.config.get('instance_url', '').rstrip('/')
        access_token = self.config.get('access_token', '')
        
        if not all([action, instance_url, access_token]):
            return {
                'success': False,
                'error': 'Missing required Salesforce configuration'
            }
        
        try:
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                if action == 'create_lead':
                    return await self._create_lead(session, instance_url, headers, trigger)
                elif action == 'get_lead':
                    return await self._get_lead(session, instance_url, headers, trigger)
                elif action == 'query_records':
                    return await self._query_records(session, instance_url, headers, trigger)
                else:
                    return {
                        'success': False,
                        'error': f'Unknown Salesforce action: {action}'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'Salesforce integration failed: {str(e)}'
            }
    
    async def _create_lead(self, session, instance_url, headers, params):
        """Create a new lead"""
        lead_data = {
            'FirstName': params.get('first_name', ''),
            'LastName': params.get('last_name', 'Unknown'),
            'Company': params.get('company', 'Unknown'),
            'Email': params.get('email', ''),
            'Phone': params.get('phone', ''),
            'Status': params.get('status', 'Open - Not Contacted')
        }
        
        async with session.post(f'{instance_url}/services/data/v52.0/sobjects/Lead/', headers=headers, json=lead_data) as response:
            if response.status == 201:
                result = await response.json()
                return {
                    'success': True,
                    'lead_id': result['id'],
                    'action': 'create_lead'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to create lead: {response.status} - {error_data}',
                    'action': 'create_lead'
                }
    
    async def _get_lead(self, session, instance_url, headers, params):
        """Get lead information"""
        lead_id = params.get('lead_id')
        if not lead_id:
            return {'success': False, 'error': 'lead_id is required'}
        
        async with session.get(f'{instance_url}/services/data/v52.0/sobjects/Lead/{lead_id}', headers=headers) as response:
            if response.status == 200:
                lead_data = await response.json()
                return {
                    'success': True,
                    'lead': lead_data,
                    'action': 'get_lead'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get lead: {response.status} - {error_data}',
                    'action': 'get_lead'
                }
    
    async def _query_records(self, session, instance_url, headers, params):
        """Query Salesforce records using SOQL"""
        query = params.get('query', 'SELECT Id, Name FROM Account LIMIT 10')
        
        async with session.get(f'{instance_url}/services/data/v52.0/query/?q={query}', headers=headers) as response:
            if response.status == 200:
                result = await response.json()
                return {
                    'success': True,
                    'records': result['records'],
                    'total_size': result['totalSize'],
                    'action': 'query_records'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to query records: {response.status} - {error_data}',
                    'action': 'query_records'
                }
    
    def generate_code(self, language: str = "python") -> str:
        action = self.config.get('action')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute Salesforce {action}"""
    salesforce = context.get('integrations', {{}}).get('salesforce')
    
    if not salesforce:
        return {{'success': False, 'error': 'Salesforce integration not found'}}
    
    try:
        result = await salesforce.{action}(input_data)
        return {{'success': True, 'result': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''