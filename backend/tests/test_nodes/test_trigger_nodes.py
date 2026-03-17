"""
Unit tests for Trigger nodes
"""

import pytest
from datetime import datetime
from nodes.core.http import HTTPEndpointNode
from nodes.automation.scheduler import ScheduleNode
from nodes.triggers.webhook_trigger import WebhookTriggerNode
from tests.conftest import assert_valid_node_definition, assert_node_output


class TestHTTPEndpointNode:
    """Test HTTP Endpoint node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = HTTPEndpointNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "http_endpoint"
        assert definition.name == "HTTP Endpoint"
        assert definition.category.value == "trigger"
        assert len(definition.inputs) == 0
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "request"
    
    def test_default_config(self):
        """Test default configuration"""
        node = HTTPEndpointNode('test', {})
        definition = node.get_definition()
        
        defaults = definition.config.defaults
        assert defaults['path'] == '/process'
        assert defaults['method'] == 'POST'
        assert defaults['auth']['type'] == 'none'
    
    @pytest.mark.asyncio
    async def test_execute_with_trigger_data(self):
        """Test execution with trigger data"""
        config = {
            'path': '/api/test',
            'method': 'POST'
        }
        node = HTTPEndpointNode('test', config)
        
        context = {
            'trigger_data': {
                'user_input': 'Hello world',
                'params': {'id': '123'},
                'headers': {'Authorization': 'Bearer token'}
            }
        }
        
        result = await node.execute(context)
        
        assert_node_output(result, ['request'])
        assert result['request']['body']['user_input'] == 'Hello world'
        assert result['request']['method'] == 'POST'
        assert result['request']['path'] == '/api/test'
    
    def test_code_generation(self):
        """Test code generation"""
        config = {
            'path': '/webhook',
            'method': 'GET'
        }
        node = HTTPEndpointNode('test', config)
        
        code = node.generate_code()
        assert '@app.route("/webhook", methods=["GET"])' in code
        assert 'async def test()' in code
        assert 'await agent.process_request(data)' in code


class TestScheduleNode:
    """Test Schedule Trigger node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = ScheduleNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "schedule"
        assert definition.name == "Schedule Trigger"
        assert definition.category.value == "trigger"
        assert len(definition.inputs) == 0
        assert len(definition.outputs) == 1
        assert definition.outputs[0].id == "trigger"
    
    def test_cron_config(self):
        """Test cron configuration"""
        config = {
            'cron': '*/5 * * * *',  # Every 5 minutes
            'timezone': 'America/New_York',
            'enabled': True
        }
        node = ScheduleNode('test', config)
        definition = node.get_definition()
        
        # Verify config schema includes cron fields
        properties = definition.config.schema['properties']
        assert 'cron' in properties
        assert 'timezone' in properties
        assert 'enabled' in properties
    
    @pytest.mark.asyncio
    async def test_execute(self):
        """Test schedule execution"""
        config = {
            'cron': '0 * * * *',
            'metadata': {'job': 'hourly_sync'}
        }
        node = ScheduleNode('test', config)
        
        context = {'trigger_data': {}}
        result = await node.execute(context)
        
        assert_node_output(result, ['trigger'])
        assert isinstance(result['trigger']['timestamp'], str)
        assert result['trigger']['schedule'] == '0 * * * *'
        assert result['trigger']['metadata']['job'] == 'hourly_sync'
    
    def test_code_generation(self):
        """Test code generation for scheduler"""
        config = {
            'cron': '0 0 * * *',  # Daily at midnight
            'timezone': 'UTC'
        }
        node = ScheduleNode('test', config)
        
        code = node.generate_code()
        assert 'schedule.every().day.at("00:00")' in code
        assert 'schedule_test()' in code


class TestWebhookTriggerNode:
    """Test Webhook Trigger node"""
    
    def test_node_definition(self):
        """Test node definition is valid"""
        node = WebhookTriggerNode('test', {})
        definition = node.get_definition()
        
        assert_valid_node_definition(definition)
        assert definition.id == "webhook_trigger"
        assert definition.name == "Webhook Trigger"
        assert definition.category.value == "trigger"
        assert len(definition.inputs) == 0
        assert len(definition.outputs) == 3
        
        output_ids = [o.id for o in definition.outputs]
        assert 'payload' in output_ids
        assert 'headers' in output_ids
        assert 'query' in output_ids
    
    def test_webhook_validation_config(self):
        """Test webhook validation configuration"""
        config = {
            'path': '/github-webhook',
            'method': 'POST',
            'secret': 'webhook_secret_123',
            'validation': {
                'enabled': True,
                'type': 'hmac_sha256'
            }
        }
        node = WebhookTriggerNode('test', config)
        
        definition = node.get_definition()
        schema = definition.config.schema['properties']
        
        assert 'secret' in schema
        assert 'validation' in schema
        assert schema['validation']['properties']['type']['enum'] == ['hmac_sha256', 'hmac_sha1', 'token']
    
    @pytest.mark.asyncio
    async def test_execute_with_webhook_data(self):
        """Test execution with webhook data"""
        config = {
            'path': '/stripe-webhook',
            'secret': 'whsec_test123'
        }
        node = WebhookTriggerNode('test', config)
        
        context = {
            'trigger_data': {
                'payload': {
                    'event': 'payment.succeeded',
                    'data': {'amount': 1000}
                },
                'headers': {
                    'X-Stripe-Signature': 'sig_123',
                    'Content-Type': 'application/json'
                },
                'query': {
                    'test': 'true'
                }
            }
        }
        
        result = await node.execute(context)
        
        assert_node_output(result, ['payload', 'headers', 'query'])
        assert result['payload']['event'] == 'payment.succeeded'
        assert result['headers']['X-Stripe-Signature'] == 'sig_123'
        assert result['query']['test'] == 'true'
    
    @pytest.mark.asyncio
    async def test_execute_with_validation(self):
        """Test webhook validation logic"""
        config = {
            'path': '/secure-webhook',
            'secret': 'test_secret',
            'validation': {
                'enabled': True,
                'type': 'token'
            }
        }
        node = WebhookTriggerNode('test', config)
        
        # Test with valid token
        context = {
            'trigger_data': {
                'headers': {
                    'X-Webhook-Token': 'test_secret'
                },
                'payload': {'data': 'test'}
            }
        }
        
        result = await node.execute(context)
        assert 'validated' in result
        assert result['validated'] is True
    
    def test_code_generation_with_validation(self):
        """Test code generation with validation"""
        config = {
            'path': '/github',
            'method': 'POST',
            'secret': 'github_secret',
            'validation': {
                'enabled': True,
                'type': 'hmac_sha256'
            }
        }
        node = WebhookTriggerNode('test', config)
        
        code = node.generate_code()
        assert '@app.route("/github", methods=["POST"])' in code
        assert 'validate_webhook_signature' in code
        assert 'hmac.new' in code


class TestTriggerNodeIntegration:
    """Test trigger node integration scenarios"""
    
    def test_all_trigger_nodes_registered(self):
        """Ensure all trigger nodes are registered"""
        from nodes.base import NODE_REGISTRY
        
        trigger_nodes = ['http_endpoint', 'schedule', 'webhook_trigger']
        for node_id in trigger_nodes:
            assert node_id in NODE_REGISTRY
    
    def test_trigger_node_categories(self):
        """Test all trigger nodes have correct category"""
        from nodes.base import get_node_class, NodeCategory
        
        trigger_nodes = ['http_endpoint', 'schedule', 'webhook_trigger']
        for node_id in trigger_nodes:
            node_class = get_node_class(node_id)
            instance = node_class('test', {})
            definition = instance.get_definition()
            assert definition.category == NodeCategory.TRIGGER