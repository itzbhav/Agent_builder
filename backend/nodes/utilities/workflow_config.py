"""
Workflow Configuration Nodes
===========================
Nodes for configuring workflow behavior, including routing rules.
"""

from typing import Dict, Any, List
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class WorkflowConfigNode(BaseNode):
    """Configure workflow behavior including routing rules"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="workflow_config",
            name="Workflow Config",
            category=NodeCategory.UTILITY,
            description="Configure workflow behavior and routing rules",
            icon="▶️",
            inputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="any",
                    required=True,
                    description="Trigger to start configuration"
                )
            ],
            outputs=[
                NodePort(
                    id="config",
                    name="Configuration",
                    type="object",
                    description="Workflow configuration"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "routing_rules": {
                            "type": "array",
                            "title": "Routing Rules",
                            "description": "Define custom routing rules for this workflow",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "node_id": {
                                        "type": "string",
                                        "title": "Node ID",
                                        "description": "ID of the node to configure"
                                    },
                                    "handles_routes": {
                                        "type": "array",
                                        "title": "Handles Routes",
                                        "description": "List of routes this node should handle",
                                        "items": {"type": "string"}
                                    },
                                    "route_patterns": {
                                        "type": "array",
                                        "title": "Route Patterns",
                                        "description": "Regex patterns for routes to handle",
                                        "items": {"type": "string"}
                                    }
                                },
                                "required": ["node_id"]
                            }
                        },
                        "edge_metadata": {
                            "type": "array",
                            "title": "Edge Metadata",
                            "description": "Additional metadata for edges",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "edge_id": {"type": "string"},
                                    "route": {"type": "string"},
                                    "intent": {"type": "string"},
                                    "condition": {"type": "string"}
                                }
                            }
                        },
                        "node_aliases": {
                            "type": "object",
                            "title": "Node Aliases",
                            "description": "Map node IDs to semantic names",
                            "additionalProperties": {"type": "string"}
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Apply workflow configuration"""
        routing_rules = self.config.get('routing_rules', [])
        edge_metadata = self.config.get('edge_metadata', [])
        node_aliases = self.config.get('node_aliases', {})
        
        # Store configuration in workflow state for runtime to use
        if 'workflow_state' in context:
            state = context['workflow_state']
            state.variables['_workflow_routing_rules'] = routing_rules
            state.variables['_workflow_edge_metadata'] = edge_metadata
            state.variables['_workflow_node_aliases'] = node_aliases
        
        return {
            'routing_rules': routing_rules,
            'edge_metadata': edge_metadata,
            'node_aliases': node_aliases,
            'configured': True
        }
    
    def generate_code(self, language: str = "python") -> str:
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Configure workflow behavior"""
    return {{
        'routing_rules': {self.config.get('routing_rules', [])},
        'edge_metadata': {self.config.get('edge_metadata', [])},
        'node_aliases': {self.config.get('node_aliases', {})},
        'configured': True
    }}
'''


class RouteMetadataNode(BaseNode):
    """Attach routing metadata to data flowing through workflow"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="route_metadata",
            name="Route Metadata",
            category=NodeCategory.UTILITY,
            description="Attach routing metadata to data",
            icon="▶️",
            inputs=[
                NodePort(
                    id="data",
                    name="Data",
                    type="any",
                    required=True,
                    description="Data to attach metadata to"
                )
            ],
            outputs=[
                NodePort(
                    id="data_with_metadata",
                    name="Data with Metadata",
                    type="any",
                    description="Data with routing metadata attached"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "route": {
                            "type": "string",
                            "title": "Route",
                            "description": "Route identifier for this data path"
                        },
                        "intent": {
                            "type": "string",
                            "title": "Intent",
                            "description": "Intent associated with this route"
                        },
                        "priority": {
                            "type": "number",
                            "title": "Priority",
                            "description": "Routing priority (higher = more important)",
                            "minimum": 0,
                            "maximum": 100,
                            "default": 50
                        },
                        "metadata": {
                            "type": "object",
                            "title": "Additional Metadata",
                            "description": "Any additional routing metadata",
                            "additionalProperties": True
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Attach routing metadata to data"""
        inputs = context.get('inputs', {})
        data = inputs.get('data', {})
        
        # Create metadata object
        routing_metadata = {
            'route': self.config.get('route', ''),
            'intent': self.config.get('intent', ''),
            'priority': self.config.get('priority', 50),
            **self.config.get('metadata', {})
        }
        
        # Attach metadata based on data type
        if isinstance(data, dict):
            result = {
                **data,
                '_routing_metadata': routing_metadata
            }
        else:
            result = {
                'data': data,
                '_routing_metadata': routing_metadata
            }
        
        return result
    
    def generate_code(self, language: str = "python") -> str:
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Attach routing metadata"""
    routing_metadata = {{
        'route': '{self.config.get('route', '')}',
        'intent': '{self.config.get('intent', '')}',
        'priority': {self.config.get('priority', 50)},
        **{self.config.get('metadata', {})}
    }}
    
    if isinstance(input_data, dict):
        return {{**input_data, '_routing_metadata': routing_metadata}}
    else:
        return {{'data': input_data, '_routing_metadata': routing_metadata}}
'''