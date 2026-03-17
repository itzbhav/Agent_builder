"""
Base Agent Framework
====================
This module provides the foundation for all generated agents.
It includes tool management, integration handling, and the main execution loop.
"""

from typing import Dict, Any, List, Optional, Callable, Union
from abc import ABC, abstractmethod
import asyncio
import logging
import json
from dataclasses import dataclass
from datetime import datetime
import traceback


@dataclass
class Tool:
    """Represents a callable tool/action in the agent"""
    name: str
    description: str
    parameters: List[Dict[str, Any]]
    handler: Callable
    priority: int = 50
    
    async def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters"""
        if asyncio.iscoroutinefunction(self.handler):
            return await self.handler(**kwargs)
        else:
            return self.handler(**kwargs)


@dataclass
class ExecutionContext:
    """Context passed through agent execution"""
    request_id: str
    timestamp: datetime
    variables: Dict[str, Any]
    user_input: Any
    metadata: Dict[str, Any]
    execution_history: List[Dict[str, Any]]
    
    def add_execution_step(self, step: Dict[str, Any]):
        """Add a step to execution history"""
        self.execution_history.append({
            **step,
            'timestamp': datetime.now().isoformat()
        })


class Integration(ABC):
    """Base class for all integrations"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @abstractmethod
    async def initialize(self):
        """Initialize the integration (e.g., test connection)"""
        pass
    
    @abstractmethod
    async def execute(self, action: str, params: Dict[str, Any]) -> Any:
        """Execute an action on this integration"""
        pass


class BaseAgent:
    """
    Base class for all generated agents.
    Provides core functionality for tool management, integrations, and execution.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.tools: Dict[str, Tool] = {}
        self.integrations: Dict[str, Integration] = {}
        self.logger = logging.getLogger(self.__class__.__name__)
        self.metadata = {
            'agent_id': config.get('agent_id', 'unknown'),
            'agent_name': config.get('agent_name', 'Generated Agent'),
            'version': config.get('version', '1.0.0'),
            'description': config.get('description', 'Auto-generated agent')
        }
        
    def register_tool(self, tool: Tool) -> None:
        """Register a tool with the agent"""
        self.tools[tool.name] = tool
        self.logger.info(f"Registered tool: {tool.name}")
        
    def register_integration(self, name: str, integration: Integration) -> None:
        """Register an integration with the agent"""
        self.integrations[name] = integration
        self.logger.info(f"Registered integration: {name}")
    
    async def initialize(self) -> None:
        """Initialize the agent and all integrations"""
        self.logger.info(f"Initializing agent: {self.metadata['agent_name']}")
        
        # Initialize all integrations
        for name, integration in self.integrations.items():
            try:
                await integration.initialize()
                self.logger.info(f"Initialized integration: {name}")
            except Exception as e:
                self.logger.error(f"Failed to initialize integration {name}: {e}")
                raise
        
        # Call custom initialization if implemented
        await self._custom_init()
        
    async def _custom_init(self) -> None:
        """Override in generated agents for custom initialization"""
        pass
    
    def get_capabilities(self) -> List[Dict[str, Any]]:
        """Get list of agent capabilities derived from registered tools"""
        capabilities = []
        for tool_name, tool in self.tools.items():
            capabilities.append({
                'name': tool_name,
                'description': tool.description,
                'parameters': tool.parameters,
                'priority': tool.priority
            })
        return sorted(capabilities, key=lambda x: x['priority'], reverse=True)
    
    async def process_request(self, 
                            user_input: Union[str, Dict[str, Any]], 
                            context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Main entry point for processing requests.
        This method orchestrates the entire request handling flow.
        """
        # Create execution context
        ctx = ExecutionContext(
            request_id=context.get('request_id', self._generate_request_id()) if context else self._generate_request_id(),
            timestamp=datetime.now(),
            variables=context.get('variables', {}) if context else {},
            user_input=user_input,
            metadata=context or {},
            execution_history=[]
        )
        
        try:
            # Extract intent/action from input
            intent = await self.extract_intent(user_input, ctx)
            ctx.add_execution_step({
                'step': 'intent_extraction',
                'intent': intent,
                'success': True
            })
            
            # Execute the intent
            result = await self.execute_intent(intent, ctx)
            ctx.add_execution_step({
                'step': 'intent_execution',
                'result': result,
                'success': True
            })
            
            # Format response
            response = await self.format_response(result, ctx)
            
            return {
                'success': True,
                'response': response,
                'metadata': {
                    'agent_id': self.metadata['agent_id'],
                    'request_id': ctx.request_id,
                    'execution_time': (datetime.now() - ctx.timestamp).total_seconds(),
                    'steps': len(ctx.execution_history)
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error processing request: {e}")
            self.logger.error(traceback.format_exc())
            
            ctx.add_execution_step({
                'step': 'error',
                'error': str(e),
                'traceback': traceback.format_exc(),
                'success': False
            })
            
            return {
                'success': False,
                'error': str(e),
                'response': f"I encountered an error: {str(e)}",
                'metadata': {
                    'agent_id': self.metadata['agent_id'],
                    'request_id': ctx.request_id,
                    'execution_time': (datetime.now() - ctx.timestamp).total_seconds(),
                    'steps': len(ctx.execution_history)
                }
            }
    
    async def extract_intent(self, user_input: Union[str, Dict[str, Any]], context: ExecutionContext) -> Dict[str, Any]:
        """
        Extract intent from user input.
        Override this method in generated agents for custom intent extraction.
        
        Default implementation for dict input (structured requests).
        """
        if isinstance(user_input, dict):
            # For structured input, expect 'action' and 'parameters'
            return {
                'action': user_input.get('action', 'unknown'),
                'parameters': user_input.get('parameters', {}),
                'confidence': 1.0
            }
        else:
            # For string input, needs to be implemented in generated agent
            raise NotImplementedError(
                "String input requires intent extraction implementation. "
                "Override extract_intent() in your generated agent."
            )
    
    async def execute_intent(self, intent: Dict[str, Any], context: ExecutionContext) -> Any:
        """Execute the extracted intent"""
        action = intent.get('action')
        parameters = intent.get('parameters', {})
        
        # Check if we have a tool for this action
        if action in self.tools:
            tool = self.tools[action]
            self.logger.info(f"Executing tool: {action}")
            
            # Inject context into parameters if needed
            enriched_params = {
                **parameters,
                '_context': context
            }
            
            return await tool.execute(**enriched_params)
        else:
            # No direct tool, check if it's an integration action
            for integration_name, integration in self.integrations.items():
                try:
                    # Try to execute on each integration
                    result = await integration.execute(action, parameters)
                    if result is not None:
                        return result
                except Exception as e:
                    self.logger.debug(f"Integration {integration_name} cannot handle {action}: {e}")
                    continue
            
            # No tool or integration found
            available_actions = list(self.tools.keys())
            raise ValueError(
                f"Unknown action: {action}. "
                f"Available actions: {', '.join(available_actions)}"
            )
    
    async def format_response(self, result: Any, context: ExecutionContext) -> str:
        """
        Format the result for user presentation.
        Override for custom formatting.
        """
        if isinstance(result, str):
            return result
        elif isinstance(result, dict):
            # Check for common response patterns
            if 'message' in result:
                return result['message']
            elif 'response' in result:
                return result['response']
            elif 'error' in result:
                return f"Error: {result['error']}"
            else:
                # Pretty print the dict
                return json.dumps(result, indent=2)
        elif isinstance(result, list):
            # Format list items
            if not result:
                return "No results found."
            
            formatted_items = []
            for i, item in enumerate(result[:10]):  # Limit to 10 items
                if isinstance(item, dict):
                    # Try to find a good representation
                    if 'name' in item:
                        formatted_items.append(f"- {item['name']}")
                    elif 'title' in item:
                        formatted_items.append(f"- {item['title']}")
                    elif 'id' in item:
                        formatted_items.append(f"- Item {item['id']}")
                    else:
                        formatted_items.append(f"- {json.dumps(item)}")
                else:
                    formatted_items.append(f"- {str(item)}")
            
            response = "\n".join(formatted_items)
            if len(result) > 10:
                response += f"\n... and {len(result) - 10} more items"
            
            return response
        else:
            return str(result)
    
    def _generate_request_id(self) -> str:
        """Generate a unique request ID"""
        import uuid
        return str(uuid.uuid4())
    
    # Flask endpoint handlers (for generated agents)
    
    def get_health_response(self) -> Dict[str, Any]:
        """Health check response"""
        return {
            'status': 'healthy',
            'agent': self.metadata,
            'integrations': list(self.integrations.keys()),
            'tools': len(self.tools)
        }
    
    def get_discovery_response(self) -> Dict[str, Any]:
        """Discovery endpoint response"""
        return {
            **self.metadata,
            'capabilities': self.get_capabilities(),
            'integrations': list(self.integrations.keys())
        }


class IntentProcessor:
    """
    Pluggable intent processor for different extraction strategies
    """
    
    @abstractmethod
    async def extract_intent(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract intent from user input"""
        pass


class LLMIntentProcessor(IntentProcessor):
    """LLM-based intent extraction (like the Jira agent)"""
    
    def __init__(self, llm_config: Dict[str, Any], available_tools: List[Tool]):
        self.llm_config = llm_config
        self.available_tools = available_tools
        
    async def extract_intent(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use LLM to extract intent"""
        # This will be implemented when we add LLM support
        raise NotImplementedError("LLM intent processor not yet implemented")


class PatternIntentProcessor(IntentProcessor):
    """Pattern-based intent extraction"""
    
    def __init__(self, patterns: Dict[str, List[str]]):
        self.patterns = patterns
        
    async def extract_intent(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use patterns to extract intent"""
        user_input_lower = user_input.lower()
        
        for action, patterns in self.patterns.items():
            for pattern in patterns:
                if pattern.lower() in user_input_lower:
                    return {
                        'action': action,
                        'parameters': {},  # Would need more sophisticated extraction
                        'confidence': 0.8
                    }
        
        return {
            'action': 'unknown',
            'parameters': {},
            'confidence': 0.0
        }