from typing import Dict, Any, List, Optional, Tuple, Set, Union
import json
import asyncio
import heapq
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
from dataclasses import dataclass, field
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ExecutionStrategy(Enum):
    """Execution strategies for plan execution"""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    HYBRID = "hybrid"
    DEPENDENCY_AWARE = "dependency_aware"


class TaskStatus(Enum):
    """Status of individual tasks in a plan"""
    PENDING = "pending"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


@dataclass
class PlanTask:
    """Individual task within a plan"""
    id: str
    name: str
    description: str
    action: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    priority: int = 1
    estimated_duration: float = 0.0
    timeout: float = 300.0
    retry_count: int = 0
    max_retries: int = 3
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    execution_context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionPlan:
    """Complete execution plan with tasks and metadata"""
    id: str
    name: str
    description: str
    tasks: List[PlanTask]
    strategy: ExecutionStrategy = ExecutionStrategy.DEPENDENCY_AWARE
    max_parallel_tasks: int = 5
    overall_timeout: float = 3600.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class PlanExecutorNode(BaseNode):
    """
    Plan Executor node for complex plan execution with dependency management.
    Supports multiple execution strategies, error handling, recovery mechanisms,
    progress tracking, and dynamic plan adaptation.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.active_plans: Dict[str, ExecutionPlan] = {}
        self.execution_history = deque(maxlen=500)
        self.task_registry = {}
        self.execution_stats = {
            "total_plans_executed": 0,
            "successful_plans": 0,
            "failed_plans": 0,
            "average_execution_time": 0.0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "retry_success_rate": 0.0
        }
        self.performance_metrics = {
            "throughput": [],
            "success_rates": [],
            "resource_utilization": [],
            "adaptation_effectiveness": []
        }
        self.recovery_strategies = {
            "retry": self._retry_task,
            "skip": self._skip_task,
            "fallback": self._fallback_task,
            "escalate": self._escalate_task
        }
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="plan_executor",
            name="Plan Executor",
            category=NodeCategory.AGENT_CORE,
            description="Complex plan execution with dependency management and adaptive strategies",
            icon="🧠",
            inputs=[
                NodePort(
                    id="execution_plan",
                    name="Execution Plan",
                    type="object",
                    required=True,
                    description="Complete execution plan with tasks and dependencies"
                ),
                NodePort(
                    id="execution_context",
                    name="Execution Context",
                    type="object",
                    description="Runtime context and variables for execution"
                ),
                NodePort(
                    id="resource_constraints",
                    name="Resource Constraints",
                    type="object",
                    description="Resource limits and constraints"
                ),
                NodePort(
                    id="priority_adjustments",
                    name="Priority Adjustments",
                    type="object",
                    description="Dynamic priority adjustments for tasks"
                )
            ],
            outputs=[
                NodePort(
                    id="execution_result",
                    name="Execution Result",
                    type="object",
                    description="Complete execution results and status"
                ),
                NodePort(
                    id="progress_report",
                    name="Progress Report",
                    type="object",
                    description="Real-time progress tracking information"
                ),
                NodePort(
                    id="task_results",
                    name="Task Results",
                    type="array",
                    description="Individual task execution results"
                ),
                NodePort(
                    id="performance_metrics",
                    name="Performance Metrics",
                    type="object",
                    description="Execution performance and efficiency metrics"
                ),
                NodePort(
                    id="adaptation_report",
                    name="Adaptation Report",
                    type="object",
                    description="Dynamic adaptations made during execution"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "execution_strategy": {
                            "type": "string",
                            "title": "Execution Strategy",
                            "enum": ["sequential", "parallel", "hybrid", "dependency_aware"],
                            "default": "dependency_aware",
                            "description": "Strategy for executing plan tasks"
                        },
                        "max_parallel_tasks": {
                            "type": "integer",
                            "title": "Max Parallel Tasks",
                            "minimum": 1,
                            "maximum": 20,
                            "default": 5,
                            "description": "Maximum number of tasks to execute in parallel"
                        },
                        "overall_timeout": {
                            "type": "number",
                            "title": "Overall Timeout (seconds)",
                            "minimum": 60,
                            "maximum": 7200,
                            "default": 3600,
                            "description": "Maximum time for complete plan execution"
                        },
                        "task_timeout": {
                            "type": "number",
                            "title": "Default Task Timeout (seconds)",
                            "minimum": 10,
                            "maximum": 1800,
                            "default": 300,
                            "description": "Default timeout for individual tasks"
                        },
                        "retry_strategy": {
                            "type": "string",
                            "title": "Retry Strategy",
                            "enum": ["none", "simple", "exponential_backoff", "adaptive"],
                            "default": "exponential_backoff",
                            "description": "Strategy for retrying failed tasks"
                        },
                        "max_retries": {
                            "type": "integer",
                            "title": "Max Retries",
                            "minimum": 0,
                            "maximum": 10,
                            "default": 3,
                            "description": "Maximum number of retry attempts per task"
                        },
                        "failure_handling": {
                            "type": "string",
                            "title": "Failure Handling",
                            "enum": ["stop_on_failure", "continue_on_failure", "adaptive"],
                            "default": "adaptive",
                            "description": "How to handle task failures"
                        },
                        "progress_reporting": {
                            "type": "boolean",
                            "title": "Enable Progress Reporting",
                            "default": True,
                            "description": "Enable real-time progress reporting"
                        },
                        "dynamic_adaptation": {
                            "type": "boolean",
                            "title": "Enable Dynamic Adaptation",
                            "default": True,
                            "description": "Enable dynamic plan adaptation during execution"
                        },
                        "resource_optimization": {
                            "type": "boolean",
                            "title": "Enable Resource Optimization",
                            "default": True,
                            "description": "Optimize resource usage during execution"
                        },
                        "checkpoint_interval": {
                            "type": "integer",
                            "title": "Checkpoint Interval (tasks)",
                            "minimum": 1,
                            "maximum": 100,
                            "default": 10,
                            "description": "Interval for creating execution checkpoints"
                        }
                    },
                    "required": ["execution_strategy", "max_parallel_tasks"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute a complex plan with dependency management"""
        execution_plan_data = context.get("inputs", {}).get("execution_plan", {})
        execution_context = context.get("inputs", {}).get("execution_context", {})
        resource_constraints = context.get("inputs", {}).get("resource_constraints", {})
        priority_adjustments = context.get("inputs", {}).get("priority_adjustments", {})
        config = context.get("node_config", {})
        
        if not execution_plan_data:
            return {"success": False, "error": "Execution plan is required"}
        
        # Parse and validate execution plan
        try:
            execution_plan = await self._parse_execution_plan(execution_plan_data, config)
        except Exception as e:
            return {"success": False, "error": f"Invalid execution plan: {str(e)}"}
        
        # Apply priority adjustments
        if priority_adjustments:
            self._apply_priority_adjustments(execution_plan, priority_adjustments)
        
        self.execution_stats["total_plans_executed"] += 1
        plan_start_time = datetime.utcnow()
        
        try:
            # Initialize execution environment
            execution_env = await self._initialize_execution_environment(
                execution_plan, execution_context, resource_constraints, config
            )
            
            # Store active plan
            self.active_plans[execution_plan.id] = execution_plan
            
            # Execute plan based on strategy
            execution_result = await self._execute_plan(
                execution_plan, execution_env, config
            )
            
            # Generate progress report
            progress_report = await self._generate_progress_report(
                execution_plan, execution_result
            )
            
            # Generate performance metrics
            performance_metrics = await self._generate_performance_metrics(
                execution_plan, execution_result, plan_start_time
            )
            
            # Generate adaptation report
            adaptation_report = await self._generate_adaptation_report(
                execution_plan, execution_result
            )
            
            # Update statistics
            self._update_execution_stats(execution_result, plan_start_time)
            
            # Clean up
            if execution_plan.id in self.active_plans:
                del self.active_plans[execution_plan.id]
            
            return {
                "success": execution_result["success"],
                "execution_result": execution_result,
                "progress_report": progress_report,
                "task_results": execution_result.get("task_results", []),
                "performance_metrics": performance_metrics,
                "adaptation_report": adaptation_report,
                "metadata": {
                    "plan_id": execution_plan.id,
                    "execution_time": (datetime.utcnow() - plan_start_time).total_seconds(),
                    "tasks_executed": len(execution_plan.tasks),
                    "strategy_used": execution_plan.strategy.value,
                    "adaptations_made": len(adaptation_report.get("adaptations", []))
                }
            }
            
        except Exception as e:
            # Clean up on failure
            if execution_plan.id in self.active_plans:
                del self.active_plans[execution_plan.id]
                
            self.execution_stats["failed_plans"] += 1
            
            return {
                "success": False,
                "error": f"Plan execution failed: {str(e)}",
                "partial_results": getattr(self, '_partial_results', {}),
                "failed_at": datetime.utcnow().isoformat()
            }
    
    async def _parse_execution_plan(self, plan_data: Dict[str, Any], 
                                  config: Dict[str, Any]) -> ExecutionPlan:
        """Parse and validate execution plan from input data"""
        # Extract plan metadata
        plan_id = plan_data.get("id", f"plan_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
        plan_name = plan_data.get("name", "Unnamed Plan")
        plan_description = plan_data.get("description", "")
        
        # Parse execution strategy
        strategy_str = plan_data.get("strategy", config.get("execution_strategy", "dependency_aware"))
        strategy = ExecutionStrategy(strategy_str)
        
        # Parse tasks
        tasks_data = plan_data.get("tasks", [])
        tasks = []
        
        for task_data in tasks_data:
            task = PlanTask(
                id=task_data.get("id", f"task_{len(tasks)}"),
                name=task_data.get("name", "Unnamed Task"),
                description=task_data.get("description", ""),
                action=task_data.get("action", ""),
                parameters=task_data.get("parameters", {}),
                dependencies=task_data.get("dependencies", []),
                priority=task_data.get("priority", 1),
                estimated_duration=task_data.get("estimated_duration", 0.0),
                timeout=task_data.get("timeout", config.get("task_timeout", 300.0)),
                max_retries=task_data.get("max_retries", config.get("max_retries", 3))
            )
            tasks.append(task)
        
        # Validate dependencies
        task_ids = {task.id for task in tasks}
        for task in tasks:
            for dep_id in task.dependencies:
                if dep_id not in task_ids:
                    raise ValueError(f"Task {task.id} has invalid dependency: {dep_id}")
        
        # Create execution plan
        execution_plan = ExecutionPlan(
            id=plan_id,
            name=plan_name,
            description=plan_description,
            tasks=tasks,
            strategy=strategy,
            max_parallel_tasks=config.get("max_parallel_tasks", 5),
            overall_timeout=plan_data.get("timeout", config.get("overall_timeout", 3600.0)),
            metadata=plan_data.get("metadata", {})
        )
        
        return execution_plan
    
    async def _execute_plan(self, execution_plan: ExecutionPlan, 
                          execution_env: Dict[str, Any],
                          config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the plan based on the specified strategy"""
        strategy = execution_plan.strategy
        
        if strategy == ExecutionStrategy.SEQUENTIAL:
            return await self._execute_sequential(execution_plan, execution_env, config)
        elif strategy == ExecutionStrategy.PARALLEL:
            return await self._execute_parallel(execution_plan, execution_env, config)
        elif strategy == ExecutionStrategy.HYBRID:
            return await self._execute_hybrid(execution_plan, execution_env, config)
        elif strategy == ExecutionStrategy.DEPENDENCY_AWARE:
            return await self._execute_dependency_aware(execution_plan, execution_env, config)
        else:
            raise ValueError(f"Unknown execution strategy: {strategy}")
    
    async def _execute_dependency_aware(self, execution_plan: ExecutionPlan,
                                      execution_env: Dict[str, Any],
                                      config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute plan with full dependency awareness and optimal scheduling"""
        # Build dependency graph
        dependency_graph = self._build_dependency_graph(execution_plan.tasks)
        
        # Initialize task scheduling
        ready_queue = []  # Priority queue for ready tasks
        running_tasks: Dict[str, asyncio.Task] = {}
        completed_tasks: Set[str] = set()
        failed_tasks: Set[str] = set()
        task_results = {}
        
        # Find initially ready tasks (no dependencies)
        for task in execution_plan.tasks:
            if not task.dependencies:
                task.status = TaskStatus.READY
                heapq.heappush(ready_queue, (-task.priority, task))
        
        start_time = datetime.utcnow()
        adaptations_made = []
        
        # Main execution loop
        while (ready_queue or running_tasks) and \
              (datetime.utcnow() - start_time).total_seconds() < execution_plan.overall_timeout:
            
            # Start new tasks if resources available
            while (ready_queue and 
                   len(running_tasks) < execution_plan.max_parallel_tasks):
                
                _, task = heapq.heappop(ready_queue)
                task.status = TaskStatus.IN_PROGRESS
                task.start_time = datetime.utcnow()
                
                # Create and start task execution
                task_coroutine = self._execute_single_task(task, execution_env, config)
                running_task = asyncio.create_task(task_coroutine)
                running_tasks[task.id] = running_task
            
            # Wait for at least one task to complete
            if running_tasks:
                done, pending = await asyncio.wait(
                    running_tasks.values(),
                    return_when=asyncio.FIRST_COMPLETED,
                    timeout=1.0  # Check for new ready tasks regularly
                )
                
                # Process completed tasks
                for completed_task in done:
                    # Find which task completed
                    completed_task_id = None
                    for task_id, running_task in running_tasks.items():
                        if running_task == completed_task:
                            completed_task_id = task_id
                            break
                    
                    if completed_task_id:
                        task = next(t for t in execution_plan.tasks if t.id == completed_task_id)
                        
                        try:
                            # Get task result
                            task_result = await completed_task
                            task.result = task_result
                            task.end_time = datetime.utcnow()
                            
                            if task_result.get("success", False):
                                task.status = TaskStatus.COMPLETED
                                completed_tasks.add(task.id)
                                task_results[task.id] = task_result
                                
                                # Check for newly ready dependent tasks
                                newly_ready = self._find_newly_ready_tasks(
                                    execution_plan.tasks, completed_tasks, failed_tasks
                                )
                                for ready_task in newly_ready:
                                    ready_task.status = TaskStatus.READY
                                    heapq.heappush(ready_queue, (-ready_task.priority, ready_task))
                                
                            else:
                                # Handle task failure
                                await self._handle_task_failure(
                                    task, execution_plan, execution_env, config,
                                    ready_queue, failed_tasks, adaptations_made
                                )
                                
                        except Exception as e:
                            task.error = str(e)
                            task.status = TaskStatus.FAILED
                            task.end_time = datetime.utcnow()
                            await self._handle_task_failure(
                                task, execution_plan, execution_env, config,
                                ready_queue, failed_tasks, adaptations_made
                            )
                        
                        # Remove from running tasks
                        del running_tasks[completed_task_id]
            
            # Dynamic adaptation if enabled
            if config.get("dynamic_adaptation", True):
                adaptations = await self._apply_dynamic_adaptations(
                    execution_plan, running_tasks, ready_queue, 
                    completed_tasks, failed_tasks, execution_env
                )
                adaptations_made.extend(adaptations)
        
        # Cancel any remaining running tasks if timeout exceeded
        if running_tasks:
            for task in running_tasks.values():
                task.cancel()
            await asyncio.gather(*running_tasks.values(), return_exceptions=True)
        
        # Calculate final results
        total_tasks = len(execution_plan.tasks)
        completed_count = len(completed_tasks)
        failed_count = len(failed_tasks)
        success_rate = completed_count / total_tasks if total_tasks > 0 else 0.0
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        return {
            "success": success_rate >= 0.8,  # Consider successful if 80%+ tasks completed
            "execution_time": execution_time,
            "total_tasks": total_tasks,
            "completed_tasks": completed_count,
            "failed_tasks": failed_count,
            "success_rate": success_rate,
            "task_results": task_results,
            "adaptations_made": adaptations_made,
            "execution_summary": {
                "strategy": execution_plan.strategy.value,
                "parallel_efficiency": len(running_tasks) / execution_plan.max_parallel_tasks if execution_plan.max_parallel_tasks > 0 else 0.0,
                "average_task_time": execution_time / completed_count if completed_count > 0 else 0.0
            }
        }
    
    async def _execute_single_task(self, task: PlanTask, 
                                 execution_env: Dict[str, Any],
                                 config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single task with timeout and error handling"""
        try:
            # Apply task timeout
            timeout = task.timeout
            
            # Execute the task action
            if task.action in self.task_registry:
                # Use registered task handler
                task_handler = self.task_registry[task.action]
                result = await asyncio.wait_for(
                    task_handler(task.parameters, execution_env),
                    timeout=timeout
                )
            else:
                # Default task execution (simulation for now)
                result = await self._simulate_task_execution(task, execution_env)
            
            return {
                "success": True,
                "result": result,
                "execution_time": (datetime.utcnow() - task.start_time).total_seconds() if task.start_time else 0.0,
                "task_id": task.id
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Task {task.id} timed out after {timeout} seconds",
                "error_type": "timeout",
                "task_id": task.id
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "error_type": "execution_error",
                "task_id": task.id
            }
    
    async def _simulate_task_execution(self, task: PlanTask, 
                                     execution_env: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate task execution for demonstration purposes"""
        # Simulate work time based on estimated duration
        work_time = max(task.estimated_duration, 0.1)
        work_time = min(work_time, 5.0)  # Cap at 5 seconds for simulation
        
        await asyncio.sleep(work_time)
        
        # Simulate occasional failures (10% failure rate)
        import random
        if random.random() < 0.1:
            raise Exception(f"Simulated failure in task {task.id}")
        
        return {
            "task_output": f"Task {task.id} completed successfully",
            "parameters_processed": task.parameters,
            "execution_context": execution_env.get("task_context", {})
        }
    
    async def _handle_task_failure(self, task: PlanTask, execution_plan: ExecutionPlan,
                                 execution_env: Dict[str, Any], config: Dict[str, Any],
                                 ready_queue: List, failed_tasks: Set[str],
                                 adaptations_made: List) -> None:
        """Handle task failure with retry logic and recovery strategies"""
        failure_handling = config.get("failure_handling", "adaptive")
        retry_strategy = config.get("retry_strategy", "exponential_backoff")
        
        # Determine if task should be retried
        should_retry = (task.retry_count < task.max_retries and 
                       retry_strategy != "none")
        
        if should_retry:
            task.retry_count += 1
            task.status = TaskStatus.RETRYING
            
            # Calculate retry delay based on strategy
            if retry_strategy == "exponential_backoff":
                delay = min(2 ** task.retry_count, 60)  # Cap at 60 seconds
            elif retry_strategy == "adaptive":
                # Adaptive delay based on task complexity and previous failures
                base_delay = task.estimated_duration * 0.1
                delay = base_delay * (task.retry_count ** 1.5)
            else:  # simple
                delay = 5.0
            
            # Schedule retry
            await asyncio.sleep(delay)
            task.status = TaskStatus.READY
            heapq.heappush(ready_queue, (-task.priority, task))
            
            adaptations_made.append({
                "type": "task_retry",
                "task_id": task.id,
                "retry_count": task.retry_count,
                "delay": delay,
                "timestamp": datetime.utcnow().isoformat()
            })
            
        else:
            task.status = TaskStatus.FAILED
            failed_tasks.add(task.id)
            
            # Apply failure handling strategy
            if failure_handling == "stop_on_failure":
                # Mark all dependent tasks as skipped
                self._mark_dependent_tasks_skipped(task.id, execution_plan.tasks)
            elif failure_handling == "adaptive":
                # Try to find alternative paths or skip non-critical tasks
                adaptations = await self._apply_failure_adaptations(
                    task, execution_plan, execution_env
                )
                adaptations_made.extend(adaptations)
    
    def _build_dependency_graph(self, tasks: List[PlanTask]) -> Dict[str, List[str]]:
        """Build dependency graph for task scheduling"""
        graph = defaultdict(list)
        for task in tasks:
            for dep_id in task.dependencies:
                graph[dep_id].append(task.id)
        return dict(graph)
    
    def _find_newly_ready_tasks(self, tasks: List[PlanTask], 
                              completed_tasks: Set[str],
                              failed_tasks: Set[str]) -> List[PlanTask]:
        """Find tasks that are newly ready to execute"""
        ready_tasks = []
        for task in tasks:
            if (task.status == TaskStatus.PENDING and
                all(dep_id in completed_tasks for dep_id in task.dependencies)):
                ready_tasks.append(task)
        return ready_tasks
    
    # Additional execution strategies
    async def _execute_sequential(self, execution_plan: ExecutionPlan,
                                execution_env: Dict[str, Any],
                                config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tasks sequentially in order"""
        task_results = {}
        completed_count = 0
        failed_count = 0
        start_time = datetime.utcnow()
        
        for task in execution_plan.tasks:
            task.status = TaskStatus.IN_PROGRESS
            task.start_time = datetime.utcnow()
            
            result = await self._execute_single_task(task, execution_env, config)
            
            if result["success"]:
                task.status = TaskStatus.COMPLETED
                completed_count += 1
            else:
                task.status = TaskStatus.FAILED
                failed_count += 1
                
                if config.get("failure_handling", "adaptive") == "stop_on_failure":
                    break
            
            task_results[task.id] = result
            task.end_time = datetime.utcnow()
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        success_rate = completed_count / len(execution_plan.tasks) if execution_plan.tasks else 0.0
        
        return {
            "success": success_rate >= 0.8,
            "execution_time": execution_time,
            "total_tasks": len(execution_plan.tasks),
            "completed_tasks": completed_count,
            "failed_tasks": failed_count,
            "success_rate": success_rate,
            "task_results": task_results,
            "adaptations_made": [],
            "execution_summary": {
                "strategy": "sequential",
                "parallel_efficiency": 0.0,
                "average_task_time": execution_time / completed_count if completed_count > 0 else 0.0
            }
        }
    
    async def _execute_parallel(self, execution_plan: ExecutionPlan,
                              execution_env: Dict[str, Any], 
                              config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute all tasks in parallel (ignoring dependencies)"""
        start_time = datetime.utcnow()
        
        # Create tasks for all plan tasks
        running_tasks = {}
        for task in execution_plan.tasks:
            task.status = TaskStatus.IN_PROGRESS
            task.start_time = datetime.utcnow()
            task_coroutine = self._execute_single_task(task, execution_env, config)
            running_tasks[task.id] = asyncio.create_task(task_coroutine)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*running_tasks.values(), return_exceptions=True)
        
        # Process results
        task_results = {}
        completed_count = 0
        failed_count = 0
        
        for i, (task, result) in enumerate(zip(execution_plan.tasks, results)):
            task.end_time = datetime.utcnow()
            
            if isinstance(result, Exception):
                task.status = TaskStatus.FAILED
                task.error = str(result)
                failed_count += 1
                task_results[task.id] = {"success": False, "error": str(result)}
            else:
                if result.get("success", False):
                    task.status = TaskStatus.COMPLETED
                    completed_count += 1
                else:
                    task.status = TaskStatus.FAILED
                    failed_count += 1
                task_results[task.id] = result
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        success_rate = completed_count / len(execution_plan.tasks) if execution_plan.tasks else 0.0
        
        return {
            "success": success_rate >= 0.8,
            "execution_time": execution_time,
            "total_tasks": len(execution_plan.tasks),
            "completed_tasks": completed_count,
            "failed_tasks": failed_count,
            "success_rate": success_rate,
            "task_results": task_results,
            "adaptations_made": [],
            "execution_summary": {
                "strategy": "parallel",
                "parallel_efficiency": 1.0,
                "average_task_time": execution_time
            }
        }
    
    async def _execute_hybrid(self, execution_plan: ExecutionPlan,
                            execution_env: Dict[str, Any],
                            config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute with hybrid strategy (batched parallel execution)"""
        # Group tasks into batches based on dependencies
        batches = self._create_execution_batches(execution_plan.tasks)
        
        task_results = {}
        completed_count = 0
        failed_count = 0
        start_time = datetime.utcnow()
        
        for batch in batches:
            # Execute batch in parallel
            batch_tasks = {}
            for task in batch:
                task.status = TaskStatus.IN_PROGRESS
                task.start_time = datetime.utcnow()
                task_coroutine = self._execute_single_task(task, execution_env, config)
                batch_tasks[task.id] = asyncio.create_task(task_coroutine)
            
            # Wait for batch completion
            batch_results = await asyncio.gather(*batch_tasks.values(), return_exceptions=True)
            
            # Process batch results
            for task, result in zip(batch, batch_results):
                task.end_time = datetime.utcnow()
                
                if isinstance(result, Exception):
                    task.status = TaskStatus.FAILED
                    failed_count += 1
                    task_results[task.id] = {"success": False, "error": str(result)}
                else:
                    if result.get("success", False):
                        task.status = TaskStatus.COMPLETED
                        completed_count += 1
                    else:
                        task.status = TaskStatus.FAILED
                        failed_count += 1
                    task_results[task.id] = result
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        success_rate = completed_count / len(execution_plan.tasks) if execution_plan.tasks else 0.0
        
        return {
            "success": success_rate >= 0.8,
            "execution_time": execution_time,
            "total_tasks": len(execution_plan.tasks),
            "completed_tasks": completed_count,
            "failed_tasks": failed_count,
            "success_rate": success_rate,
            "task_results": task_results,
            "adaptations_made": [],
            "execution_summary": {
                "strategy": "hybrid",
                "parallel_efficiency": 0.7,
                "average_task_time": execution_time / len(batches) if batches else 0.0,
                "batches_executed": len(batches)
            }
        }
    
    def _create_execution_batches(self, tasks: List[PlanTask]) -> List[List[PlanTask]]:
        """Create batches of tasks that can be executed in parallel"""
        batches = []
        remaining_tasks = tasks.copy()
        completed_task_ids = set()
        
        while remaining_tasks:
            # Find tasks with satisfied dependencies
            ready_tasks = [
                task for task in remaining_tasks
                if all(dep_id in completed_task_ids for dep_id in task.dependencies)
            ]
            
            if not ready_tasks:
                # Deadlock detection - just take remaining tasks
                ready_tasks = remaining_tasks
            
            batches.append(ready_tasks)
            
            # Update completed tasks and remaining tasks
            for task in ready_tasks:
                completed_task_ids.add(task.id)
                remaining_tasks.remove(task)
        
        return batches
    
    # Helper methods for plan execution
    async def _initialize_execution_environment(self, execution_plan: ExecutionPlan,
                                              execution_context: Dict[str, Any],
                                              resource_constraints: Dict[str, Any],
                                              config: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize the execution environment"""
        return {
            "plan_context": execution_context,
            "resource_limits": resource_constraints,
            "shared_state": {},
            "task_context": {},
            "execution_metadata": {
                "plan_id": execution_plan.id,
                "start_time": datetime.utcnow().isoformat(),
                "config": config
            }
        }
    
    def _apply_priority_adjustments(self, execution_plan: ExecutionPlan, 
                                  adjustments: Dict[str, Any]) -> None:
        """Apply dynamic priority adjustments to tasks"""
        for task in execution_plan.tasks:
            if task.id in adjustments:
                adjustment = adjustments[task.id]
                if "priority" in adjustment:
                    task.priority = adjustment["priority"]
                if "timeout" in adjustment:
                    task.timeout = adjustment["timeout"]
    
    async def _apply_dynamic_adaptations(self, execution_plan: ExecutionPlan,
                                       running_tasks: Dict[str, asyncio.Task],
                                       ready_queue: List,
                                       completed_tasks: Set[str],
                                       failed_tasks: Set[str],
                                       execution_env: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply dynamic adaptations during execution"""
        adaptations = []
        
        # Resource optimization
        if len(running_tasks) < execution_plan.max_parallel_tasks // 2:
            # Increase parallelism if resources are underutilized
            execution_plan.max_parallel_tasks = min(
                execution_plan.max_parallel_tasks + 1, 10
            )
            adaptations.append({
                "type": "increase_parallelism",
                "new_limit": execution_plan.max_parallel_tasks,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Task priority adjustments based on runtime analysis
        for task in execution_plan.tasks:
            if task.status == TaskStatus.READY and task.estimated_duration > 300:
                # Boost priority for long-running tasks
                original_priority = task.priority
                task.priority = min(task.priority + 1, 10)
                if task.priority != original_priority:
                    adaptations.append({
                        "type": "priority_boost",
                        "task_id": task.id,
                        "old_priority": original_priority,
                        "new_priority": task.priority,
                        "timestamp": datetime.utcnow().isoformat()
                    })
        
        return adaptations
    
    # Statistics and reporting methods
    def _update_execution_stats(self, execution_result: Dict[str, Any], 
                              start_time: datetime) -> None:
        """Update execution statistics"""
        if execution_result["success"]:
            self.execution_stats["successful_plans"] += 1
        else:
            self.execution_stats["failed_plans"] += 1
        
        execution_time = execution_result["execution_time"]
        
        # Update average execution time
        total_plans = self.execution_stats["total_plans_executed"]
        current_avg = self.execution_stats["average_execution_time"]
        new_avg = ((current_avg * (total_plans - 1)) + execution_time) / total_plans
        self.execution_stats["average_execution_time"] = new_avg
        
        # Update task statistics
        self.execution_stats["tasks_completed"] += execution_result["completed_tasks"]
        self.execution_stats["tasks_failed"] += execution_result["failed_tasks"]
        
        # Store execution record
        execution_record = {
            "timestamp": start_time.isoformat(),
            "execution_time": execution_time,
            "success": execution_result["success"],
            "tasks_completed": execution_result["completed_tasks"],
            "tasks_failed": execution_result["failed_tasks"],
            "success_rate": execution_result["success_rate"]
        }
        self.execution_history.append(execution_record)
    
    async def _generate_progress_report(self, execution_plan: ExecutionPlan,
                                      execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive progress report"""
        return {
            "plan_id": execution_plan.id,
            "plan_name": execution_plan.name,
            "overall_progress": execution_result["success_rate"],
            "tasks_completed": execution_result["completed_tasks"],
            "tasks_failed": execution_result["failed_tasks"],
            "total_tasks": execution_result["total_tasks"],
            "execution_time": execution_result["execution_time"],
            "status": "completed" if execution_result["success"] else "failed",
            "task_breakdown": [
                {
                    "task_id": task.id,
                    "task_name": task.name,
                    "status": task.status.value,
                    "duration": (task.end_time - task.start_time).total_seconds() if task.start_time and task.end_time else 0.0,
                    "retry_count": task.retry_count
                }
                for task in execution_plan.tasks
            ]
        }
    
    async def _generate_performance_metrics(self, execution_plan: ExecutionPlan,
                                          execution_result: Dict[str, Any],
                                          start_time: datetime) -> Dict[str, Any]:
        """Generate performance metrics"""
        return {
            "throughput": execution_result["completed_tasks"] / execution_result["execution_time"] if execution_result["execution_time"] > 0 else 0.0,
            "success_rate": execution_result["success_rate"],
            "parallel_efficiency": execution_result["execution_summary"]["parallel_efficiency"],
            "average_task_time": execution_result["execution_summary"]["average_task_time"],
            "resource_utilization": len([t for t in execution_plan.tasks if t.status == TaskStatus.COMPLETED]) / execution_plan.max_parallel_tasks,
            "adaptations_effectiveness": len(execution_result.get("adaptations_made", [])) / len(execution_plan.tasks) if execution_plan.tasks else 0.0
        }
    
    async def _generate_adaptation_report(self, execution_plan: ExecutionPlan,
                                        execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate adaptation report"""
        return {
            "adaptations": execution_result.get("adaptations_made", []),
            "adaptation_count": len(execution_result.get("adaptations_made", [])),
            "adaptation_types": list(set(a["type"] for a in execution_result.get("adaptations_made", []))),
            "effectiveness_score": 0.8 if execution_result["success"] else 0.3,
            "recommendations": [
                "Consider increasing max_parallel_tasks for better throughput",
                "Implement task priority optimization",
                "Add more sophisticated retry strategies"
            ]
        }
    
    # Recovery strategy methods (referenced but not implemented)
    async def _retry_task(self, task: PlanTask, execution_env: Dict[str, Any]) -> Dict[str, Any]:
        """Retry a failed task"""
        return await self._execute_single_task(task, execution_env, {})
    
    async def _skip_task(self, task: PlanTask, execution_env: Dict[str, Any]) -> Dict[str, Any]:
        """Skip a failed task"""
        task.status = TaskStatus.SKIPPED
        return {"success": True, "result": "Task skipped", "task_id": task.id}
    
    async def _fallback_task(self, task: PlanTask, execution_env: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fallback for a failed task"""
        # Implement fallback logic
        return {"success": True, "result": "Fallback executed", "task_id": task.id}
    
    async def _escalate_task(self, task: PlanTask, execution_env: Dict[str, Any]) -> Dict[str, Any]:
        """Escalate a failed task"""
        # Implement escalation logic
        return {"success": False, "result": "Task escalated", "task_id": task.id}
    
    def _mark_dependent_tasks_skipped(self, failed_task_id: str, tasks: List[PlanTask]) -> None:
        """Mark dependent tasks as skipped when a dependency fails"""
        def mark_dependents(task_id: str):
            for task in tasks:
                if task_id in task.dependencies and task.status == TaskStatus.PENDING:
                    task.status = TaskStatus.SKIPPED
                    mark_dependents(task.id)  # Recursively mark dependents
        
        mark_dependents(failed_task_id)
    
    async def _apply_failure_adaptations(self, failed_task: PlanTask, 
                                       execution_plan: ExecutionPlan,
                                       execution_env: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply adaptations when a task fails"""
        adaptations = []
        
        # Check if task can be replaced with alternative
        if failed_task.priority <= 2:  # Low priority tasks can be skipped
            adaptations.append({
                "type": "task_skip",
                "task_id": failed_task.id,
                "reason": "Low priority task failure",
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Boost priority of alternative paths
        for task in execution_plan.tasks:
            if (task.status == TaskStatus.PENDING and 
                failed_task.id not in task.dependencies):
                original_priority = task.priority
                task.priority = min(task.priority + 1, 10)
                if task.priority != original_priority:
                    adaptations.append({
                        "type": "priority_boost_alternative",
                        "task_id": task.id,
                        "old_priority": original_priority,
                        "new_priority": task.priority,
                        "reason": f"Compensation for failed task {failed_task.id}",
                        "timestamp": datetime.utcnow().isoformat()
                    })
        
        return adaptations

    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        
        return f'''
# Plan Executor system initialization
plan_executor = PlanExecutorSystem(
    execution_strategy="{config.get('execution_strategy', 'dependency_aware')}",
    max_parallel_tasks={config.get('max_parallel_tasks', 5)},
    overall_timeout={config.get('overall_timeout', 3600)},
    retry_strategy="{config.get('retry_strategy', 'exponential_backoff')}",
    failure_handling="{config.get('failure_handling', 'adaptive')}"
)

# Define execution plan
execution_plan = {{
    "id": "complex_task_plan",
    "name": "Multi-Step Task Execution",
    "description": "Execute complex multi-step tasks with dependencies",
    "strategy": "{config.get('execution_strategy', 'dependency_aware')}",
    "tasks": [
        {{
            "id": "data_collection",
            "name": "Data Collection",
            "description": "Collect required data from sources",
            "action": "collect_data",
            "parameters": {{"sources": data_sources, "filters": data_filters}},
            "dependencies": [],
            "priority": 5,
            "estimated_duration": 30.0,
            "timeout": 300.0
        }},
        {{
            "id": "data_processing", 
            "name": "Data Processing",
            "description": "Process and transform collected data",
            "action": "process_data",
            "parameters": {{"processing_rules": processing_config}},
            "dependencies": ["data_collection"],
            "priority": 4,
            "estimated_duration": 60.0,
            "timeout": 600.0
        }},
        {{
            "id": "analysis",
            "name": "Data Analysis",
            "description": "Analyze processed data for insights",
            "action": "analyze_data",
            "parameters": {{"analysis_type": "comprehensive"}},
            "dependencies": ["data_processing"],
            "priority": 3,
            "estimated_duration": 120.0,
            "timeout": 900.0
        }},
        {{
            "id": "report_generation",
            "name": "Report Generation",
            "description": "Generate final report with findings",
            "action": "generate_report",
            "parameters": {{"format": "detailed", "include_charts": True}},
            "dependencies": ["analysis"],
            "priority": 2,
            "estimated_duration": 45.0,
            "timeout": 450.0
        }}
    ]
}}

# Execute the plan
execution_result = await plan_executor.execute({{
    "execution_plan": execution_plan,
    "execution_context": {{
        "user_id": user_id,
        "session_id": session_id,
        "workspace": workspace_config,
        "shared_resources": shared_resources
    }},
    "resource_constraints": {{
        "max_memory": "4GB",
        "max_cpu_cores": 4,
        "storage_limit": "10GB",
        "network_bandwidth": "100Mbps"
    }},
    "priority_adjustments": {{
        "urgent_task_id": {{"priority": 10, "timeout": 180.0}}
    }}
}})

# Process execution results
if execution_result["success"]:
    progress_report = execution_result["progress_report"]
    performance_metrics = execution_result["performance_metrics"]
    task_results = execution_result["task_results"]
    
    # Success metrics and reporting
    success_rate = progress_report["overall_progress"]
    execution_time = progress_report["execution_time"]
    throughput = performance_metrics["throughput"]
    
    # Task-specific results processing
    final_results = {{}}
    for task_id, task_result in task_results.items():
        if task_result["success"]:
            final_results[task_id] = task_result["result"]
    
    # Adaptation insights
    adaptation_report = execution_result["adaptation_report"]
    adaptations_made = adaptation_report["adaptations"]
    
    # Enhanced response with execution intelligence
    intelligent_response = f"""
    Plan Execution Completed: {{success_rate:.1%}} success rate
    
    Execution Summary:
    - Total Time: {{execution_time:.1f}} seconds
    - Tasks Completed: {{progress_report["tasks_completed"]}}/{{progress_report["total_tasks"]}}
    - Throughput: {{throughput:.2f}} tasks/second
    - Adaptations Made: {{len(adaptations_made)}}
    
    Key Results:
    {{chr(10).join([f"- {{task_id}}: {{result.get('task_output', 'Completed')}}" for task_id, result in final_results.items()][:3])}}
    
    Performance Insights:
    - Parallel Efficiency: {{performance_metrics["parallel_efficiency"]:.1%}}
    - Resource Utilization: {{performance_metrics["resource_utilization"]:.1%}}
    - Adaptation Effectiveness: {{performance_metrics["adaptations_effectiveness"]:.1%}}
    """
    
    # Dynamic plan optimization for future executions
    optimization_recommendations = adaptation_report["recommendations"]
    
else:
    # Handle execution failure
    error_analysis = execution_result.get("error", "Unknown execution error")
    partial_results = execution_result.get("partial_results", {{}})
    
    failure_response = f"""
    Plan Execution Failed: {{error_analysis}}
    
    Partial Results Available: {{len(partial_results)}} tasks completed
    Recovery Options: Retry with adjusted parameters, Execute remaining tasks, Alternative plan
    """
'''