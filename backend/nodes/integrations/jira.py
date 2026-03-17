"""
Jira Integration Node
=====================
Jira-specific integration with comprehensive API operations for issue management.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class JiraIntegrationNode(BaseNode):
    """Jira-specific integration node with pre-configured actions"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="jira_integration",
            name="Jira Integration",
            category=NodeCategory.INTEGRATION,
            description="Jira-specific actions like creating issues, updating status, etc.",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the Jira action"
                ),
                NodePort(
                    id="parameters",
                    name="Parameters",
                    type="object",
                    required=False,
                    description="Action parameters"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Jira action result"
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
                                "create_issue",
                                "update_issue", 
                                "get_issue",
                                "delete_issue",
                                "add_comment",
                                "assign_issue",
                                "transition_issue",
                                "search_issues",
                                "get_user",
                                "get_project"
                            ],
                            "description": "Jira action to perform"
                        },
                        "jira_url": {
                            "type": "string",
                            "title": "Jira URL",
                            "description": "Base URL of your Jira instance"
                        },
                        "username": {
                            "type": "string",
                            "title": "Username",
                            "description": "Jira username or email"
                        },
                        "api_token": {
                            "type": "string",
                            "title": "API Token",
                            "format": "password",
                            "description": "Jira API token"
                        },
                        "project_key": {
                            "type": "string",
                            "title": "Default Project Key",
                            "description": "Default project for issue operations"
                        },
                        "issue_type": {
                            "type": "string",
                            "title": "Default Issue Type",
                            "default": "Task",
                            "enum": ["Task", "Bug", "Story", "Epic", "Subtask"],
                            "description": "Default issue type for creation"
                        }
                    },
                    "required": ["action", "jira_url", "username", "api_token"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute Jira integration with comprehensive API operations"""
        import aiohttp
        import base64
        import json
        from typing import Dict, Any, Optional
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        trigger = inputs.get('trigger')
        parameters = inputs.get('parameters', {})
        
        # Get configuration
        action = self.config.get('action', 'get_issue')
        jira_url = self.config.get('jira_url', '').rstrip('/')
        username = self.config.get('username', '')
        api_token = self.config.get('api_token', '')
        project_key = self.config.get('project_key', '')
        issue_type = self.config.get('issue_type', 'Task')
        
        if not all([jira_url, username, api_token]):
            return {
                'success': False,
                'error': 'Missing required Jira configuration: jira_url, username, or api_token'
            }
        
        try:
            # Setup authentication
            auth_string = base64.b64encode(f"{username}:{api_token}".encode()).decode()
            headers = {
                'Authorization': f'Basic {auth_string}',
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
            
            # Merge parameters from inputs and config
            params = {**parameters}
            
            async with aiohttp.ClientSession() as session:
                if action == 'create_issue':
                    return await self._create_issue(session, jira_url, headers, params, project_key, issue_type)
                elif action == 'update_issue':
                    return await self._update_issue(session, jira_url, headers, params)
                elif action == 'get_issue':
                    return await self._get_issue(session, jira_url, headers, params)
                elif action == 'delete_issue':
                    return await self._delete_issue(session, jira_url, headers, params)
                elif action == 'add_comment':
                    return await self._add_comment(session, jira_url, headers, params)
                elif action == 'assign_issue':
                    return await self._assign_issue(session, jira_url, headers, params)
                elif action == 'transition_issue':
                    return await self._transition_issue(session, jira_url, headers, params)
                elif action == 'search_issues':
                    return await self._search_issues(session, jira_url, headers, params)
                elif action == 'get_user':
                    return await self._get_user(session, jira_url, headers, params)
                elif action == 'get_project':
                    return await self._get_project(session, jira_url, headers, params, project_key)
                else:
                    return {
                        'success': False,
                        'error': f'Unknown Jira action: {action}'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'Jira integration failed: {str(e)}',
                'action': action
            }
    
    async def _create_issue(self, session, jira_url, headers, params, default_project, default_type):
        """Create a new Jira issue"""
        issue_data = {
            'fields': {
                'project': {'key': params.get('project_key', default_project)},
                'summary': params.get('summary', 'New Issue'),
                'description': params.get('description', ''),
                'issuetype': {'name': params.get('issue_type', default_type)},
                'priority': {'name': params.get('priority', 'Medium')},
            }
        }
        
        # Add optional fields
        if 'assignee' in params:
            issue_data['fields']['assignee'] = {'name': params['assignee']}
        if 'labels' in params:
            issue_data['fields']['labels'] = params['labels'] if isinstance(params['labels'], list) else [params['labels']]
        
        async with session.post(f'{jira_url}/rest/api/2/issue', headers=headers, json=issue_data) as response:
            if response.status == 201:
                result = await response.json()
                return {
                    'success': True,
                    'issue_key': result['key'],
                    'issue_id': result['id'],
                    'url': f'{jira_url}/browse/{result["key"]}',
                    'action': 'create_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to create issue: {response.status} - {error_data}',
                    'action': 'create_issue'
                }
    
    async def _get_issue(self, session, jira_url, headers, params):
        """Get issue details"""
        issue_key = params.get('issue_key')
        if not issue_key:
            return {'success': False, 'error': 'issue_key is required for get_issue action'}
        
        async with session.get(f'{jira_url}/rest/api/2/issue/{issue_key}', headers=headers) as response:
            if response.status == 200:
                issue_data = await response.json()
                return {
                    'success': True,
                    'issue': issue_data,
                    'issue_key': issue_data['key'],
                    'summary': issue_data['fields']['summary'],
                    'status': issue_data['fields']['status']['name'],
                    'assignee': issue_data['fields']['assignee']['displayName'] if issue_data['fields']['assignee'] else None,
                    'priority': issue_data['fields']['priority']['name'],
                    'url': f'{jira_url}/browse/{issue_data["key"]}',
                    'action': 'get_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get issue: {response.status} - {error_data}',
                    'action': 'get_issue'
                }
    
    async def _update_issue(self, session, jira_url, headers, params):
        """Update an existing Jira issue"""
        issue_key = params.get('issue_key')
        if not issue_key:
            return {'success': False, 'error': 'issue_key is required for update_issue action'}
        
        update_data = {'fields': {}}
        if 'summary' in params:
            update_data['fields']['summary'] = params['summary']
        if 'description' in params:
            update_data['fields']['description'] = params['description']
        if 'priority' in params:
            update_data['fields']['priority'] = {'name': params['priority']}
        
        async with session.put(f'{jira_url}/rest/api/2/issue/{issue_key}', headers=headers, json=update_data) as response:
            if response.status == 204:
                return {
                    'success': True,
                    'issue_key': issue_key,
                    'message': 'Issue updated successfully',
                    'action': 'update_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to update issue: {response.status} - {error_data}',
                    'action': 'update_issue'
                }
    
    async def _add_comment(self, session, jira_url, headers, params):
        """Add comment to a Jira issue"""
        issue_key = params.get('issue_key')
        comment_body = params.get('comment', params.get('body', ''))
        
        if not issue_key or not comment_body:
            return {'success': False, 'error': 'issue_key and comment are required for add_comment action'}
        
        comment_data = {'body': comment_body}
        
        async with session.post(f'{jira_url}/rest/api/2/issue/{issue_key}/comment', headers=headers, json=comment_data) as response:
            if response.status == 201:
                result = await response.json()
                return {
                    'success': True,
                    'comment_id': result['id'],
                    'issue_key': issue_key,
                    'message': 'Comment added successfully',
                    'action': 'add_comment'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to add comment: {response.status} - {error_data}',
                    'action': 'add_comment'
                }
    
    async def _assign_issue(self, session, jira_url, headers, params):
        """Assign issue to a user"""
        issue_key = params.get('issue_key')
        assignee = params.get('assignee')
        
        if not issue_key:
            return {'success': False, 'error': 'issue_key is required for assign_issue action'}
        
        assign_data = {'name': assignee if assignee else None}
        
        async with session.put(f'{jira_url}/rest/api/2/issue/{issue_key}/assignee', headers=headers, json=assign_data) as response:
            if response.status == 204:
                return {
                    'success': True,
                    'issue_key': issue_key,
                    'assignee': assignee or 'Unassigned',
                    'message': f'Issue {"assigned to " + assignee if assignee else "unassigned"}',
                    'action': 'assign_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to assign issue: {response.status} - {error_data}',
                    'action': 'assign_issue'
                }
    
    async def _transition_issue(self, session, jira_url, headers, params):
        """Transition issue to a new status"""
        issue_key = params.get('issue_key')
        transition_id = params.get('transition_id')
        
        if not issue_key or not transition_id:
            return {'success': False, 'error': 'issue_key and transition_id are required for transition_issue action'}
        
        transition_data = {'transition': {'id': transition_id}}
        
        async with session.post(f'{jira_url}/rest/api/2/issue/{issue_key}/transitions', headers=headers, json=transition_data) as response:
            if response.status == 204:
                return {
                    'success': True,
                    'issue_key': issue_key,
                    'message': 'Issue transitioned successfully',
                    'action': 'transition_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to transition issue: {response.status} - {error_data}',
                    'action': 'transition_issue'
                }
    
    async def _search_issues(self, session, jira_url, headers, params):
        """Search for issues using JQL"""
        jql = params.get('jql', 'project is not EMPTY')
        max_results = params.get('max_results', 50)
        
        query_params = {
            'jql': jql,
            'maxResults': max_results
        }
        
        url = f'{jira_url}/rest/api/2/search?' + '&'.join([f'{k}={v}' for k, v in query_params.items()])
        
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                result = await response.json()
                return {
                    'success': True,
                    'issues': result['issues'],
                    'total': result['total'],
                    'action': 'search_issues'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to search issues: {response.status} - {error_data}',
                    'action': 'search_issues'
                }
    
    async def _get_user(self, session, jira_url, headers, params):
        """Get user information"""
        username = params.get('username')
        if not username:
            return {'success': False, 'error': 'username is required for get_user action'}
        
        async with session.get(f'{jira_url}/rest/api/2/user?username={username}', headers=headers) as response:
            if response.status == 200:
                user_data = await response.json()
                return {
                    'success': True,
                    'user': user_data,
                    'action': 'get_user'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get user: {response.status} - {error_data}',
                    'action': 'get_user'
                }
    
    async def _get_project(self, session, jira_url, headers, params, default_project):
        """Get project information"""
        project_key = params.get('project_key', default_project)
        if not project_key:
            return {'success': False, 'error': 'project_key is required for get_project action'}
        
        async with session.get(f'{jira_url}/rest/api/2/project/{project_key}', headers=headers) as response:
            if response.status == 200:
                project_data = await response.json()
                return {
                    'success': True,
                    'project': project_data,
                    'action': 'get_project'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get project: {response.status} - {error_data}',
                    'action': 'get_project'
                }
    
    def generate_code(self, language: str = "python") -> str:
        action = self.config.get('action', 'get_issue')
        jira_url = self.config.get('jira_url', '')
        project_key = self.config.get('project_key', '')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute Jira {action}"""
    jira = context.get('integrations', {{}}).get('jira')
    
    if not jira:
        return {{'success': False, 'error': 'Jira integration not found'}}
    
    try:
        params = {{**input_data, 'project_key': '{project_key}'}}
        result = await jira.{action}(params)
        return {{'success': True, 'result': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''