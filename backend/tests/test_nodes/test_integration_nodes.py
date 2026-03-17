"""
Unit tests for Integration nodes
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from nodes.core.database import DatabaseNode
from nodes.integrations.slack import SlackIntegrationNode
from nodes.integrations.github import GitHubIntegrationNode
from nodes.integrations.jira import JiraIntegrationNode
from nodes.integrations.email import EmailIntegrationNode
from nodes.integrations.salesforce import SalesforceIntegrationNode
from nodes.integrations.notion import NotionIntegrationNode
from nodes.integrations.generic_api import GenericAPINode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestDatabaseNode:
    """Test Database node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = DatabaseNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "database"
        assert definition.name == "Database"
        assert definition.category.value == "integration"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "trigger"
        assert len(definition.outputs) == 2
        
        output_ids = [o.id for o in definition.outputs]
        assert 'result' in output_ids
        assert 'error' in output_ids
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = DatabaseNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'db_type' in properties
        assert 'postgresql' in properties['db_type']['enum']
        assert 'mysql' in properties['db_type']['enum']
        assert 'mongodb' in properties['db_type']['enum']
        assert 'operation' in properties
        assert 'query' in properties
        assert 'connection' in properties
    
    @pytest.mark.asyncio
    async def test_postgresql_query(self):
        """Test PostgreSQL query execution"""
        config = {
            'db_type': 'postgresql',
            'operation': 'query',
            'query': 'SELECT * FROM users WHERE status = $1',
            'parameters': ['active'],
            'connection': {
                'host': 'localhost',
                'port': 5432,
                'database': 'testdb'
            }
        }
        node = DatabaseNode('test', config)
        
        # Mock database connection
        mock_result = [
            {'id': 1, 'name': 'Alice', 'status': 'active'},
            {'id': 2, 'name': 'Bob', 'status': 'active'}
        ]
        
        with patch('asyncpg.connect') as mock_connect:
            mock_conn = AsyncMock()
            mock_conn.fetch = AsyncMock(return_value=mock_result)
            mock_connect.return_value = mock_conn
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert len(result['result']) == 2
            assert result['result'][0]['name'] == 'Alice'
    
    @pytest.mark.asyncio
    async def test_mongodb_insert(self):
        """Test MongoDB insert operation"""
        config = {
            'db_type': 'mongodb',
            'operation': 'insert',
            'collection': 'users',
            'document': {
                'name': 'Charlie',
                'email': 'charlie@example.com',
                'created_at': '{{now}}'
            }
        }
        node = DatabaseNode('test', config)
        
        with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock_client:
            mock_db = MagicMock()
            mock_collection = MagicMock()
            mock_collection.insert_one = AsyncMock(
                return_value=MagicMock(inserted_id='507f1f77bcf86cd799439011')
            )
            mock_db.__getitem__.return_value = mock_collection
            mock_client.return_value.__getitem__.return_value = mock_db
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert result['result']['inserted_id'] == '507f1f77bcf86cd799439011'
    
    @pytest.mark.asyncio
    async def test_mysql_update(self):
        """Test MySQL update operation"""
        config = {
            'db_type': 'mysql',
            'operation': 'update',
            'query': 'UPDATE products SET price = %s WHERE id = %s',
            'parameters': [19.99, 42]
        }
        node = DatabaseNode('test', config)
        
        with patch('aiomysql.connect') as mock_connect:
            mock_conn = AsyncMock()
            mock_cursor = AsyncMock()
            mock_cursor.execute = AsyncMock()
            mock_cursor.rowcount = 1
            mock_conn.cursor = AsyncMock(return_value=mock_cursor)
            mock_connect.return_value = mock_conn
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert result['result']['affected_rows'] == 1
    
    @pytest.mark.asyncio
    async def test_redis_operations(self):
        """Test Redis operations"""
        config = {
            'db_type': 'redis',
            'operation': 'set',
            'key': 'user:123',
            'value': {'name': 'David', 'role': 'admin'},
            'ttl': 3600
        }
        node = DatabaseNode('test', config)
        
        with patch('redis.Redis') as mock_redis:
            mock_redis_instance = MagicMock()
            mock_redis_instance.set = MagicMock(return_value=True)
            mock_redis.return_value = mock_redis_instance
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert result['result']['success'] is True
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'db_type': 'postgresql',
            'operation': 'query',
            'query': 'SELECT * FROM orders'
        }
        node = DatabaseNode('test', config)
        
        code = node.generate_code()
        assert 'DatabaseIntegration' in code
        assert 'postgresql' in code
        assert 'SELECT * FROM orders' in code


class TestSlackIntegrationNode:
    """Test Slack Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = SlackIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "slack_integration"
        assert definition.name == "Slack Integration"
        assert definition.category.value == "integration"
    
    def test_slack_actions(self):
        """Test available Slack actions"""
        node = SlackIntegrationNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        actions = schema['properties']['action']['enum']
        
        expected_actions = [
            'send_message', 'create_channel', 'invite_user',
            'search_messages', 'upload_file', 'get_user_info'
        ]
        
        for action in expected_actions:
            assert action in actions
    
    @pytest.mark.asyncio
    async def test_send_message(self):
        """Test sending Slack message"""
        config = {
            'action': 'send_message',
            'channel': '#general',
            'text': 'Hello from AgentBuilder!',
            'thread_ts': None,
            'attachments': []
        }
        node = SlackIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'ok': True,
                'channel': 'C1234567890',
                'ts': '1234567890.123456'
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert result['result']['ok'] is True
            assert result['result']['ts'] == '1234567890.123456'
    
    @pytest.mark.asyncio
    async def test_create_channel(self):
        """Test creating Slack channel"""
        config = {
            'action': 'create_channel',
            'channel_name': 'test-channel',
            'is_private': False
        }
        node = SlackIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'ok': True,
                'channel': {
                    'id': 'C1234567890',
                    'name': 'test-channel'
                }
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['channel']['name'] == 'test-channel'
    
    @pytest.mark.asyncio
    async def test_search_messages(self):
        """Test searching Slack messages"""
        config = {
            'action': 'search_messages',
            'query': 'deployment',
            'count': 10,
            'sort': 'timestamp'
        }
        node = SlackIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'ok': True,
                'messages': {
                    'total': 2,
                    'matches': [
                        {'text': 'Deployment successful', 'ts': '1234567890.1'},
                        {'text': 'Starting deployment', 'ts': '1234567890.2'}
                    ]
                }
            })
            
            mock_session.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['messages']['total'] == 2


class TestGitHubIntegrationNode:
    """Test GitHub Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = GitHubIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "github_integration"
        assert definition.name == "GitHub Integration"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_create_issue(self):
        """Test creating GitHub issue"""
        config = {
            'action': 'create_issue',
            'repository': 'owner/repo',
            'title': 'Bug: Login not working',
            'body': 'Users cannot login',
            'labels': ['bug', 'high-priority'],
            'assignees': ['developer1']
        }
        node = GitHubIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={
                'id': 123,
                'number': 42,
                'title': 'Bug: Login not working',
                'state': 'open',
                'html_url': 'https://github.com/owner/repo/issues/42'
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['number'] == 42
            assert result['result']['state'] == 'open'
    
    @pytest.mark.asyncio
    async def test_create_pull_request(self):
        """Test creating pull request"""
        config = {
            'action': 'create_pr',
            'repository': 'owner/repo',
            'title': 'Feature: Add new API endpoint',
            'body': 'This PR adds a new endpoint',
            'head': 'feature-branch',
            'base': 'main'
        }
        node = GitHubIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={
                'id': 456,
                'number': 123,
                'title': 'Feature: Add new API endpoint',
                'state': 'open',
                'mergeable': True
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['number'] == 123
            assert result['result']['mergeable'] is True


class TestJiraIntegrationNode:
    """Test Jira Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = JiraIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "jira_integration"
        assert definition.name == "Jira Integration"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_create_jira_issue(self):
        """Test creating Jira issue"""
        config = {
            'action': 'create_issue',
            'project': 'PROJ',
            'issue_type': 'Bug',
            'summary': 'Login button not responsive',
            'description': 'The login button does not respond to clicks',
            'priority': 'High',
            'components': ['Frontend'],
            'custom_fields': {}
        }
        node = JiraIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={
                'id': '10001',
                'key': 'PROJ-123',
                'self': 'https://jira.example.com/rest/api/2/issue/10001'
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['key'] == 'PROJ-123'
    
    @pytest.mark.asyncio
    async def test_search_jira_issues(self):
        """Test searching Jira issues"""
        config = {
            'action': 'search_issues',
            'jql': 'project = PROJ AND status = "In Progress"',
            'max_results': 50,
            'fields': ['summary', 'status', 'assignee']
        }
        node = JiraIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'total': 2,
                'issues': [
                    {
                        'key': 'PROJ-123',
                        'fields': {
                            'summary': 'Fix login',
                            'status': {'name': 'In Progress'}
                        }
                    },
                    {
                        'key': 'PROJ-124',
                        'fields': {
                            'summary': 'Update API',
                            'status': {'name': 'In Progress'}
                        }
                    }
                ]
            })
            
            mock_session.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['total'] == 2
            assert len(result['result']['issues']) == 2


class TestEmailIntegrationNode:
    """Test Email Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = EmailIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "email_integration"
        assert definition.name == "Email Integration"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_send_email_smtp(self):
        """Test sending email via SMTP"""
        config = {
            'provider': 'smtp',
            'to': ['recipient@example.com'],
            'subject': 'Test Email',
            'body': 'This is a test email',
            'html': '<h1>Test Email</h1>',
            'smtp_config': {
                'host': 'smtp.gmail.com',
                'port': 587,
                'secure': True
            }
        }
        node = EmailIntegrationNode('test', config)
        
        with patch('aiosmtplib.SMTP') as mock_smtp:
            mock_smtp_instance = AsyncMock()
            mock_smtp_instance.send_message = AsyncMock()
            mock_smtp.return_value = mock_smtp_instance
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert 'result' in result
            assert result['result']['sent'] is True
    
    @pytest.mark.asyncio
    async def test_send_email_with_attachments(self):
        """Test sending email with attachments"""
        config = {
            'provider': 'smtp',
            'to': ['user@example.com'],
            'subject': 'Report',
            'body': 'Please find attached report',
            'attachments': [
                {
                    'filename': 'report.pdf',
                    'content': 'base64_encoded_content',
                    'content_type': 'application/pdf'
                }
            ]
        }
        node = EmailIntegrationNode('test', config)
        
        with patch('aiosmtplib.SMTP') as mock_smtp:
            mock_smtp_instance = AsyncMock()
            mock_smtp_instance.send_message = AsyncMock()
            mock_smtp.return_value = mock_smtp_instance
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['sent'] is True


class TestSalesforceIntegrationNode:
    """Test Salesforce Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = SalesforceIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "salesforce_integration"
        assert definition.name == "Salesforce Integration"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_create_salesforce_record(self):
        """Test creating Salesforce record"""
        config = {
            'action': 'create_record',
            'object': 'Contact',
            'fields': {
                'FirstName': 'John',
                'LastName': 'Doe',
                'Email': 'john.doe@example.com',
                'Phone': '+1234567890'
            }
        }
        node = SalesforceIntegrationNode('test', config)
        
        with patch('simple_salesforce.Salesforce') as mock_sf:
            mock_sf_instance = MagicMock()
            mock_sf_instance.Contact.create.return_value = {
                'id': '003XX000004TMM2',
                'success': True
            }
            mock_sf.return_value = mock_sf_instance
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['success'] is True
            assert result['result']['id'] == '003XX000004TMM2'
    
    @pytest.mark.asyncio
    async def test_query_salesforce_records(self):
        """Test querying Salesforce records"""
        config = {
            'action': 'query',
            'soql': "SELECT Id, Name, Email FROM Contact WHERE CreatedDate = TODAY",
            'include_deleted': False
        }
        node = SalesforceIntegrationNode('test', config)
        
        with patch('simple_salesforce.Salesforce') as mock_sf:
            mock_sf_instance = MagicMock()
            mock_sf_instance.query.return_value = {
                'totalSize': 2,
                'records': [
                    {'Id': '003XX001', 'Name': 'Alice', 'Email': 'alice@example.com'},
                    {'Id': '003XX002', 'Name': 'Bob', 'Email': 'bob@example.com'}
                ]
            }
            mock_sf.return_value = mock_sf_instance
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['totalSize'] == 2
            assert len(result['result']['records']) == 2


class TestNotionIntegrationNode:
    """Test Notion Integration node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = NotionIntegrationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "notion_integration"
        assert definition.name == "Notion Integration"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_create_notion_page(self):
        """Test creating Notion page"""
        config = {
            'action': 'create_page',
            'parent_id': 'database_id_123',
            'properties': {
                'Name': {'title': [{'text': {'content': 'New Task'}}]},
                'Status': {'select': {'name': 'In Progress'}},
                'Due Date': {'date': {'start': '2024-01-15'}}
            }
        }
        node = NotionIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'id': 'page_id_456',
                'created_time': '2024-01-01T12:00:00Z',
                'url': 'https://notion.so/page_id_456'
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['result']['id'] == 'page_id_456'
    
    @pytest.mark.asyncio
    async def test_query_notion_database(self):
        """Test querying Notion database"""
        config = {
            'action': 'query_database',
            'database_id': 'db_123',
            'filter': {
                'property': 'Status',
                'select': {
                    'equals': 'Done'
                }
            },
            'sorts': [
                {
                    'property': 'Created',
                    'direction': 'descending'
                }
            ]
        }
        node = NotionIntegrationNode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'results': [
                    {'id': 'page1', 'properties': {'Name': {'title': [{'text': {'content': 'Task 1'}}]}}},
                    {'id': 'page2', 'properties': {'Name': {'title': [{'text': {'content': 'Task 2'}}]}}}
                ],
                'has_more': False
            })
            
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert len(result['result']['results']) == 2


class TestGenericAPINode:
    """Test Generic API node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = GenericAPINode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "generic_api"
        assert definition.name == "Generic API"
        assert definition.category.value == "integration"
    
    @pytest.mark.asyncio
    async def test_rest_api_call(self):
        """Test generic REST API call"""
        config = {
            'base_url': 'https://api.service.com',
            'endpoint': '/v1/users',
            'method': 'POST',
            'auth_type': 'bearer',
            'auth_config': {
                'token': 'secret123'
            },
            'headers': {
                'X-Custom-Header': 'value'
            },
            'body_type': 'json',
            'body': {
                'name': 'Test User',
                'email': 'test@example.com'
            }
        }
        node = GenericAPINode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={
                'id': 'user123',
                'name': 'Test User',
                'created': True
            })
            
            mock_session.return_value.__aenter__.return_value.request = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['response']['status'] == 201
            assert result['response']['data']['created'] is True
    
    @pytest.mark.asyncio
    async def test_graphql_api_call(self):
        """Test GraphQL API call"""
        config = {
            'base_url': 'https://api.graphql.com',
            'endpoint': '/graphql',
            'method': 'POST',
            'body_type': 'graphql',
            'graphql_query': '''
                query GetUser($id: ID!) {
                    user(id: $id) {
                        id
                        name
                        email
                    }
                }
            ''',
            'graphql_variables': {
                'id': '123'
            }
        }
        node = GenericAPINode('test', config)
        
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'data': {
                    'user': {
                        'id': '123',
                        'name': 'John Doe',
                        'email': 'john@example.com'
                    }
                }
            })
            
            mock_session.return_value.__aenter__.return_value.request = AsyncMock(
                return_value=mock_response
            )
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['response']['data']['data']['user']['name'] == 'John Doe'
    
    @pytest.mark.asyncio
    async def test_oauth2_authentication(self):
        """Test OAuth2 authentication"""
        config = {
            'base_url': 'https://api.oauth.com',
            'endpoint': '/profile',
            'method': 'GET',
            'auth_type': 'oauth2',
            'auth_config': {
                'client_id': 'client123',
                'client_secret': 'secret456',
                'token_url': 'https://api.oauth.com/token',
                'scope': 'read:profile'
            }
        }
        node = GenericAPINode('test', config)
        
        # Mock token exchange
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock token response
            mock_token_response = AsyncMock()
            mock_token_response.status = 200
            mock_token_response.json = AsyncMock(return_value={
                'access_token': 'access_token_123',
                'token_type': 'Bearer'
            })
            
            # Mock API response
            mock_api_response = AsyncMock()
            mock_api_response.status = 200
            mock_api_response.json = AsyncMock(return_value={
                'id': 'user123',
                'email': 'user@example.com'
            })
            
            # Setup mock session
            mock_post = AsyncMock(return_value=mock_token_response)
            mock_get = AsyncMock(return_value=mock_api_response)
            
            mock_session_instance = AsyncMock()
            mock_session_instance.post = mock_post
            mock_session_instance.get = mock_get
            mock_session_instance.request = mock_get
            
            mock_session.return_value.__aenter__.return_value = mock_session_instance
            mock_token_response.__aenter__ = AsyncMock(return_value=mock_token_response)
            mock_token_response.__aexit__ = AsyncMock(return_value=None)
            mock_api_response.__aenter__ = AsyncMock(return_value=mock_api_response)
            mock_api_response.__aexit__ = AsyncMock(return_value=None)
            
            context = {'inputs': {'trigger': {}}}
            result = await node.execute(context)
            
            assert result['response']['status'] == 200
            assert result['response']['data']['email'] == 'user@example.com'


class TestIntegrationNodeIntegration:
    """Test integration node integration scenarios"""
    
    def test_all_integration_nodes_registered(self):
        """Ensure all integration nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        integration_nodes = [
            'database', 'slack_integration', 'github_integration',
            'jira_integration', 'email_integration', 'salesforce_integration',
            'notion_integration', 'generic_api'
        ]
        
        for node_id in integration_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_integration_node_categories(self):
        """Test all integration nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        integration_nodes = [
            'database', 'slack_integration', 'github_integration',
            'jira_integration', 'email_integration', 'salesforce_integration',
            'notion_integration', 'generic_api'
        ]
        
        for node_id in integration_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.INTEGRATION
    
    @pytest.mark.asyncio
    async def test_integration_error_handling(self):
        """Test that all integration nodes handle errors properly"""
        from nodes.base import get_node_class
        
        integration_nodes = [
            'database', 'slack_integration', 'github_integration',
            'jira_integration', 'email_integration', 'salesforce_integration',
            'notion_integration', 'generic_api'
        ]
        
        for node_id in integration_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            
            # All integration nodes should have error output
            output_ids = [o.id for o in definition.outputs]
            assert 'error' in output_ids, f"{node_id} should have error output"