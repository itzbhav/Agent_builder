"""
Pytest configuration and fixtures for AgentBuilder tests
"""

import pytest
import sys
import os
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# Common test fixtures

@pytest.fixture
def sample_workflow():
    """Sample workflow for testing"""
    return {
        "id": "test-workflow",
        "name": "Test Workflow",
        "description": "A test workflow",
        "nodes": [
            {
                "id": "trigger",
                "type": "http_endpoint",
                "config": {
                    "path": "/test",
                    "method": "POST"
                }
            },
            {
                "id": "response",
                "type": "response",
                "config": {
                    "format": "json"
                }
            }
        ],
        "edges": [
            {"source": "trigger", "target": "response"}
        ]
    }

@pytest.fixture
def node_context():
    """Common context for node execution"""
    return {
        "execution_id": "test-exec-123",
        "workflow_id": "test-workflow",
        "variables": {},
        "trigger_data": {
            "user_input": "test input"
        },
        "inputs": {}
    }

@pytest.fixture
def mock_http_response():
    """Mock HTTP response for testing"""
    class MockResponse:
        def __init__(self, status=200, data=None):
            self.status = status
            self.headers = {"Content-Type": "application/json"}
            self._data = data or {"success": True}
        
        async def json(self):
            return self._data
        
        async def text(self):
            return str(self._data)
    
    return MockResponse

@pytest.fixture
def test_config():
    """Test configuration"""
    return {
        "test_mode": True,
        "timeout": 5000,
        "max_retries": 1
    }

# Async test support
pytest_plugins = ['pytest_asyncio']

# Test utilities

def create_node_instance(node_type, config=None):
    """Helper to create node instances"""
    from nodes.base import get_node_class
    
    node_class = get_node_class(node_type)
    if not node_class:
        raise ValueError(f"Unknown node type: {node_type}")
    
    return node_class('test-node', config or {})

def assert_node_output(output, expected_keys):
    """Assert node output contains expected keys"""
    for key in expected_keys:
        assert key in output, f"Expected key '{key}' not found in output"

def assert_valid_node_definition(definition):
    """Assert node definition is valid"""
    assert definition.id
    assert definition.name
    assert definition.category
    assert definition.description
    assert isinstance(definition.inputs, list)
    assert isinstance(definition.outputs, list)
    assert definition.config
    assert definition.config.schema