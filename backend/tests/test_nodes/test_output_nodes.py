"""
Unit tests for Output nodes
"""

import pytest
from nodes.core.response import ResponseNode
from nodes.automation.notification import NotificationNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestResponseNode:
    """Test Response node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ResponseNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "response"
        assert definition.name == "Response"
        assert definition.category.value == "output"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "data"
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "response"
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = ResponseNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'format' in properties
        assert properties['format']['enum'] == ['json', 'xml', 'text', 'html']
        assert 'status_code' in properties
        assert 'headers' in properties
        assert 'transform' in properties
    
    @pytest.mark.asyncio
    async def test_json_response(self):
        """Test JSON response formatting"""
        config = {
            'format': 'json',
            'status_code': 200,
            'headers': {
                'Content-Type': 'application/json',
                'X-Custom-Header': 'test'
            }
        }
        node = ResponseNode('test', config)
        
        context = {
            'inputs': {
                'data': {
                    'users': [
                        {'id': 1, 'name': 'Alice'},
                        {'id': 2, 'name': 'Bob'}
                    ],
                    'total': 2
                }
            }
        }
        
        result = await node.execute(context)
        
        assert 'response' in result
        response = result['response']
        assert response['status_code'] == 200
        assert response['headers']['Content-Type'] == 'application/json'
        assert response['headers']['X-Custom-Header'] == 'test'
        assert response['body']['users'][0]['name'] == 'Alice'
        assert response['body']['total'] == 2
    
    @pytest.mark.asyncio
    async def test_response_transformation(self):
        """Test response transformation"""
        config = {
            'format': 'json',
            'status_code': 201,
            'transform': {
                'success': True,
                'data': '{{input}}',
                'timestamp': '{{now}}',
                'count': '{{input.length}}'
            }
        }
        node = ResponseNode('test', config)
        
        context = {
            'inputs': {
                'data': ['item1', 'item2', 'item3']
            }
        }
        
        result = await node.execute(context)
        
        response_body = result['response']['body']
        assert response_body['success'] is True
        assert response_body['data'] == ['item1', 'item2', 'item3']
        assert 'timestamp' in response_body  # Should have current time
        assert response_body['count'] == 3
    
    @pytest.mark.asyncio
    async def test_text_response(self):
        """Test text response formatting"""
        config = {
            'format': 'text',
            'status_code': 200,
            'headers': {
                'Content-Type': 'text/plain'
            }
        }
        node = ResponseNode('test', config)
        
        context = {
            'inputs': {
                'data': 'Hello, World!'
            }
        }
        
        result = await node.execute(context)
        
        assert result['response']['headers']['Content-Type'] == 'text/plain'
        assert result['response']['body'] == 'Hello, World!'
    
    @pytest.mark.asyncio
    async def test_html_response(self):
        """Test HTML response formatting"""
        config = {
            'format': 'html',
            'status_code': 200,
            'headers': {
                'Content-Type': 'text/html'
            },
            'transform': {
                'html': '<h1>{{title}}</h1><p>{{content}}</p>'
            }
        }
        node = ResponseNode('test', config)
        
        context = {
            'inputs': {
                'data': {
                    'title': 'Welcome',
                    'content': 'This is a test page'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['response']['headers']['Content-Type'] == 'text/html'
        assert '<h1>Welcome</h1>' in result['response']['body']['html']
        assert '<p>This is a test page</p>' in result['response']['body']['html']
    
    @pytest.mark.asyncio
    async def test_error_response(self):
        """Test error response formatting"""
        config = {
            'format': 'json',
            'status_code': 404,
            'headers': {
                'Content-Type': 'application/json'
            },
            'transform': {
                'error': {
                    'code': 'NOT_FOUND',
                    'message': '{{message}}'
                }
            }
        }
        node = ResponseNode('test', config)
        
        context = {
            'inputs': {
                'data': {
                    'message': 'Resource not found'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['response']['status_code'] == 404
        assert result['response']['body']['error']['code'] == 'NOT_FOUND'
        assert result['response']['body']['error']['message'] == 'Resource not found'
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'format': 'json',
            'status_code': 200,
            'transform': {
                'result': '{{data}}'
            }
        }
        node = ResponseNode('test', config)
        
        code = node.generate_code()
        assert 'def test(input_data, context):' in code
        assert 'format_response' in code
        assert '"format": "json"' in code
        assert 'status_code": 200' in code


class TestNotificationNode:
    """Test Notification node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = NotificationNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "notification"
        assert definition.name == "Notification"
        assert definition.category.value == "output"
        assert len(definition.inputs) == 1
        assert definition.inputs[0].id == "trigger"
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "result"
    
    def test_config_schema(self):
        """Test configuration schema"""
        node = NotificationNode('test', {})
        definition = node.get_definition()
        
        schema = definition.config.schema
        properties = schema['properties']
        
        assert 'channel' in properties
        assert 'email' in properties['channel']['enum']
        assert 'slack' in properties['channel']['enum']
        assert 'webhook' in properties['channel']['enum']
        assert 'template' in properties
        assert 'recipients' in properties
        assert 'priority' in properties
    
    @pytest.mark.asyncio
    async def test_email_notification(self):
        """Test email notification"""
        config = {
            'channel': 'email',
            'recipients': ['user@example.com', 'admin@example.com'],
            'template': 'alert_template',
            'subject': 'Test Alert',
            'priority': 'high'
        }
        node = NotificationNode('test', config)
        
        context = {
            'inputs': {
                'trigger': {
                    'alert_type': 'system',
                    'message': 'System maintenance required',
                    'severity': 'high'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert 'result' in result
        assert result['result']['channel'] == 'email'
        assert result['result']['recipients'] == ['user@example.com', 'admin@example.com']
        assert result['result']['priority'] == 'high'
        assert result['result']['data']['alert_type'] == 'system'
    
    @pytest.mark.asyncio
    async def test_slack_notification(self):
        """Test Slack notification"""
        config = {
            'channel': 'slack',
            'slack_channel': '#alerts',
            'template': 'slack_alert',
            'priority': 'normal',
            'mentions': ['@oncall']
        }
        node = NotificationNode('test', config)
        
        context = {
            'inputs': {
                'trigger': {
                    'event': 'deployment_complete',
                    'environment': 'production',
                    'version': '2.1.0'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['result']['channel'] == 'slack'
        assert result['result']['slack_channel'] == '#alerts'
        assert result['result']['mentions'] == ['@oncall']
        assert result['result']['data']['event'] == 'deployment_complete'
    
    @pytest.mark.asyncio
    async def test_webhook_notification(self):
        """Test webhook notification"""
        config = {
            'channel': 'webhook',
            'webhook_url': 'https://api.example.com/notifications',
            'webhook_method': 'POST',
            'webhook_headers': {
                'X-API-Key': 'secret123'
            },
            'retry_on_failure': True
        }
        node = NotificationNode('test', config)
        
        context = {
            'inputs': {
                'trigger': {
                    'notification_id': '12345',
                    'type': 'alert',
                    'data': {'sensor': 'temp01', 'value': 85}
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['result']['channel'] == 'webhook'
        assert result['result']['webhook_url'] == 'https://api.example.com/notifications'
        assert result['result']['retry_on_failure'] is True
    
    @pytest.mark.asyncio
    async def test_sms_notification(self):
        """Test SMS notification"""
        config = {
            'channel': 'sms',
            'recipients': ['+1234567890', '+0987654321'],
            'template': 'sms_alert',
            'priority': 'urgent'
        }
        node = NotificationNode('test', config)
        
        context = {
            'inputs': {
                'trigger': {
                    'alert': 'Server down',
                    'server': 'web-01'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert result['result']['channel'] == 'sms'
        assert len(result['result']['recipients']) == 2
        assert result['result']['priority'] == 'urgent'
    
    @pytest.mark.asyncio
    async def test_template_rendering(self):
        """Test notification template rendering"""
        config = {
            'channel': 'email',
            'recipients': ['ops@example.com'],
            'template': 'custom_template',
            'template_data': {
                'title': '{{event_type}} Alert',
                'body': 'Event {{event_name}} occurred at {{timestamp}}'
            }
        }
        node = NotificationNode('test', config)
        
        context = {
            'inputs': {
                'trigger': {
                    'event_type': 'Security',
                    'event_name': 'unauthorized_access',
                    'timestamp': '2024-01-01 12:00:00'
                }
            }
        }
        
        result = await node.execute(context)
        
        template_data = result['result']['template_data']
        assert template_data['title'] == 'Security Alert'
        assert 'unauthorized_access' in template_data['body']
        assert '2024-01-01 12:00:00' in template_data['body']
    
    @pytest.mark.asyncio
    async def test_priority_levels(self):
        """Test different priority levels"""
        priority_levels = ['low', 'normal', 'high', 'urgent']
        
        for priority in priority_levels:
            config = {
                'channel': 'email',
                'recipients': ['test@example.com'],
                'priority': priority
            }
            node = NotificationNode('test', config)
            
            result = await node.execute({
                'inputs': {'trigger': {'test': True}}
            })
            
            assert result['result']['priority'] == priority
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'channel': 'slack',
            'slack_channel': '#general',
            'template': 'notification'
        }
        node = NotificationNode('test', config)
        
        code = node.generate_code()
        assert 'def test(input_data, context):' in code
        assert 'send_notification' in code
        assert '"channel": "slack"' in code
        assert '"slack_channel": "#general"' in code


class TestOutputNodeIntegration:
    """Test output node integration scenarios"""
    
    def test_all_output_nodes_registered(self):
        """Ensure all output nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        output_nodes = ['response', 'notification']
        for node_id in output_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_output_node_categories(self):
        """Test all output nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        output_nodes = ['response', 'notification']
        for node_id in output_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.OUTPUT
    
    @pytest.mark.asyncio
    async def test_response_after_processing(self):
        """Test response node after data processing"""
        # Simulate a common pattern: process data -> format response
        
        response_node = ResponseNode('response', {
            'format': 'json',
            'status_code': 200,
            'transform': {
                'success': True,
                'results': '{{processed_data}}',
                'metadata': {
                    'processed_at': '{{now}}',
                    'item_count': '{{processed_data.length}}'
                }
            }
        })
        
        # Simulate processed data from previous nodes
        context = {
            'inputs': {
                'data': {
                    'processed_data': [
                        {'id': 1, 'status': 'completed'},
                        {'id': 2, 'status': 'completed'}
                    ]
                }
            }
        }
        
        result = await response_node.execute(context)
        
        response_body = result['response']['body']
        assert response_body['success'] is True
        assert len(response_body['results']) == 2
        assert response_body['metadata']['item_count'] == 2
    
    @pytest.mark.asyncio
    async def test_notification_on_error(self):
        """Test notification node for error scenarios"""
        notification_node = NotificationNode('notify', {
            'channel': 'email',
            'recipients': ['admin@example.com'],
            'template': 'error_alert',
            'priority': 'high'
        })
        
        # Simulate error condition
        error_context = {
            'inputs': {
                'trigger': {
                    'error_type': 'database_connection_failed',
                    'error_message': 'Unable to connect to database',
                    'timestamp': '2024-01-01 12:00:00',
                    'severity': 'critical'
                }
            }
        }
        
        result = await notification_node.execute(error_context)
        
        assert result['result']['priority'] == 'high'
        assert result['result']['data']['severity'] == 'critical'