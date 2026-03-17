"""
Workflow Runtime Engine
=======================
Executes workflows by orchestrating node execution and data flow.
"""
print("[WORKFLOW_RUNTIME] Module loaded with debug logging v2")

from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import logging
import uuid
from datetime import datetime
import json

from .base_agent import ExecutionContext
from nodes.base import BaseNode, NODE_REGISTRY


class ExecutionStatus(Enum):
    """Status of node execution"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class NodeExecution:
    """Tracks execution state of a single node"""
    node_id: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    output: Any = None
    error: Optional[str] = None
    execution_count: int = 0
    debug_trace: Optional[Dict[str, Any]] = None  # Debug information


@dataclass
class ExecutionTrace:
    """Tracks data flow and transformations during workflow execution"""
    node_id: str
    node_type: str
    node_name: str
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'node_id': self.node_id,
            'node_type': self.node_type,
            'node_name': self.node_name,
            'inputs': self._sanitize_data(self.inputs),
            'outputs': self._sanitize_data(self.outputs),
            'duration_ms': self.duration_ms,
            'timestamp': self.timestamp.isoformat(),
            'error': self.error,
            'metadata': self.metadata
        }
    
    def _sanitize_data(self, data: Any) -> Any:
        """Sanitize data for JSON serialization"""
        if isinstance(data, dict):
            return {k: self._sanitize_data(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._sanitize_data(item) for item in data]
        elif isinstance(data, (str, int, float, bool)) or data is None:
            return data
        else:
            # Convert other types to string representation
            return str(data)


@dataclass
class WorkflowState:
    """Maintains state during workflow execution"""
    workflow_id: str
    execution_id: str
    nodes: Dict[str, NodeExecution] = field(default_factory=dict)
    variables: Dict[str, Any] = field(default_factory=dict)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    debug_mode: bool = False  # Enable debug tracing
    execution_traces: List[ExecutionTrace] = field(default_factory=list)  # Debug traces
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get execution summary with debug information"""
        duration = (self.end_time - self.start_time).total_seconds() if self.end_time else 0
        
        return {
            'workflow_id': self.workflow_id,
            'execution_id': self.execution_id,
            'status': 'completed' if self.end_time else 'running',
            'duration_seconds': duration,
            'node_count': len(self.nodes),
            'successful_nodes': len([n for n in self.nodes.values() if n.status == ExecutionStatus.SUCCESS]),
            'failed_nodes': len([n for n in self.nodes.values() if n.status == ExecutionStatus.ERROR]),
            'debug_traces': [trace.to_dict() for trace in self.execution_traces] if self.debug_mode else []
        }
    
    def get_node_output(self, node_id: str, port_id: str = None) -> Any:
        """Get output from a previously executed node"""
        if node_id not in self.nodes:
            return None
        
        node_exec = self.nodes[node_id]
        if node_exec.status != ExecutionStatus.SUCCESS:
            return None
        
        output = node_exec.output
        if port_id and isinstance(output, dict):
            return output.get(port_id)
        
        return output


@dataclass
class WorkflowDefinition:
    """Complete workflow definition"""
    id: str
    name: str
    description: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, str]]
    variables: Dict[str, Any] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)


class WorkflowRuntime:
    """
    Executes workflows by managing node execution order and data flow.
    """
    
    def __init__(self, context: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.context = context or {}
        self.node_instances: Dict[str, BaseNode] = {}
        self.edge_mappings: List[Dict[str, str]] = []  # Store edge information with port mappings
        self.debug_mode: bool = False  # Enable debug mode
        
    async def execute_workflow(self, 
                             workflow: WorkflowDefinition,
                             trigger_data: Any = None,
                             execution_context: Optional[ExecutionContext] = None,
                             debug_mode: bool = False) -> WorkflowState:
        """
        Execute a complete workflow.
        
        Args:
            workflow: The workflow definition
            trigger_data: Initial data from trigger
            execution_context: Optional execution context from agent
            
        Returns:
            WorkflowState with execution results
        """
        # Store trigger data in context for all nodes to access
        self.context['trigger_data'] = trigger_data
        
        # Store workflow definition for node access (needed for routing)
        self.workflow_definition = {
            'id': workflow.id,
            'name': workflow.name,
            'nodes': workflow.nodes,
            'edges': workflow.edges
        }
        
        # Initialize workflow state
        state = WorkflowState(
            workflow_id=workflow.id,
            execution_id=str(uuid.uuid4()),
            variables={**workflow.variables},
            debug_mode=debug_mode
        )
        
        # Store debug mode in runtime
        self.debug_mode = debug_mode
        
        # Store current state reference for routing decisions
        self.current_state = state
        
        # Log clean execution start
        self.logger.info(f"=== Starting workflow: {workflow.name} (ID: {workflow.id[:8]}...) ===")
        
        # Create node instances
        self._create_node_instances(workflow.nodes)
        
        # Store edge mappings for port connections
        self.edge_mappings = workflow.edges
        
        # Build execution graph
        graph = self._build_execution_graph(workflow.nodes, workflow.edges)
        
        # Find trigger nodes
        trigger_nodes = self._find_trigger_nodes(workflow.nodes)
        
        if not trigger_nodes:
            raise ValueError("No trigger nodes found in workflow")
        
        # Execute workflow starting from triggers
        try:
            # Initialize trigger nodes with data
            for trigger_id in trigger_nodes:
                state.nodes[trigger_id] = NodeExecution(node_id=trigger_id)
                if trigger_id in self.node_instances:
                    self.node_instances[trigger_id].set_input('trigger', trigger_data)
            
            # Execute nodes in topological order
            await self._execute_nodes(graph, state, execution_context)
            
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {e}")
            # Log clean failure summary
            duration = (datetime.now() - state.start_time).total_seconds()
            self.logger.info(f"=== Workflow FAILED after {duration:.2f}s - Error: {str(e)[:100]} ===")
            raise
        finally:
            state.end_time = datetime.now()
            # Log clean execution summary
            duration = (state.end_time - state.start_time).total_seconds()
            executed_nodes = sum(1 for n in state.nodes.values() if n.status == ExecutionStatus.SUCCESS)
            failed_nodes = sum(1 for n in state.nodes.values() if n.status == ExecutionStatus.ERROR)
            self.logger.info(f"=== Workflow completed in {duration:.2f}s - Nodes: {executed_nodes} success, {failed_nodes} failed ===")
            
        return state
    
    def _create_node_instances(self, nodes: List[Dict[str, Any]]) -> None:
        """Create node instances from definitions"""
        self.node_instances.clear()
        
        for node_def in nodes:
            node_id = node_def['id']
            node_type = node_def['type']
            # Config is under data.config in the workflow JSON
            node_config = node_def.get('data', {}).get('config', {})
            
            node_class_factory = NODE_REGISTRY.get(node_type)
            # DEBUG level logging - comment out for production
            # print(f"[WORKFLOW_RUNTIME] Raw factory from registry for {node_type}: {type(node_class_factory)} - {node_class_factory}")
            if not node_class_factory:
                self.logger.warning(f"Unknown node type: {node_type}")
                continue
            
            try:
                # Handle both lambda functions and cached classes
                # DEBUG: print(f"[WORKFLOW_RUNTIME] Getting class for {node_type} using factory {node_class_factory}")
                if callable(node_class_factory) and (hasattr(node_class_factory, '__name__') and node_class_factory.__name__ == '<lambda>'):
                    # It's a lambda function, call it to get the class
                    node_class = node_class_factory()
                else:
                    # It's already a class (cached), use it directly
                    node_class = node_class_factory
                # DEBUG: print(f"[WORKFLOW_RUNTIME] Got node class: {node_class}")
                # Only log the essential info at INFO level
                self.logger.debug(f"Creating {node_type} node '{node_id}'")
                instance = node_class(node_id, node_config)
                # DEBUG: print(f"[WORKFLOW_RUNTIME] Successfully created {node_type} instance")
                self.node_instances[node_id] = instance
            except Exception as e:
                print(f"[WORKFLOW_RUNTIME] FAILED to create {node_type} node '{node_id}': {e}")
                print(f"[WORKFLOW_RUNTIME] node_class after factory call: {node_class if 'node_class' in locals() else 'NOT_SET'}")
                print(f"[WORKFLOW_RUNTIME] Factory function: {node_class_factory}")
                print(f"[WORKFLOW_RUNTIME] Args being passed: node_id='{node_id}', node_config={node_config}")
                import traceback
                traceback.print_exc()
                self.logger.error(f"Failed to create node {node_id}: {e}")
                raise
    
    def _build_execution_graph(self, 
                             nodes: List[Dict[str, Any]], 
                             edges: List[Dict[str, str]]) -> Dict[str, Set[str]]:
        """Build execution dependency graph with smart circular dependency handling"""
        graph = {node['id']: set() for node in nodes}
        
        # Build node type lookup for Smart Agent detection
        node_types = {node['id']: node['type'] for node in nodes}
        
        for edge in edges:
            source = edge['source']
            target = edge['target']
            target_handle = edge.get('targetHandle', '')
            
            if source in graph and target in graph:
                # ENHANCED: Handle Smart Agent loop architecture
                target_type = node_types.get(target, '')
                
                # Check for conditional dependencies
                source_handle = edge.get('sourceHandle', '')

                if target_type == 'smart_agent' and target_handle == 'integration_results':
                    # Smart Agent integration_results input is OPTIONAL for loop architecture
                    # Don't create hard dependency - Smart Agent can execute first
                    print(f"[WORKFLOW] Smart Agent loop detected: {source} -> {target} (optional dependency)")
                    # Store as soft dependency for later processing, but don't block execution
                    if not hasattr(self, '_soft_dependencies'):
                        self._soft_dependencies = {}
                    if target not in self._soft_dependencies:
                        self._soft_dependencies[target] = set()
                    self._soft_dependencies[target].add(source)
                elif source_handle == 'integration_requests':
                    # Integration requests are conditional - only execute when data is present
                    # The integration node should wait for Smart Agent but only execute if requested
                    print(f"[WORKFLOW] Conditional integration dependency: {source} -> {target} (integration_requests)")
                    # Still add as dependency so order is maintained, but execution will be conditional
                    graph[target].add(source)
                else:
                    # Regular hard dependency
                    graph[target].add(source)

                dependency_type = 'soft' if (target_type == 'smart_agent' and target_handle == 'integration_results') else 'conditional' if source_handle == 'integration_requests' else 'hard'
                print(f"[WORKFLOW] Dependency: {source} -> {target} ({dependency_type})")
            else:
                self.logger.warning(f"Invalid edge: {source} -> {target}")
        
        return graph
    
    def _find_trigger_nodes(self, nodes: List[Dict[str, Any]]) -> List[str]:
        """Find all trigger nodes in the workflow"""
        trigger_types = ['http_endpoint', 'schedule', 'webhook', 'event']
        return [
            node['id'] 
            for node in nodes 
            if node.get('type') in trigger_types
        ]
    
    async def _execute_nodes(self, 
                           graph: Dict[str, Set[str]], 
                           state: WorkflowState,
                           execution_context: Optional[ExecutionContext]) -> None:
        """Execute nodes in dependency order with conditional routing support"""
        print(f"[WORKFLOW DEBUG] _execute_nodes called with graph keys: {list(graph.keys())}")
        executed = set()
        
        self.logger.info(f"[WORKFLOW] Starting execution with graph: {list(graph.keys())}")
        
        # Continue until all nodes are executed
        while len(executed) < len(graph):
            print(f"[WORKFLOW DEBUG] === Loop iteration: executed={list(executed)}, total={len(graph)} ===")
            self.logger.debug(f"[WORKFLOW] Loop iteration: executed={executed}, total={len(graph)}")
            # Find nodes ready to execute with priority for re-executing nodes
            ready_nodes = []
            priority_nodes = []  # Nodes that are re-executing (higher priority)
            
            for node_id, dependencies in graph.items():
                # ENHANCED: Allow Smart Agent re-execution for loop architectures
                should_check_node = (
                    node_id not in executed or  # Normal nodes: not yet executed
                    self._can_re_execute_node(node_id, state)  # Special nodes: can execute multiple times
                )
                
                if should_check_node:
                    print(f"[WORKFLOW DEBUG] Checking {node_id}: deps={list(dependencies)}")
                    # Check if all dependencies are satisfied
                    deps_satisfied = all(dep in executed for dep in dependencies)
                    # Dynamic logging based on node type, not hardcoded IDs
                    if node_id in self.node_instances:
                        node_def = self.node_instances[node_id].get_definition()
                        if node_def.id == 'smart_agent':
                            print(f"[SMART AGENT DEBUG] Checking {node_id}: deps={list(dependencies)}, deps_satisfied={deps_satisfied}")
                            print(f"[SMART AGENT DEBUG] {node_id} executed already: {node_id in executed}")
                        elif 'razorpay' in node_def.id:
                            print(f"[RAZORPAY DEBUG] Checking {node_id}: deps={dependencies}, deps_satisfied={deps_satisfied}, executed={list(executed)[:5]}")
                    if deps_satisfied:
                        self.logger.debug(f"[WORKFLOW] Node {node_id} has all dependencies satisfied: {dependencies}")
                    if deps_satisfied:
                        # Check if this node should be executed based on routing decisions
                        should_exec = self._should_execute_node(node_id, state)
                        
                        # Dynamic logging based on node type
                        if node_id in self.node_instances:
                            node_def = self.node_instances[node_id].get_definition()
                            if node_def.id == 'smart_agent':
                                print(f"[SMART AGENT DEBUG] {node_id} should_execute={should_exec}")
                            elif 'razorpay' in node_def.id:
                                print(f"[RAZORPAY DEBUG] {node_id} should_execute={should_exec}")
                        
                        if should_exec:
                            # Check if this is a re-executing node (priority)
                            if node_id in executed and self._can_re_execute_node(node_id, state):
                                priority_nodes.append(node_id)
                                print(f"[WORKFLOW DEBUG] {node_id} added to priority_nodes (re-executing)")
                            else:
                                ready_nodes.append(node_id)
                                self.logger.info(f"[WORKFLOW] Node {node_id} added to ready_nodes")
                        else:
                            # ENHANCED: Don't mark as executed if node is waiting for specific data
                            # This allows loop architectures to work properly
                            if self._is_waiting_for_data(node_id, state):
                                # Node is waiting for specific input data - keep it pending for future iterations
                                print(f"[WORKFLOW DEBUG] {node_id} waiting for input data - keeping pending")
                                self.logger.debug(f"[WORKFLOW] Node {node_id} waiting for input data")
                            else:
                                # Node is permanently skipped by routing decision
                                executed.add(node_id)
                                print(f"[WORKFLOW DEBUG] {node_id} permanently skipped by routing")
                                self.logger.info(f"[WORKFLOW] Node {node_id} skipped by routing")
            
            # PRIORITY EXECUTION: Execute priority nodes first, then regular nodes
            nodes_to_execute = []
            
            if priority_nodes:
                # Execute priority nodes (re-executing nodes) first
                nodes_to_execute = priority_nodes
                print(f"[WORKFLOW DEBUG] Priority nodes this iteration: {priority_nodes}")
            elif ready_nodes:
                # Execute regular nodes only if no priority nodes
                nodes_to_execute = ready_nodes
                print(f"[WORKFLOW DEBUG] Ready nodes this iteration: {ready_nodes}")
            else:
                print(f"[WORKFLOW DEBUG] No nodes ready this iteration")
            
            if not nodes_to_execute:
                # No nodes are ready to execute right now
                unexecuted = set(graph.keys()) - executed
                if unexecuted:
                    # Check if we're stuck because of routing decisions
                    # Some nodes might be ready (dependencies satisfied) but skipped by routing
                    nodes_skipped_by_routing = []
                    for node_id in unexecuted:
                        deps = graph[node_id]
                        if all(dep in executed for dep in deps):
                            # This node has all dependencies satisfied
                            # Check if it's being skipped by routing
                            if not self._should_execute_node(node_id, state):
                                # It's intentionally skipped by routing
                                nodes_skipped_by_routing.append(node_id)
                    
                    # Mark skipped nodes as executed so their dependents can proceed
                    if nodes_skipped_by_routing:
                        for node_id in nodes_skipped_by_routing:
                            executed.add(node_id)
                            self.logger.debug(f"Node {node_id} skipped by routing decision")
                        # Continue the loop - downstream nodes might now be ready
                        continue
                    
                    # No progress can be made - log remaining nodes
                    self.logger.warning(f"Cannot execute nodes due to dependencies: {unexecuted}")
                break
            
            # Execute prioritized nodes
            tasks = []
            for node_id in nodes_to_execute:
                task = self._execute_single_node(node_id, graph, state, execution_context)
                tasks.append(task)
            
            await asyncio.gather(*tasks)
            executed.update(nodes_to_execute)
            
            print(f"[WORKFLOW DEBUG] === Iteration complete: executed {list(nodes_to_execute)}, total executed: {list(executed)} ===")
            print(f"[WORKFLOW DEBUG] Continuing loop check: {len(executed)} < {len(graph)} = {len(executed) < len(graph)}")
    
    def _should_execute_node(self, node_id: str, state: WorkflowState) -> bool:
        """Check if a node should be executed based on routing decisions from upstream nodes"""
        # Always execute trigger nodes
        if node_id in self.node_instances:
            node_instance = self.node_instances[node_id]
            node_def = node_instance.get_definition()
            if node_def.id in ['http_endpoint', 'schedule', 'webhook', 'event']:
                return True
            
            # FIXED: Integration nodes should only execute if they have matching integration requests
            if 'integration' in node_def.id:
                return self._should_execute_integration_node(node_id, state)
        
        # ENHANCED: Handle-aware execution for essential nodes
        # Essential nodes should only execute when their required input handles have data
        essential_node_types = ['orggpt_adapter', 'response_formatter', 'response']
        if node_id in self.node_instances:
            node_instance = self.node_instances[node_id]
            node_def = node_instance.get_definition()
            if node_def.id in essential_node_types:
                # Check if required input handles have data available
                if self._has_required_input_data(node_id, state):
                    return True
                else:
                    # Essential node doesn't have required input data - don't execute
                    return False
        
        # Check if this node is connected to any router node (not just intent_router)
        router_edges = []
        for edge in self.edge_mappings:
            if edge['target'] == node_id:
                source_node_id = edge['source']
                if source_node_id in self.node_instances:
                    source_instance = self.node_instances[source_node_id]
                    source_def = source_instance.get_definition()
                    # Check for any node with routing capability
                    if source_def.id in ['intent_router', 'tool_router', 'conditional'] or 'router' in source_def.id:
                        router_edges.append(edge)
        
        # If not connected to router, execute normally
        if not router_edges:
            return True
        
        # Check routing decisions from connected routers
        for edge in router_edges:
            source_node_id = edge['source']
            source_handle = edge.get('sourceHandle', 'output')
            
            if node_id == 'node-1':
                print(f"[RAZORPAY ROUTING] Checking edge from {source_node_id}, handle={source_handle}")
            
            if source_node_id in state.nodes:
                router_output = state.nodes[source_node_id].output
                if node_id == 'node-1':
                    print(f"[RAZORPAY ROUTING] Router output: {router_output}")
                if isinstance(router_output, dict):
                    # Get the route from router output
                    route = router_output.get('route', '')
                    
                    if node_id == 'node-1':
                        print(f"[RAZORPAY ROUTING] Route from router: '{route}'")
                    
                    # SIMPLE CHECK: If the route matches the node_id exactly, execute it
                    if route == node_id:
                        if node_id == 'node-1':
                            print(f"[RAZORPAY ROUTING] Route matches node_id exactly! Executing.")
                        return True
                    
                    # Store routing information in workflow state for better decisions
                    state.variables['_last_route'] = route
                    state.variables['_last_router_output'] = router_output
                    
                    # NEW: Dynamic route detection based on sourceHandle
                    # The sourceHandle indicates which output port of the router this edge comes from
                    # For routers, the sourceHandle often matches or relates to the route name
                    
                    # DEBUG: print(f"[WORKFLOW_RUNTIME] Checking route for {node_id}: sourceHandle={source_handle}, current_route={route}")
                    
                    # Check if this node should execute based on the router's decision
                    # For generic workflows where sourceHandle is always "routed_actions"
                    
                    # Get the node's configuration to see what route it handles
                    if node_id in self.node_instances:
                        node_instance = self.node_instances[node_id]
                        node_config = node_instance.config
                        node_def = node_instance.get_definition()
                        
                        # Get the current route/intent from workflow state
                        current_route = state.variables.get('_current_route', '')
                        current_intent = state.variables.get('_current_intent', '')
                        route_to_check = current_route or current_intent or route
                        
                        # NEW: Success bypass logic to prevent over-processing
                        # If the current route indicates a successful operation, only execute specific nodes
                        if self._is_success_route(route_to_check, router_output):
                            # Only allow essential nodes for success processing
                            essential_success_nodes = [
                                'result_processor', 
                                'response_formatter', 
                                'memory_updater', 
                                'analytics_tracker',
                                'conversation_storage',
                                'notification_system'
                            ]
                            
                            # Check if this node is essential for success processing
                            if any(essential in node_id for essential in essential_success_nodes):
                                self.logger.debug(f"Node {node_id} executing (essential success processing)")
                                return True
                                
                            # Skip non-essential LLM processing for successful operations
                            llm_nodes = ['knowledge_synthesizer', 'conversational_formatter', 'conversation_llm']
                            if any(llm_node in node_id for llm_node in llm_nodes):
                                self.logger.debug(f"Node {node_id} skipped (success bypass - no LLM processing needed)")
                                return False

                        # Priority 1: Check edge metadata for explicit routing (future UI feature)
                        edge_data = edge.get('data', {})
                        handles_intents = edge_data.get('handles_intents', [])
                        if handles_intents and route_to_check in handles_intents:
                            self.logger.debug(f"Node {node_id} executing (edge metadata matches intent: {route_to_check})")
                            return True
                        
                        # Priority 2: Check node metadata for explicit routing
                        node_metadata = node_config.get('metadata', {})
                        handles_routes = node_metadata.get('handles_routes', [])
                        handles_intents = node_metadata.get('handles_intents', [])
                        
                        if handles_routes and route_to_check in handles_routes:
                            self.logger.debug(f"Node {node_id} executing (node handles route: {route_to_check})")
                            return True
                        if handles_intents and route_to_check in handles_intents:
                            self.logger.debug(f"Node {node_id} executing (node handles intent: {route_to_check})")
                            return True
                        
                        # Priority 3: Simple string matching - check if operation name matches intent
                        # IMPORTANT: For this to work, users must configure their LLM prompts
                        # to output tool names that match or relate to the operation names
                        # Example: LLM outputs "create_page" → matches operation "create_page"
                        node_operation = node_config.get('operation', '')
                        if node_operation and route_to_check:
                            
                            # Approach 1: Exact match
                            if node_operation.lower() == route_to_check.lower():
                                self.logger.debug(f"Node {node_id} executing (exact match: '{node_operation}' == '{route_to_check}')")
                                return True
                            
                            # Approach 2: Normalize and compare (handle underscores, hyphens, spaces)
                            operation_normalized = node_operation.lower().replace('_', '').replace('-', '').replace(' ', '')
                            intent_normalized = route_to_check.lower().replace('_', '').replace('-', '').replace(' ', '')
                            
                            if operation_normalized == intent_normalized:
                                self.logger.debug(f"Node {node_id} executing (normalized match: '{node_operation}' == '{route_to_check}')")
                                return True
                            
                            # Approach 3: Check if one contains the other
                            if operation_normalized in intent_normalized or intent_normalized in operation_normalized:
                                self.logger.debug(f"Node {node_id} executing (substring match: '{node_operation}' <-> '{route_to_check}')")
                                return True
                            
                            # Approach 4: Word-based matching (at least one common word)
                            operation_words = set(node_operation.lower().replace('_', ' ').replace('-', ' ').split())
                            intent_words = set(route_to_check.lower().replace('_', ' ').replace('-', ' ').split())
                            
                            # Remove common words that don't help with matching
                            stop_words = {'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
                            operation_words -= stop_words
                            intent_words -= stop_words
                            
                            common_words = operation_words & intent_words
                            if common_words:
                                self.logger.debug(f"Node {node_id} executing (common words: {common_words} between '{node_operation}' and '{route_to_check}')")
                                return True
                        
                        # Priority 4: For integration nodes with no specific routing, check if they're the only handler
                        if 'integration' in node_def.id and source_handle == 'routed_actions':
                            # Count how many integration nodes are connected to this router
                            integration_count = 0
                            for check_edge in self.edge_mappings:
                                if check_edge['source'] == source_node_id and check_edge.get('sourceHandle') == source_handle:
                                    target_id = check_edge['target']
                                    if target_id in self.node_instances:
                                        target_def = self.node_instances[target_id].get_definition()
                                        if 'integration' in target_def.id:
                                            integration_count += 1
                            
                            # If only one integration node, let it execute
                            if integration_count == 1:
                                self.logger.debug(f"Node {node_id} executing (single integration handler)")
                                return True
                            
                            # If multiple integration nodes, don't execute without explicit routing
                            self.logger.debug(f"Node {node_id} skipping (multiple handlers, no explicit routing)")
                            return False
                    
                    # REMOVE the old logic that was too permissive
                    # Option 1: Direct sourceHandle match (keeping for backwards compatibility)
                    if source_handle == route:
                        self.logger.debug(f"Node {node_id} executing (route match: {route})")
                        return True
                    
                    # Option 3: Check edge metadata for route information
                    edge_data = edge.get('data', {})
                    edge_route = edge_data.get('route', edge_data.get('intent', None))
                    if edge_route and edge_route == route:
                        self.logger.debug(f"Node {node_id} executing (edge metadata matches)")
                        return True
                    
                    # Option 4: Check workflow-level routing configuration
                    if 'workflow_state' in locals() and state:
                        routing_rules = state.variables.get('_workflow_routing_rules', [])
                        for rule in routing_rules:
                            if rule.get('node_id') == node_id:
                                handles_routes = rule.get('handles_routes', [])
                                if route in handles_routes:
                                    self.logger.debug(f"Node {node_id} executing (workflow config rule)")
                                    return True
                                
                                # Check route patterns
                                route_patterns = rule.get('route_patterns', [])
                                import re
                                for pattern in route_patterns:
                                    if re.match(pattern, route):
                                        self.logger.debug(f"Node {node_id} executing (pattern match)")
                                        return True
                    
                    # Option 5: Check node configuration for expected route
                    if node_id in self.node_instances:
                        node_instance = self.node_instances[node_id]
                        node_config = node_instance.config
                        
                        # Check multiple possible config keys
                        expected_route = node_config.get('expected_route', 
                                        node_config.get('handles_route', 
                                        node_config.get('route', None)))
                        
                        if expected_route and expected_route == route:
                            self.logger.debug(f"Node {node_id} executing (config route)")
                            return True
                        
                        # Option 6: Smart pattern matching based on node ID and route
                        # This is a fallback heuristic that works for most naming conventions
                        node_id_lower = node_id.lower()
                        route_lower = route.lower()
                        
                        # Remove common suffixes/prefixes for better matching
                        node_id_clean = node_id_lower.replace('_handler', '').replace('_node', '').replace('handle_', '')
                        route_clean = route_lower.replace('_action', '').replace('_intent', '')
                        
                        # Check various pattern matches
                        patterns_to_check = [
                            route_clean in node_id_clean,  # Route contained in node ID
                            node_id_clean.startswith(route_clean),  # Node ID starts with route
                            node_id_clean.endswith(route_clean),  # Node ID ends with route
                            route_clean.replace('_', '') in node_id_clean.replace('_', ''),  # Match without underscores
                        ]
                        
                        if any(patterns_to_check):
                            self.logger.debug(f"Node {node_id} executing (pattern: {route_clean})")
                            return True
                        
                        # Option 7: Check for semantic similarity in common cases
                        # Map common route names to handler patterns
                        route_synonyms = {
                            'create': ['create', 'new', 'add', 'make'],
                            'search': ['search', 'find', 'query', 'get', 'list'],
                            'update': ['update', 'edit', 'modify', 'change'],
                            'delete': ['delete', 'remove', 'destroy'],
                            'conversation': ['conversation', 'chat', 'talk', 'greet', 'converse'],
                        }
                        
                        for base_route, synonyms in route_synonyms.items():
                            if any(syn in route_clean for syn in synonyms):
                                if any(syn in node_id_clean for syn in synonyms):
                                    self.logger.debug(f"Node {node_id} executing (semantic: {base_route})")
                                    return True
                    
                    # If we have a route but no match, don't execute this node
                    if route:
                        self.logger.debug(f"Node {node_id} skipped (no route match for '{route}')")
                        return False
        
        # Default: check if node has required input data (handle-aware for all nodes)
        return self._has_required_input_data(node_id, state)
    
    def _is_success_route(self, route_to_check: str, router_output: dict) -> bool:
        """Check if the current route indicates a successful operation that doesn't need LLM processing"""
        if not route_to_check or not isinstance(router_output, dict):
            return False
            
        # Check for explicit success indicators in the router output
        if router_output.get('success') is True:
            return True
            
        # Check for success in nested data
        if 'result_data' in router_output:
            result_data = router_output['result_data']
            if isinstance(result_data, dict) and result_data.get('success') is True:
                return True
                
        # Check workflow state for success indicators
        if hasattr(self, 'current_state') and self.current_state:
            if self.current_state.variables.get('_operation_success') is True:
                return True
                
        # Check for operation success indicators
        operation_success_patterns = [
            'create_page', 'update_page', 'query_database', 'search'
        ]
        
        # If the route indicates a successful operation
        if any(pattern in route_to_check.lower() for pattern in operation_success_patterns):
            # And there's no error indicator
            if not router_output.get('error') and router_output.get('success', True) is not False:
                return True
                
        # Default: no routing match found
        return False
    
    def _should_execute_integration_node(self, node_id: str, state: WorkflowState) -> bool:
        """Check if an integration node should execute based on Smart Agent integration requests"""
        # Look for Smart Agent nodes that have integration_requests output
        smart_agent_outputs = []
        for state_node_id, node_exec in state.nodes.items():
            if (node_exec.output and isinstance(node_exec.output, dict) and 
                'integration_requests' in node_exec.output):
                smart_agent_outputs.append(node_exec.output['integration_requests'])
        
        # If no Smart Agent integration requests found, don't execute integration
        # Integration nodes should only run when explicitly requested by Smart Agent
        if not smart_agent_outputs:
            print(f"[WORKFLOW DEBUG] Integration {node_id} skipping - no integration requests from Smart Agent")
            return False
        
        # Check if any integration request targets this specific node
        for integration_requests in smart_agent_outputs:
            if isinstance(integration_requests, list):
                for request in integration_requests:
                    if isinstance(request, dict):
                        # Check for exact node match
                        if request.get('integration_node_id') == node_id:
                            print(f"[WORKFLOW DEBUG] Integration {node_id} executing - found matching request")
                            return True
        
        # No matching request found - don't execute this integration
        print(f"[WORKFLOW DEBUG] Integration {node_id} skipping - no matching request")
        return False
    
    async def _execute_single_node(self,
                                 node_id: str,
                                 graph: Dict[str, Set[str]],
                                 state: WorkflowState,
                                 execution_context: Optional[ExecutionContext]) -> None:
        """Execute a single node"""
        if node_id not in self.node_instances:
            self.logger.error(f"Node instance not found: {node_id}")
            return
        
        node = self.node_instances[node_id]
        node_exec = NodeExecution(node_id=node_id)
        state.nodes[node_id] = node_exec
        
        # Initialize debug trace if in debug mode
        trace = None
        if state.debug_mode:
            node_def = node.get_definition()
            trace = ExecutionTrace(
                node_id=node_id,
                node_type=node_def.id,
                node_name=node_def.name
            )
        
        try:
            # Mark as running
            node_exec.status = ExecutionStatus.RUNNING
            node_exec.start_time = datetime.now()
            node_exec.execution_count += 1
            
            # Collect inputs from dependencies
            input_data = self._collect_node_inputs(node_id, graph, state)
            
            # Capture inputs in trace
            if trace:
                trace.inputs = input_data.copy()
            
            # Set inputs on the node
            for port_id, value in input_data.items():
                node.set_input(port_id, value)
            
            # Create execution context
            ctx = {
                'workflow_state': state,
                'execution_context': execution_context,
                'integrations': self.context.get('integrations', {}),
                'variables': state.variables,
                'inputs': input_data,  # Pass collected inputs to the node
                'workflow_definition': self.workflow_definition,  # Include workflow definition for routing
                **self.context
            }
            
            # Execute the node
            self.logger.info(f"Executing node: {node_id}")
            result = await node.execute(ctx)
            
            # Store output
            node_exec.output = result
            node_exec.status = ExecutionStatus.SUCCESS
            
            print(f"[WORKFLOW DEBUG] {node_id} completed with output: {type(result)} - {list(result.keys()) if isinstance(result, dict) else 'non-dict'}")
            
            # Capture outputs in trace
            if trace:
                trace.outputs = result.copy() if isinstance(result, dict) else {'result': result}
                duration = (datetime.now() - node_exec.start_time).total_seconds() * 1000
                trace.duration_ms = duration
                trace.metadata = {
                    'status': 'success',
                    'node_config': node.config
                }
            
            # Handle special node types
            await self._handle_node_output(node, result, state)
            
        except Exception as e:
            self.logger.error(f"Node {node_id} execution failed: {e}")
            node_exec.status = ExecutionStatus.ERROR
            node_exec.error = str(e)
            
            # Capture error in trace
            if trace:
                trace.error = str(e)
                duration = (datetime.now() - node_exec.start_time).total_seconds() * 1000
                trace.duration_ms = duration
                trace.metadata = {
                    'status': 'error',
                    'node_config': node.config
                }
            
            # Propagate error if node is critical
            if not node.config.get('continue_on_error', False):
                raise
        finally:
            node_exec.end_time = datetime.now()
            
            # Add trace to state if in debug mode
            if trace and state.debug_mode:
                state.execution_traces.append(trace)
                
                # Store debug information in node execution
                node_exec.debug_trace = {
                    'inputs': trace.inputs,
                    'outputs': trace.outputs,
                    'duration_ms': trace.duration_ms,
                    'error': trace.error,
                    'metadata': trace.metadata
                }
    
    def _collect_node_inputs(self, 
                           node_id: str, 
                           graph: Dict[str, Set[str]], 
                           state: WorkflowState) -> Dict[str, Any]:
        """Collect inputs for a node from its dependencies using port mappings"""
        inputs = {}
        
        # Find all edges targeting this node
        for edge in self.edge_mappings:
            if edge['target'] == node_id:
                source_node_id = edge['source']
                source_handle = edge.get('sourceHandle', 'output')
                target_handle = edge.get('targetHandle', 'input')
                
                # Check if edge has static data
                if 'data' in edge and edge['data']:
                    # Handle static data in edges (e.g., fixed values)
                    if 'value' in edge['data']:
                        inputs[target_handle] = edge['data']['value']
                
                # Get output from source node
                if source_node_id in state.nodes:
                    source_output = state.nodes[source_node_id].output
                    
                    if source_output is not None:
                        # Don't override if already set by static data
                        if target_handle not in inputs:
                            # Handle different output formats
                            if isinstance(source_output, dict):
                                # If source has specific port outputs
                                if 'route' in source_output:
                                    # Handle routed outputs (e.g., from conditional nodes)
                                    inputs[target_handle] = source_output
                                elif source_handle in source_output:
                                    # ENHANCED: Handle integration_requests array routing
                                    if source_handle == 'integration_requests' and isinstance(source_output[source_handle], list):
                                        # Filter integration requests for this specific node
                                        integration_requests = source_output[source_handle]
                                        target_node_id = edge['target']
                                        
                                        # Find the request meant for this target node
                                        for request in integration_requests:
                                            if request.get('integration_node_id') == target_node_id:
                                                # Transform array item to single object format
                                                # CORRECTED: Map operation names correctly for integration compatibility
                                                filtered_request = {
                                                    'tool_name': request.get('operation'),     # Actual operation name for integration
                                                    'operation': request.get('tool_name'),     # Full tool name for reference
                                                    'parameters': request.get('parameters', {}),
                                                    'action_id': request.get('action_id'),
                                                    'stage': request.get('stage'),
                                                    'metadata': request.get('metadata', {})
                                                }
                                                inputs[target_handle] = filtered_request
                                                print(f"[WORKFLOW DEBUG] Filtered integration request for {target_node_id}: {filtered_request.get('tool_name')}")
                                                break
                                        else:
                                            # No request found for this node - set empty
                                            inputs[target_handle] = {}
                                            print(f"[WORKFLOW DEBUG] No integration request found for {target_node_id}")
                                    else:
                                        # Direct port mapping - use only the specific port's data
                                        inputs[target_handle] = source_output[source_handle]
                                        print(f"[WORKFLOW DEBUG] Direct handle routing: {source_node_id}.{source_handle} -> {node_id}.{target_handle}")
                                elif source_handle != 'output' and source_handle != 'default':
                                    # sourceHandle is specified but not found in output
                                    # Try intelligent fallback mapping first
                                    handled = False
                                    
                                    # Common handle mappings
                                    handle_mappings = {
                                        'result': ['result', 'data', 'output'],
                                        'success': ['success', 'result'],
                                        'error': ['error', 'errors'],
                                        'response': ['response', 'result', 'output'],
                                        'data': ['data', 'result', 'output'],
                                        'formatted_response': ['formatted_response', 'response', 'result', 'output'],
                                        'routed_actions': ['routed_actions', 'route', 'result', 'output']
                                    }
                                    
                                    # Try to find the best match
                                    possible_keys = handle_mappings.get(source_handle, [source_handle])
                                    for key in possible_keys:
                                        if key in source_output:
                                            inputs[target_handle] = source_output[key]
                                            handled = True
                                            break
                                    
                                    if not handled:
                                        # Only show warning for non-common cases and avoid spam
                                        if source_handle not in ['output', 'default', 'result', 'data']:
                                            self.logger.debug(f"sourceHandle '{source_handle}' not found in {source_node_id}, using full output. Available: {list(source_output.keys())}")
                                        # Fallback to entire output
                                        inputs[target_handle] = source_output
                                else:
                                    # Use entire output dict when sourceHandle is generic
                                    inputs[target_handle] = source_output
                            else:
                                # Simple value output
                                inputs[target_handle] = source_output
        
        # Fallback for nodes with no explicit edge mappings
        if not inputs:
            dependencies = graph.get(node_id, set())
            for dep_id in dependencies:
                if dep_id in state.nodes:
                    dep_output = state.nodes[dep_id].output
                    if dep_output is not None:
                        inputs['input'] = dep_output
        
        return inputs
    
    def _has_required_input_data(self, node_id: str, state: WorkflowState) -> bool:
        """Dynamically check if a node has required input data based on connection patterns"""
        try:
            # Collect inputs using the same logic as actual execution
            input_data = self._collect_node_inputs(node_id, {}, state)
            
            # Analyze connection patterns to determine if strict handle checking is needed
            strict_handle_edges = []
            generic_edges = []
            
            for edge in self.edge_mappings:
                if edge['target'] == node_id:
                    source_handle = edge.get('sourceHandle', 'output')
                    target_handle = edge.get('targetHandle', 'input')
                    
                    # Determine if this edge uses specific handle routing
                    is_specific_routing = (
                        source_handle not in ['output', 'default', 'result', 'data'] or  # Specific source handle
                        target_handle not in ['input', 'trigger', 'data']  # Specific target handle
                    )
                    
                    if is_specific_routing:
                        strict_handle_edges.append(edge)
                    else:
                        generic_edges.append(edge)
            
            # Decision logic based on connection patterns:
            if len(strict_handle_edges) > 0:
                # Node has specific handle routing - apply strict checking
                return self._check_specific_handles(node_id, strict_handle_edges, state)
            elif len(generic_edges) > 0:
                # Node has only generic connections - use permissive checking
                return self._check_generic_connectivity(node_id, generic_edges, state)
            else:
                # No connections found - shouldn't happen but be safe
                return len(input_data) > 0
            
        except Exception as e:
            # If we can't determine input availability, err on the side of execution
            self.logger.debug(f"Error checking input data for {node_id}: {e}")
            return True
    
    def _is_waiting_for_data(self, node_id: str, state: WorkflowState) -> bool:
        """Check if a node is waiting for specific input data (vs permanently skipped)"""
        try:
            # Check if node has specific handle connections that aren't satisfied
            for edge in self.edge_mappings:
                if edge['target'] == node_id:
                    source_node_id = edge['source']
                    source_handle = edge.get('sourceHandle', 'output')
                    
                    # Only check specific handles (not generic ones)
                    if source_handle not in ['output', 'default', 'result', 'data'] and source_node_id in state.nodes:
                        source_output = state.nodes[source_node_id].output
                        if isinstance(source_output, dict) and source_handle not in source_output:
                            # This node is waiting for a specific handle that doesn't exist yet
                            # Check if the source handle might become available later
                            expected_handles = ['final_response', 'integration_requests', 'formatted_response']
                            if source_handle in expected_handles:
                                return True  # Node is waiting for data that might come later
            
            return False  # Node is not waiting for specific data
            
        except Exception as e:
            self.logger.debug(f"Error checking if {node_id} is waiting for data: {e}")
            return False  # Default to not waiting
    
    def _can_re_execute_node(self, node_id: str, state: WorkflowState) -> bool:
        """Check if a node can be re-executed (for loop architectures)"""
        if node_id not in self.node_instances:
            return False
            
        node_def = self.node_instances[node_id].get_definition()
        
        # Smart Agent can re-execute when it receives new integration results
        if node_def.id == 'smart_agent':
            # Check if there are new integration results available AND Smart Agent hasn't processed them yet
            for edge in self.edge_mappings:
                if edge['target'] == node_id and edge.get('targetHandle') == 'integration_results':
                    source_node_id = edge['source']
                    if source_node_id in state.nodes:
                        source_output = state.nodes[source_node_id].output
                        if source_output is not None:
                            # Check if Smart Agent has already processed these results
                            last_execution = state.nodes.get(node_id)
                            if last_execution and last_execution.output:
                                smart_output = last_execution.output
                                # If Smart Agent already generated final_response, don't re-execute
                                if isinstance(smart_output, dict) and 'final_response' in smart_output:
                                    return False  # Already processed integration results
                            
                            # Integration has completed with results - Smart Agent can re-execute
                            print(f"[WORKFLOW DEBUG] Smart Agent {node_id} can re-execute - new integration results from {source_node_id}")
                            return True
        
        return False  # Default: nodes execute only once
    
    def _check_specific_handles(self, node_id: str, strict_edges: List[Dict], state: WorkflowState) -> bool:
        """Check specific handle availability for nodes with explicit handle routing"""
        for edge in strict_edges:
            source_node_id = edge['source']
            source_handle = edge.get('sourceHandle', 'output')
            target_handle = edge.get('targetHandle', 'input')
            
            if source_node_id in state.nodes:
                source_output = state.nodes[source_node_id].output
                if isinstance(source_output, dict) and source_handle not in ['output', 'default']:
                    # Check if the specific handle has data
                    if source_handle not in source_output:
                        # Try enhanced fallback mappings for specific handles
                        handle_mappings = {
                            'final_response': ['final_response', 'response', 'result'],
                            'integration_requests': ['integration_requests', 'requests'],
                            'integration_results': ['integration_results', 'results', 'result'],
                            'tool_result': ['tool_result', 'result', 'data'],
                            'formatted_response': ['formatted_response', 'response', 'result'],
                            'error': ['error', 'errors'],
                            'success': ['success', 'result']
                        }
                        possible_keys = handle_mappings.get(source_handle, [source_handle])
                        if not any(key in source_output for key in possible_keys):
                            # Required specific handle not available
                            print(f"[WORKFLOW DEBUG] {node_id} waiting for '{source_handle}' from {source_node_id}, available: {list(source_output.keys())}")
                            return False
        return True
    
    def _check_generic_connectivity(self, node_id: str, generic_edges: List[Dict], state: WorkflowState) -> bool:
        """Check generic connectivity for nodes with traditional routing"""
        # For generic connections, just check if source nodes have completed and have any output
        for edge in generic_edges:
            source_node_id = edge['source']
            if source_node_id in state.nodes:
                source_output = state.nodes[source_node_id].output
                if source_output is None:
                    # Source hasn't completed yet
                    return False
        # All generic sources have completed
        return True
    
    async def _handle_node_output(self, 
                                node: BaseNode, 
                                output: Any, 
                                state: WorkflowState) -> None:
        """Handle special output from certain node types"""
        node_def = node.get_definition()
        
        # Handle conditional nodes
        if node_def.id == 'conditional':
            # Store which branch was taken
            if isinstance(output, dict) and 'branch' in output:
                state.variables[f"{node.node_id}_branch"] = output['branch']
        
        # Handle loop nodes
        elif node_def.id == 'loop':
            # Could implement sub-workflow execution for loop body
            pass
        
        # Handle response nodes
        elif node_def.id == 'response' or node_def.id == 'response_formatter':
            # Mark this as the final output
            if isinstance(output, dict):
                # First check if response contains a nested response structure (from JSON formatting)
                response_data = output.get('response', output)
                
                # If response_data is itself a dict with a 'response' field, extract it
                if isinstance(response_data, dict) and 'response' in response_data:
                    # This handles the case where the formatter returns JSON with a response field
                    state.variables['_final_response'] = response_data['response']
                else:
                    # Otherwise try various fields
                    state.variables['_final_response'] = output.get('formatted_response', 
                                                                   output.get('response', 
                                                                   output.get('message', str(output))))
            else:
                state.variables['_final_response'] = output
                
        # Handle error context / result processor nodes
        elif node_def.id == 'error_context':
            # Check if this was actually a success response
            if isinstance(output, dict):
                error_response = output.get('error_response', {})
                if isinstance(error_response, dict) and error_response.get('success') is True:
                    # This is a successful operation, mark it as such for routing
                    state.variables['_operation_success'] = True
                    state.variables['_success_response'] = error_response
                    
                    # Store the final response directly to avoid unnecessary processing
                    state.variables['_final_response'] = error_response.get('response', str(error_response))


# Old WorkflowValidator removed - now using DynamicWorkflowValidator