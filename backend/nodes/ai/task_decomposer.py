"""
Task Decomposition Node
=======================
Breaks down complex tasks into smaller, manageable subtasks for agent execution.
"""

from typing import Dict, Any, List
import json
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class TaskDecomposerNode(BaseNode):
    """Decomposes complex tasks into manageable subtasks"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="task_decomposer",
            name="Task Decomposer",
            category=NodeCategory.AGENT_CORE,
            description="Breaks down complex tasks into smaller, executable subtasks",
            icon="🧠",
            inputs=[
                NodePort(
                    id="task",
                    name="Task",
                    type="string",
                    required=True,
                    description="Complex task to decompose"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    required=False,
                    description="Additional context for decomposition"
                ),
                NodePort(
                    id="available_tools",
                    name="Available Tools",
                    type="array",
                    required=False,
                    description="List of available tools/actions"
                )
            ],
            outputs=[
                NodePort(
                    id="subtasks",
                    name="Subtasks",
                    type="array",
                    description="List of decomposed subtasks"
                ),
                NodePort(
                    id="execution_plan",
                    name="Execution Plan",
                    type="object",
                    description="Structured plan with dependencies"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "decomposition_strategy": {
                            "type": "string",
                            "enum": ["llm", "template", "hybrid"],
                            "default": "hybrid",
                            "title": "Decomposition Strategy",
                            "description": "How to break down tasks: LLM (flexible), Template (fast), Hybrid (best of both)"
                        },
                        "max_depth": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 10,
                            "default": 3,
                            "title": "Maximum Decomposition Depth",
                            "description": "How deep to break down tasks (1=simple, 3=standard, 5=complex, 10=research)"
                        },
                        "parallel_execution": {
                            "type": "boolean",
                            "default": True,
                            "title": "Allow Parallel Execution",
                            "description": "Execute independent subtasks simultaneously for better performance"
                        },
                        "max_parallel_tasks": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 20,
                            "default": 5,
                            "title": "Max Parallel Tasks",
                            "description": "Maximum number of tasks to execute simultaneously (prevents resource overload)"
                        },
                        "timeout_per_task": {
                            "type": "integer",
                            "minimum": 10,
                            "maximum": 3600,
                            "default": 60,
                            "title": "Timeout Per Task (seconds)",
                            "description": "Maximum time allowed for each subtask (10s-1hr range)"
                        },
                        "total_timeout": {
                            "type": "integer",
                            "minimum": 60,
                            "maximum": 7200,
                            "default": 1800,
                            "title": "Total Workflow Timeout (seconds)",
                            "description": "Maximum time for entire decomposition workflow (1min-2hr range)"
                        },
                        "confidence_threshold": {
                            "type": "number",
                            "minimum": 0.1,
                            "maximum": 1.0,
                            "default": 0.7,
                            "title": "Confidence Threshold",
                            "description": "Minimum confidence for decomposition (0.5=creative, 0.7=balanced, 0.9=conservative)"
                        },
                        "retry_attempts": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 10,
                            "default": 3,
                            "title": "Retry Attempts",
                            "description": "Number of retry attempts for failed decomposition"
                        },
                        "error_handling": {
                            "type": "string",
                            "enum": ["abort", "continue", "fallback"],
                            "default": "fallback",
                            "title": "Error Handling Strategy",
                            "description": "How to handle errors: abort (stop), continue (skip), fallback (use simpler method)"
                        },
                        "enable_validation": {
                            "type": "boolean",
                            "default": True,
                            "title": "Enable Task Validation",
                            "description": "Validate decomposed tasks for completeness and feasibility"
                        },
                        "llm_model": {
                            "type": "string",
                            "enum": ["gpt-4", "gpt-3.5-turbo", "claude-3-haiku", "custom"],
                            "default": "gpt-3.5-turbo",
                            "title": "LLM Model",
                            "description": "Language model for intelligent decomposition (gpt-3.5 recommended for cost/performance)"
                        },
                        "templates": {
                            "type": "object",
                            "title": "Custom Templates",
                            "description": "Define custom decomposition templates for specific task types",
                            "additionalProperties": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "default": {}
                        }
                    },
                    "required": ["decomposition_strategy"],
                    "additionalProperties": False
                },
                examples=[
                    {
                        "name": "Standard Workflow",
                        "description": "Balanced configuration for most business workflows",
                        "config": {
                            "decomposition_strategy": "hybrid",
                            "max_depth": 3,
                            "parallel_execution": True,
                            "max_parallel_tasks": 5,
                            "confidence_threshold": 0.7,
                            "error_handling": "fallback"
                        }
                    },
                    {
                        "name": "Research & Analysis",
                        "description": "Deep decomposition for complex analytical tasks",
                        "config": {
                            "decomposition_strategy": "llm",
                            "max_depth": 5,
                            "parallel_execution": True,
                            "max_parallel_tasks": 8,
                            "timeout_per_task": 300,
                            "total_timeout": 3600,
                            "confidence_threshold": 0.6,
                            "llm_model": "gpt-4"
                        }
                    },
                    {
                        "name": "Production Pipeline",
                        "description": "Fast, reliable configuration for production systems",
                        "config": {
                            "decomposition_strategy": "template",
                            "max_depth": 2,
                            "parallel_execution": False,
                            "timeout_per_task": 30,
                            "confidence_threshold": 0.8,
                            "retry_attempts": 5,
                            "error_handling": "abort",
                            "enable_validation": True,
                            "templates": {
                                "data_processing": ["validate_input", "transform_data", "store_output"],
                                "user_workflow": ["authenticate", "execute_action", "log_result"]
                            }
                        }
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute task decomposition with intelligent breakdown strategies"""
        import re
        from typing import List, Dict, Set
        
        # Get inputs from context
        inputs = context.get('inputs', {})
        task = inputs.get('task', '')
        task_context = inputs.get('context', {})
        available_tools = inputs.get('available_tools', [])
        
        if not task:
            return {
                'subtasks': [],
                'execution_plan': {},
                'error': 'No task provided'
            }
        
        # Get configuration
        strategy = self.config.get('decomposition_strategy', 'hybrid')
        max_depth = self.config.get('max_depth', 3)
        parallel_execution = self.config.get('parallel_execution', True)
        max_parallel_tasks = self.config.get('max_parallel_tasks', 5)
        confidence_threshold = self.config.get('confidence_threshold', 0.7)
        error_handling = self.config.get('error_handling', 'fallback')
        templates = self.config.get('templates', {})
        
        try:
            # Analyze task complexity and type
            task_analysis = self._analyze_task(task, task_context)
            
            # Generate subtasks based on strategy
            if strategy == 'template':
                subtasks = await self._template_decomposition(
                    task, task_analysis, templates, available_tools
                )
            elif strategy == 'llm':
                subtasks = await self._llm_decomposition(
                    task, task_context, available_tools, max_depth
                )
            else:  # hybrid
                subtasks = await self._hybrid_decomposition(
                    task, task_analysis, templates, available_tools, max_depth
                )
            
            # Validate and enhance subtasks
            subtasks = self._validate_subtasks(subtasks, available_tools)
            
            # Generate execution plan
            execution_plan = self._generate_execution_plan(
                subtasks, parallel_execution, max_parallel_tasks
            )
            
            # Add confidence scores
            for subtask in subtasks:
                subtask['confidence'] = self._calculate_confidence(subtask, task_analysis)
            
            return {
                'subtasks': subtasks,
                'execution_plan': execution_plan,
                'task_analysis': task_analysis,
                'strategy_used': strategy,
                'total_subtasks': len(subtasks),
                'estimated_duration': self._estimate_duration(subtasks),
                'parallel_groups': execution_plan.get('parallel_groups', 0)
            }
            
        except Exception as e:
            # Fallback to simple decomposition
            if error_handling == 'fallback':
                fallback_subtasks = self._simple_fallback_decomposition(task, available_tools)
                return {
                    'subtasks': fallback_subtasks,
                    'execution_plan': {'sequential': True, 'parallel_groups': 0},
                    'strategy_used': 'fallback',
                    'error': f'Main decomposition failed, using fallback: {str(e)}'
                }
            else:
                return {
                    'subtasks': [],
                    'execution_plan': {},
                    'error': f'Task decomposition failed: {str(e)}'
                }
    
    def _analyze_task(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze task to determine complexity, type, and decomposition hints"""
        import re
        
        task_lower = task.lower()
        
        # Detect task patterns and keywords
        patterns = {
            'data_processing': ['process', 'transform', 'clean', 'validate', 'parse', 'convert'],
            'api_integration': ['api', 'fetch', 'request', 'webhook', 'endpoint', 'service'],
            'workflow': ['workflow', 'process', 'step', 'sequence', 'flow'],
            'analysis': ['analyze', 'report', 'calculate', 'compare', 'evaluate', 'assess'],
            'automation': ['automate', 'schedule', 'trigger', 'batch', 'bulk'],
            'communication': ['send', 'notify', 'email', 'message', 'alert', 'report'],
            'search': ['search', 'find', 'query', 'retrieve', 'lookup', 'filter']
        }
        
        detected_types = []
        for task_type, keywords in patterns.items():
            if any(keyword in task_lower for keyword in keywords):
                detected_types.append(task_type)
        
        # Estimate complexity based on indicators
        complexity_indicators = {
            'high': ['complex', 'multiple', 'integrate', 'comprehensive', 'detailed', 'advanced'],
            'medium': ['process', 'analyze', 'generate', 'create', 'update', 'manage'],
            'low': ['get', 'fetch', 'send', 'simple', 'basic', 'quick']
        }
        
        complexity = 'medium'  # default
        for level, indicators in complexity_indicators.items():
            if any(indicator in task_lower for indicator in indicators):
                complexity = level
                break
        
        # Count actionable verbs
        action_verbs = re.findall(r'\b(get|fetch|send|create|update|delete|process|analyze|generate|validate|transform|integrate|schedule|notify|search|find|calculate|compare|report)\b', task_lower)
        
        return {
            'types': detected_types,
            'complexity': complexity,
            'action_count': len(set(action_verbs)),
            'estimated_steps': min(max(len(set(action_verbs)), 2), 10),
            'has_conditions': any(word in task_lower for word in ['if', 'when', 'unless', 'condition']),
            'has_loops': any(word in task_lower for word in ['each', 'every', 'all', 'multiple', 'batch']),
            'has_dependencies': any(word in task_lower for word in ['after', 'before', 'then', 'depend', 'require'])
        }
    
    async def _template_decomposition(self, task: str, analysis: Dict, 
                                     templates: Dict, available_tools: List[Dict]) -> List[Dict]:
        """Use predefined templates for task decomposition"""
        subtasks = []
        
        # Check for matching templates
        template_used = None
        for template_type in analysis['types']:
            if template_type in templates:
                template_used = template_type
                break
        
        if template_used:
            # Use custom template
            template_steps = templates[template_used]
        else:
            # Use built-in templates
            if 'data_processing' in analysis['types']:
                template_steps = ['validate_input', 'process_data', 'transform_output', 'store_result']
            elif 'api_integration' in analysis['types']:
                template_steps = ['prepare_request', 'make_api_call', 'handle_response', 'process_result']
            elif 'workflow' in analysis['types']:
                template_steps = ['initialize', 'execute_main_logic', 'handle_errors', 'finalize']
            else:
                # Generic template
                template_steps = ['prepare', 'execute', 'validate', 'finalize']
        
        # Convert template steps to subtasks
        for i, step in enumerate(template_steps):
            # Try to match step to available tools
            matched_tool = self._match_step_to_tool(step, available_tools)
            
            subtasks.append({
                'id': f'task_{i+1}',
                'description': f'{step.replace("_", " ").title()}: {task}',
                'step_type': step,
                'tool': matched_tool.get('name', 'manual') if matched_tool else 'manual',
                'parameters': self._extract_parameters_for_step(step, task),
                'dependencies': [f'task_{i}'] if i > 0 else [],
                'estimated_duration': 300,  # 5 minutes default
                'priority': 'high' if i == 0 or step in ['execute', 'execute_main_logic'] else 'medium'
            })
        
        return subtasks
    
    async def _llm_decomposition(self, task: str, context: Dict, 
                               available_tools: List[Dict], max_depth: int) -> List[Dict]:
        """Use LLM-based decomposition (simulated for now)"""
        # This would normally call an LLM API, but we'll simulate intelligent decomposition
        
        # Analyze task structure
        sentences = [s.strip() for s in task.split('.') if s.strip()]
        
        subtasks = []
        task_id = 1
        
        # Break down by sentences and logical components
        for sentence in sentences:
            if len(sentence) < 10:
                continue
                
            # Extract action and object
            action_match = re.search(r'\b(get|fetch|send|create|update|delete|process|analyze|generate|validate|transform|integrate|schedule|notify|search|find|calculate|compare|report)\b', sentence.lower())
            
            if action_match:
                action = action_match.group(1)
                
                # Find best matching tool
                matched_tool = None
                for tool in available_tools:
                    tool_name = tool.get('name', '').lower()
                    tool_desc = tool.get('description', '').lower()
                    if action in tool_name or action in tool_desc:
                        matched_tool = tool
                        break
                
                subtasks.append({
                    'id': f'task_{task_id}',
                    'description': sentence,
                    'action': action,
                    'tool': matched_tool.get('name', 'manual') if matched_tool else 'manual',
                    'parameters': self._extract_parameters_from_text(sentence),
                    'dependencies': [],
                    'estimated_duration': 180,
                    'priority': 'high' if action in ['create', 'process', 'analyze'] else 'medium'
                })
                task_id += 1
        
        # If no clear structure found, create generic subtasks
        if not subtasks:
            subtasks = [
                {
                    'id': 'task_1',
                    'description': f'Initialize and prepare for: {task}',
                    'action': 'prepare',
                    'tool': 'manual',
                    'parameters': {},
                    'dependencies': [],
                    'estimated_duration': 120,
                    'priority': 'high'
                },
                {
                    'id': 'task_2', 
                    'description': f'Execute main task: {task}',
                    'action': 'execute',
                    'tool': available_tools[0].get('name', 'manual') if available_tools else 'manual',
                    'parameters': {'task': task},
                    'dependencies': ['task_1'],
                    'estimated_duration': 300,
                    'priority': 'high'
                },
                {
                    'id': 'task_3',
                    'description': f'Validate and finalize: {task}',
                    'action': 'finalize',
                    'tool': 'manual',
                    'parameters': {},
                    'dependencies': ['task_2'],
                    'estimated_duration': 120,
                    'priority': 'medium'
                }
            ]
        
        return subtasks[:max_depth * 2]  # Limit based on max depth
    
    async def _hybrid_decomposition(self, task: str, analysis: Dict, templates: Dict, 
                                  available_tools: List[Dict], max_depth: int) -> List[Dict]:
        """Combine template and LLM approaches for optimal decomposition"""
        
        # Start with template decomposition
        template_subtasks = await self._template_decomposition(task, analysis, templates, available_tools)
        
        # Enhance with LLM insights if complexity is high
        if analysis['complexity'] == 'high' or analysis['action_count'] > 3:
            llm_subtasks = await self._llm_decomposition(task, {}, available_tools, max_depth)
            
            # Merge insights: use template structure but enhance with LLM details
            for i, template_task in enumerate(template_subtasks):
                if i < len(llm_subtasks):
                    llm_task = llm_subtasks[i]
                    # Keep template structure but use LLM description if more detailed
                    if len(llm_task['description']) > len(template_task['description']):
                        template_task['description'] = llm_task['description']
                    # Merge parameters
                    template_task['parameters'].update(llm_task.get('parameters', {}))
        
        return template_subtasks
    
    def _match_step_to_tool(self, step: str, available_tools: List[Dict]) -> Dict:
        """Match a decomposition step to the best available tool"""
        step_lower = step.lower()
        
        # Direct keyword matching
        for tool in available_tools:
            tool_name = tool.get('name', '').lower()
            tool_desc = tool.get('description', '').lower()
            
            # Check for keyword overlap
            if step_lower in tool_name or step_lower in tool_desc:
                return tool
            
            # Check for action mappings
            action_mappings = {
                'validate': ['validate', 'check', 'verify'],
                'process': ['process', 'transform', 'execute'],
                'store': ['store', 'save', 'database', 'persist'],
                'fetch': ['fetch', 'get', 'retrieve', 'request'],
                'send': ['send', 'post', 'notify', 'webhook']
            }
            
            for action, keywords in action_mappings.items():
                if action in step_lower and any(keyword in tool_name or keyword in tool_desc for keyword in keywords):
                    return tool
        
        return {}
    
    def _extract_parameters_for_step(self, step: str, task: str) -> Dict:
        """Extract relevant parameters for a decomposition step"""
        import re
        
        # Extract potential parameters from task text
        params = {}
        
        # Look for quoted strings (potential values)
        quoted_strings = re.findall(r'"([^"]*)"', task)
        if quoted_strings:
            params['values'] = quoted_strings
        
        # Look for URLs
        urls = re.findall(r'https?://[^\s]+', task)
        if urls:
            params['urls'] = urls
        
        # Look for file paths
        file_paths = re.findall(r'[^\s]*\.[a-zA-Z]{2,4}', task)
        if file_paths:
            params['files'] = file_paths
        
        # Step-specific parameters
        if 'validate' in step:
            params['validation_rules'] = 'default'
        elif 'store' in step:
            params['storage_location'] = 'default'
        elif 'process' in step:
            params['processing_mode'] = 'standard'
        
        return params
    
    def _extract_parameters_from_text(self, text: str) -> Dict:
        """Extract parameters from natural language text"""
        import re
        
        params = {}
        
        # Extract numbers
        numbers = re.findall(r'\b\d+\b', text)
        if numbers:
            params['numbers'] = [int(n) for n in numbers]
        
        # Extract quoted content
        quoted = re.findall(r'"([^"]*)"', text)
        if quoted:
            params['quoted_content'] = quoted
        
        # Extract email addresses
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        if emails:
            params['emails'] = emails
        
        return params
    
    def _validate_subtasks(self, subtasks: List[Dict], available_tools: List[Dict]) -> List[Dict]:
        """Validate and clean up generated subtasks"""
        valid_subtasks = []
        tool_names = {tool.get('name', '') for tool in available_tools}
        
        for subtask in subtasks:
            # Ensure required fields
            if not subtask.get('id'):
                subtask['id'] = f"task_{len(valid_subtasks) + 1}"
            
            if not subtask.get('description'):
                subtask['description'] = f"Subtask {subtask['id']}"
            
            # Validate tool exists
            tool_name = subtask.get('tool', 'manual')
            if tool_name != 'manual' and tool_name not in tool_names:
                subtask['tool'] = 'manual'
                subtask['tool_warning'] = f"Tool '{tool_name}' not available, using manual"
            
            # Ensure parameters is a dict
            if not isinstance(subtask.get('parameters'), dict):
                subtask['parameters'] = {}
            
            # Ensure dependencies is a list
            if not isinstance(subtask.get('dependencies'), list):
                subtask['dependencies'] = []
            
            valid_subtasks.append(subtask)
        
        return valid_subtasks
    
    def _generate_execution_plan(self, subtasks: List[Dict], parallel_execution: bool, 
                               max_parallel_tasks: int) -> Dict:
        """Generate execution plan with dependency resolution"""
        if not parallel_execution:
            return {
                'sequential': True,
                'parallel_groups': 0,
                'execution_order': [task['id'] for task in subtasks]
            }
        
        # Build dependency graph
        dependencies = {}
        for task in subtasks:
            dependencies[task['id']] = task.get('dependencies', [])
        
        # Group tasks by dependency level
        parallel_groups = []
        remaining_tasks = set(task['id'] for task in subtasks)
        
        while remaining_tasks:
            # Find tasks with no unresolved dependencies
            ready_tasks = []
            for task_id in remaining_tasks:
                task_deps = dependencies[task_id]
                if all(dep not in remaining_tasks for dep in task_deps):
                    ready_tasks.append(task_id)
            
            if not ready_tasks:
                # Circular dependency or error - add remaining tasks sequentially
                ready_tasks = list(remaining_tasks)
            
            # Limit parallel tasks
            if len(ready_tasks) > max_parallel_tasks:
                # Split into multiple groups
                for i in range(0, len(ready_tasks), max_parallel_tasks):
                    group = ready_tasks[i:i + max_parallel_tasks]
                    parallel_groups.append(group)
            else:
                parallel_groups.append(ready_tasks)
            
            # Remove processed tasks
            for task_id in ready_tasks:
                remaining_tasks.discard(task_id)
            
            if len(parallel_groups) > 20:  # Safety limit
                break
        
        return {
            'sequential': False,
            'parallel_groups': len(parallel_groups),
            'groups': parallel_groups,
            'estimated_parallel_time': max(len(group) for group in parallel_groups) if parallel_groups else 0
        }
    
    def _calculate_confidence(self, subtask: Dict, analysis: Dict) -> float:
        """Calculate confidence score for a subtask"""
        confidence = 0.7  # Base confidence
        
        # Boost confidence if tool is available
        if subtask.get('tool') != 'manual':
            confidence += 0.2
        
        # Boost confidence if parameters are extracted
        if subtask.get('parameters'):
            confidence += 0.1
        
        # Reduce confidence for high complexity tasks
        if analysis['complexity'] == 'high':
            confidence -= 0.1
        
        # Boost confidence for template-based tasks
        if subtask.get('step_type'):
            confidence += 0.1
        
        return min(1.0, max(0.1, confidence))
    
    def _estimate_duration(self, subtasks: List[Dict]) -> int:
        """Estimate total execution duration in seconds"""
        total_duration = 0
        for subtask in subtasks:
            duration = subtask.get('estimated_duration', 300)  # 5 min default
            total_duration += duration
        
        return total_duration
    
    def _simple_fallback_decomposition(self, task: str, available_tools: List[Dict]) -> List[Dict]:
        """Simple fallback decomposition when main strategies fail"""
        return [
            {
                'id': 'task_1',
                'description': f'Prepare and validate inputs for: {task}',
                'tool': 'manual',
                'parameters': {},
                'dependencies': [],
                'estimated_duration': 120,
                'priority': 'high',
                'confidence': 0.6
            },
            {
                'id': 'task_2',
                'description': f'Execute primary task: {task}',
                'tool': available_tools[0].get('name', 'manual') if available_tools else 'manual',
                'parameters': {'task': task},
                'dependencies': ['task_1'],
                'estimated_duration': 300,
                'priority': 'high',
                'confidence': 0.5
            },
            {
                'id': 'task_3',
                'description': f'Verify and finalize results for: {task}',
                'tool': 'manual',
                'parameters': {},
                'dependencies': ['task_2'],
                'estimated_duration': 120,
                'priority': 'medium',
                'confidence': 0.6
            }
        ]
    
    def generate_code(self, language: str = "python") -> str:
        config = self.config
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Decompose complex tasks into subtasks"""
    import json
    
    task = input_data.get('task', '')
    task_context = input_data.get('context', {{}})
    available_tools = input_data.get('available_tools', [])
    
    strategy = '{config.get('decomposition_strategy', 'llm')}'
    max_depth = {config.get('max_depth', 3)}
    allow_parallel = {config.get('parallel_execution', True)}
    
    if strategy == 'llm':
        # LLM-based decomposition
        import openai
        
        tools_list = ', '.join([t.get('name', '') for t in available_tools]) if available_tools else 'none'
        system_prompt = f"""You are a task decomposition expert. Break down the given task into smaller, executable subtasks.
Consider the available tools: {{tools_list}}
Return a JSON object with:
- subtasks: array of subtask objects with 'id', 'description', 'tool', 'parameters', 'dependencies'
- execution_plan: object with 'parallel_groups' if tasks can be done in parallel"""
        
        try:
            # Mock LLM response for now
            subtasks = [
                {{
                    'id': 'task_1',
                    'description': f'Initial step for: {{task[:50]}}...',
                    'tool': available_tools[0]['name'] if available_tools else 'unknown',
                    'parameters': {{}},
                    'dependencies': []
                }},
                {{
                    'id': 'task_2',
                    'description': f'Follow-up step for: {{task[:50]}}...',
                    'tool': available_tools[1]['name'] if len(available_tools) > 1 else 'unknown',
                    'parameters': {{}},
                    'dependencies': ['task_1']
                }}
            ]
            
            execution_plan = {{
                'total_steps': len(subtasks),
                'parallel_groups': [[subtasks[0]], [subtasks[1]]] if not allow_parallel else [[subtasks[0], subtasks[1]]],
                'estimated_duration': len(subtasks) * 5  # Mock estimation
            }}
            
        except Exception as e:
            # Fallback to template-based
            subtasks = [{{
                'id': 'task_1',
                'description': task,
                'tool': 'unknown',
                'parameters': {{}},
                'dependencies': []
            }}]
            execution_plan = {{'total_steps': 1, 'parallel_groups': [[subtasks[0]]]}}
    
    elif strategy == 'template':
        # Template-based decomposition
        templates = {{
            'create': ['validate_input', 'check_permissions', 'create_resource', 'return_result'],
            'update': ['fetch_current', 'validate_changes', 'apply_updates', 'return_result'],
            'search': ['parse_query', 'execute_search', 'filter_results', 'return_results'],
            'analyze': ['collect_data', 'process_data', 'generate_insights', 'create_report']
        }}
        
        # Detect task type
        task_lower = task.lower()
        task_type = 'create'
        for key in templates:
            if key in task_lower:
                task_type = key
                break
        
        subtasks = []
        for i, step in enumerate(templates.get(task_type, ['execute_task'])):
            subtasks.append({{
                'id': f'task_{{i+1}}',
                'description': f'{{step}} for: {{task[:50]}}...',
                'tool': 'unknown',
                'parameters': {{}},
                'dependencies': [f'task_{{i}}'] if i > 0 else []
            }})
        
        execution_plan = {{
            'total_steps': len(subtasks),
            'parallel_groups': [[st] for st in subtasks],  # Sequential by default
            'strategy': 'template',
            'template_used': task_type
        }}
    
    return {{
        'subtasks': subtasks,
        'execution_plan': execution_plan
    }}
'''



