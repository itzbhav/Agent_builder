"""
Base Node System
================
Core node types and base classes for the visual workflow system.
"""

from typing import Dict, Any, List, Optional, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import json
import datetime
import logging
import traceback
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from utils.logger import get_node_logger, NodeExecutionLogger, log_node_input, log_node_output, log_node_config
except ImportError:
    # Fallback if logger not available
    logging.basicConfig(level=logging.INFO)
    def get_node_logger(node_id, node_type):
        return logging.getLogger(f"node.{node_type}.{node_id}")
    
    class NodeExecutionLogger:
        def __init__(self, logger, node_id, operation):
            self.logger = logger
            self.node_id = node_id
            self.operation = operation
        def __enter__(self):
            self.logger.info(f"Starting {self.operation} for {self.node_id}")
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type:
                self.logger.error(f"Failed {self.operation} for {self.node_id}: {exc_val}")
            else:
                self.logger.info(f"Completed {self.operation} for {self.node_id}")
            return False
    
    def log_node_input(logger, node_id, inputs):
        logger.debug(f"Node {node_id} inputs: {inputs}")
    
    def log_node_output(logger, node_id, outputs):
        logger.debug(f"Node {node_id} outputs: {outputs}")
    
    def log_node_config(logger, node_id, config):
        logger.debug(f"Node {node_id} config: {config}")


@dataclass
class Field:
    """Configuration field definition for node schemas"""
    type: str
    description: str = ""
    required: bool = False
    default: Any = None
    enum: Optional[List[str]] = None
    minimum: Optional[Union[int, float]] = None
    maximum: Optional[Union[int, float]] = None
    format: Optional[str] = None
    items: Optional[Dict[str, Any]] = None


class NodeCategory(Enum):
    """Categories of nodes available in the system"""
    TRIGGER = "trigger"
    ACTION = "action"
    LOGIC = "logic"
    TRANSFORM = "transform"
    INTEGRATION = "integration"
    OUTPUT = "output"
    UTILITY = "utility"
    AGENT_CORE = "agent_core"


@dataclass
class NodePort:
    """Represents an input or output port on a node"""
    id: str
    name: str
    type: str  # data type that flows through this port
    required: bool = False
    multiple: bool = False  # Can accept multiple connections
    description: str = ""


@dataclass
class NodeConfig:
    """Configuration schema for a node"""
    schema: Dict[str, Any]  # JSON Schema
    defaults: Dict[str, Any] = field(default_factory=dict)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)  # Additional metadata like handles_intents


@dataclass
class NodeDefinition:
    """Complete definition of a node type"""
    id: str
    name: str
    category: NodeCategory
    description: str
    icon: str
    inputs: List[NodePort]
    outputs: List[NodePort]
    config: NodeConfig
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category.value,
            'description': self.description,
            'icon': self.icon,
            'inputs': [
                {
                    'id': p.id,
                    'name': p.name,
                    'type': p.type,
                    'required': p.required,
                    'multiple': p.multiple,
                    'description': p.description
                }
                for p in self.inputs
            ],
            'outputs': [
                {
                    'id': p.id,
                    'name': p.name,
                    'type': p.type,
                    'description': p.description
                }
                for p in self.outputs
            ],
            'config': {
                'schema': self.config.schema,
                'defaults': self.config.defaults,
                'examples': self.config.examples
            }
        }


class BaseNode(ABC):
    """
    Base class for all node implementations.
    This is used during workflow execution and agent generation.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        self.node_id = node_id
        self.config = config
        self.inputs: Dict[str, Any] = {}
        self.outputs: Dict[str, Any] = {}
        
        # Setup logging for this node
        node_type = self.__class__.__name__.replace('Node', '').lower()
        self.logger = get_node_logger(node_id, node_type)
        
        # Log initialization
        self.logger.info(f"Initializing node {node_id} of type {node_type}")
        log_node_config(self.logger, node_id, config)
        
    @abstractmethod
    def get_definition(self) -> NodeDefinition:
        """Get the node definition"""
        pass
    
    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the node logic"""
        pass
    
    async def execute_with_logging(self, context: Dict[str, Any]) -> Any:
        """Execute the node with comprehensive logging"""
        with NodeExecutionLogger(self.logger, self.node_id, "execution") as exec_logger:
            try:
                # Log inputs
                inputs = context.get('inputs', {})
                log_node_input(self.logger, self.node_id, inputs)
                
                # Execute the actual node logic
                result = await self.execute(context)
                
                # Log outputs
                log_node_output(self.logger, self.node_id, result if isinstance(result, dict) else {'result': result})
                
                return result
                
            except Exception as e:
                self.logger.error(f"Node {self.node_id} execution failed: {str(e)}")
                self.logger.debug(f"Traceback: {traceback.format_exc()}")
                
                # Return error in a structured format
                return {
                    'error': str(e),
                    'node_id': self.node_id,
                    'traceback': traceback.format_exc()
                }
    
    @abstractmethod
    def generate_code(self, language: str = "python") -> str:
        """Generate code for this node (used in agent generation)"""
        pass
    
    def set_input(self, port_id: str, value: Any) -> None:
        """Set input value for a port"""
        self.logger.debug(f"Setting input '{port_id}' = {str(value)[:100]}...")
        self.inputs[port_id] = value
    
    def get_output(self, port_id: str) -> Any:
        """Get output value from a port"""
        value = self.outputs.get(port_id)
        self.logger.debug(f"Getting output '{port_id}' = {str(value)[:100]}...")
        return value
    
    def validate_config(self) -> bool:
        """Validate node configuration against schema"""
        try:
            # Import unified validator
            from core.unified_validator import unified_validator
            
            # Create node data structure
            node_data = {
                'id': self.node_id,
                'type': self.__class__.__name__.replace('Node', '').lower(),
                'data': {'config': self.config}
            }
            
            # Validate using unified validator
            result = unified_validator.validate_node_config(node_data)
            
            # Log any validation errors
            if not result.is_valid:
                for error in result.errors:
                    self.logger.warning(f"Config validation error: {error.message}")
            
            return result.is_valid
            
        except Exception as e:
            self.logger.error(f"Config validation failed: {e}")
            return False
    
    def get_dependencies(self) -> List[str]:
        """Get list of dependencies required by this node"""
        return []


def import_node(module_path: str, class_name: str):
    """Import a node class dynamically"""
    try:
        module = __import__(module_path, fromlist=[class_name])
        return getattr(module, class_name)
    except (ImportError, AttributeError) as e:
        raise ImportError(f"Could not import {class_name} from {module_path}: {e}")


# Node Registry - Updated to use modular imports
NODE_REGISTRY = {
    # Core HTTP/Network
    'http_endpoint': lambda: import_node('nodes.core.http', 'HTTPEndpointNode'),
    'http_request': lambda: import_node('nodes.core.http', 'HTTPRequestNode'),
    'generic_api': lambda: import_node('nodes.integrations.generic_api', 'GenericAPINode'),
    
    # Core Logic
    'conditional': lambda: import_node('nodes.core.logic', 'ConditionalNode'),
    'loop': lambda: import_node('nodes.core.logic', 'LoopNode'),
    'try_catch': lambda: import_node('nodes.core.logic', 'TryCatchNode'),
    
    # Core Data Processing
    'map_data': lambda: import_node('nodes.core.data', 'MapDataNode'),
    'filter': lambda: import_node('nodes.core.data', 'FilterNode'),
    'aggregate': lambda: import_node('nodes.core.data', 'AggregateNode'),
    
    # Core Database & Response
    'database': lambda: import_node('nodes.core.database', 'DatabaseNode'),
    'response': lambda: import_node('nodes.core.response', 'ResponseNode'),
    'response_formatter': lambda: import_node('nodes.core.response', 'ResponseFormatterNode'),
    
    # Integrations
    'jira_integration': lambda: import_node('nodes.integrations.jira', 'JiraIntegrationNode'),
    'slack_integration': lambda: import_node('nodes.integrations.slack', 'SlackIntegrationNode'),
    #'slack_advanced_integration': lambda: import_node('nodes.integrations.slack_advanced', 'SlackAdvancedIntegrationNode'),
    'salesforce_integration': lambda: import_node('nodes.integrations.salesforce', 'SalesforceIntegrationNode'),
    'github_integration': lambda: import_node('nodes.integrations.github', 'GitHubIntegrationNode'),
    'email_integration': lambda: import_node('nodes.integrations.email', 'EmailIntegrationNode'),
    'notion_integration': lambda: import_node('nodes.integrations.notion', 'NotionIntegrationNode'),
    'razorpay_integration': lambda: import_node('nodes.integrations.razorpay', 'RazorpayIntegrationNode'),
    
    # AI/Agent
    'llm_intent_processor': lambda: import_node('nodes.ai.llm', 'LLMIntentProcessorNode'),
    'rag_retriever': lambda: import_node('nodes.ai.rag', 'RAGRetrieverNode'),
    'task_decomposer': lambda: import_node('nodes.ai.task_decomposer', 'TaskDecomposerNode'),
    'intent_router': lambda: import_node('nodes.ai.routing', 'IntentRouterNode'),
    'tool_router': lambda: import_node('nodes.ai.routing', 'ToolRouterNode'),
    'smart_agent': lambda: import_node('nodes.agent_core.smart_agent', 'SmartAgentNode'),
    'dspy_smart_agent': lambda: import_node('nodes.agent_core.dspy_smart_agent', 'DSPySmartAgentNode'),
    'short_term_memory': lambda: import_node('nodes.agent_core.short_term_memory', 'ShortTermMemoryNode'),
    
    # Automation
    'schedule': lambda: import_node('nodes.automation.scheduler', 'ScheduleNode'),
    'notification': lambda: import_node('nodes.automation.notification', 'NotificationNode'),
    # ARCHIVED: 'code_execution': lambda: import_node('nodes.automation.code_execution', 'CodeExecutionNode'),
    
    # Utilities
    'context_manager': lambda: import_node('nodes.utilities.context', 'ContextManagerNode'),
    'field_mapper': lambda: import_node('nodes.utilities.field_mapper', 'FieldMapperNode'),
    'orggpt_adapter': lambda: import_node('nodes.utilities.orggpt_adapter', 'OrgGPTAdapterNode'),
    # ARCHIVED: 'workflow_config': lambda: import_node('nodes.utilities.workflow_config', 'WorkflowConfigNode'),
    # ARCHIVED: 'route_metadata': lambda: import_node('nodes.utilities.workflow_config', 'RouteMetadataNode'),
    'error_context': lambda: import_node('nodes.utilities.error_context', 'ErrorContextNode'),
    'conversation_context': lambda: import_node('nodes.utilities.conversation_context', 'ConversationContextNode'),
    'conversational_formatter': lambda: import_node('nodes.utilities.conversational_formatter', 'ConversationalFormatterNode'),
    
    # Existing agent_core nodes (keep as-is for now)
    'long_term_memory': lambda: import_node('nodes.agent_core.long_term_memory', 'LongTermMemoryNode'),
    'memory_manager': lambda: import_node('nodes.agent_core.memory_manager', 'MemoryManagerNode'),
    'chain_of_thought': lambda: import_node('nodes.agent_core.chain_of_thought', 'ChainOfThoughtNode'),
    # ARCHIVED: 'self_reflection': lambda: import_node('nodes.agent_core.self_reflection', 'SelfReflectionNode'),
    'plan_executor': lambda: import_node('nodes.agent_core.plan_executor', 'PlanExecutorNode'),
    
    # Triggers
    'webhook_trigger': lambda: import_node('nodes.triggers.webhook_trigger', 'WebhookTriggerNode'),
}


def get_node_class(node_type: str) -> Optional[type]:
    """Get node class by type"""
    node_entry = NODE_REGISTRY.get(node_type)
    
    if node_entry is None:
        return None
    
    # If it's a lambda function (dynamic import), call it to get the class
    if callable(node_entry) and (hasattr(node_entry, '__name__') and node_entry.__name__ == '<lambda>'):
        try:
            node_class = node_entry()
            # Cache the imported class to avoid repeated imports
            NODE_REGISTRY[node_type] = node_class
            return node_class
        except ImportError:
            return None
    
    # If it's already a class, return it directly
    return node_entry


def get_all_node_definitions() -> List[NodeDefinition]:
    """Get all available node definitions"""
    definitions = []
    for node_type, node_entry in NODE_REGISTRY.items():
        try:
            # Get the actual node class (handle both direct classes and lambda functions)
            node_class = get_node_class(node_type)
            if node_class:
                # Create temporary instance to get definition
                node = node_class('temp', {})
                definitions.append(node.get_definition())
        except Exception:
            # Skip nodes that can't be loaded
            continue
    return definitions