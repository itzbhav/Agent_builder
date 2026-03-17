"""
GitHub Integration Node
=======================
GitHub-specific integration for repository and issue management.
"""

from typing import Dict, Any
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class GitHubIntegrationNode(BaseNode):
    """GitHub-specific integration node for repository operations"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="github_integration",
            name="GitHub Integration",
            category=NodeCategory.INTEGRATION,
            description="GitHub repository operations like managing issues, PRs, commits",
            icon="🔗",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger the GitHub action"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="GitHub action result"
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
                                "create_pr",
                                "get_pr",
                                "merge_pr",
                                "get_commits",
                                "create_branch",
                                "get_repository",
                                "search_repositories"
                            ],
                            "description": "GitHub action to perform"
                        },
                        "token": {
                            "type": "string",
                            "title": "GitHub Token",
                            "format": "password",
                            "description": "GitHub personal access token"
                        },
                        "repository": {
                            "type": "string",
                            "title": "Repository",
                            "description": "Repository in format owner/repo"
                        }
                    },
                    "required": ["action", "token", "repository"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute GitHub integration"""
        import aiohttp
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        trigger = inputs.get('trigger', {})
        
        # Get configuration
        action = self.config.get('action')
        token = self.config.get('token', '')
        repository = self.config.get('repository', '')
        
        if not all([action, token, repository]):
            return {
                'success': False,
                'error': 'Missing required GitHub configuration'
            }
        
        try:
            headers = {
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'AgentBuilder-GitHub-Integration'
            }
            
            async with aiohttp.ClientSession() as session:
                if action == 'create_issue':
                    return await self._create_issue(session, headers, repository, trigger)
                elif action == 'get_issue':
                    return await self._get_issue(session, headers, repository, trigger)
                elif action == 'get_repository':
                    return await self._get_repository(session, headers, repository)
                elif action == 'create_pr':
                    return await self._create_pr(session, headers, repository, trigger)
                else:
                    return {
                        'success': False,
                        'error': f'Unknown GitHub action: {action}'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': f'GitHub integration failed: {str(e)}'
            }
    
    async def _create_issue(self, session, headers, repository, params):
        """Create a new GitHub issue"""
        issue_data = {
            'title': params.get('title', 'New Issue'),
            'body': params.get('body', params.get('description', '')),
        }
        
        if 'labels' in params:
            issue_data['labels'] = params['labels'] if isinstance(params['labels'], list) else [params['labels']]
        
        if 'assignees' in params:
            issue_data['assignees'] = params['assignees'] if isinstance(params['assignees'], list) else [params['assignees']]
        
        async with session.post(f'https://api.github.com/repos/{repository}/issues', headers=headers, json=issue_data) as response:
            if response.status == 201:
                result = await response.json()
                return {
                    'success': True,
                    'issue_number': result['number'],
                    'issue_url': result['html_url'],
                    'action': 'create_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to create issue: {response.status} - {error_data}',
                    'action': 'create_issue'
                }
    
    async def _get_issue(self, session, headers, repository, params):
        """Get GitHub issue information"""
        issue_number = params.get('issue_number')
        if not issue_number:
            return {'success': False, 'error': 'issue_number is required'}
        
        async with session.get(f'https://api.github.com/repos/{repository}/issues/{issue_number}', headers=headers) as response:
            if response.status == 200:
                issue_data = await response.json()
                return {
                    'success': True,
                    'issue': issue_data,
                    'action': 'get_issue'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get issue: {response.status} - {error_data}',
                    'action': 'get_issue'
                }
    
    async def _get_repository(self, session, headers, repository):
        """Get repository information"""
        async with session.get(f'https://api.github.com/repos/{repository}', headers=headers) as response:
            if response.status == 200:
                repo_data = await response.json()
                return {
                    'success': True,
                    'repository': repo_data,
                    'action': 'get_repository'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to get repository: {response.status} - {error_data}',
                    'action': 'get_repository'
                }
    
    async def _create_pr(self, session, headers, repository, params):
        """Create a new pull request"""
        pr_data = {
            'title': params.get('title', 'New Pull Request'),
            'body': params.get('body', params.get('description', '')),
            'head': params.get('head', 'feature-branch'),
            'base': params.get('base', 'main')
        }
        
        async with session.post(f'https://api.github.com/repos/{repository}/pulls', headers=headers, json=pr_data) as response:
            if response.status == 201:
                result = await response.json()
                return {
                    'success': True,
                    'pr_number': result['number'],
                    'pr_url': result['html_url'],
                    'action': 'create_pr'
                }
            else:
                error_data = await response.text()
                return {
                    'success': False,
                    'error': f'Failed to create PR: {response.status} - {error_data}',
                    'action': 'create_pr'
                }
    
    def generate_code(self, language: str = "python") -> str:
        action = self.config.get('action')
        repository = self.config.get('repository', '')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute GitHub {action}"""
    github = context.get('integrations', {{}}).get('github')
    
    if not github:
        return {{'success': False, 'error': 'GitHub integration not found'}}
    
    try:
        params = {{**input_data, 'repository': '{repository}'}}
        result = await github.{action}(params)
        return {{'success': True, 'result': result}}
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''