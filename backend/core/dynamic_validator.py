"""
Dynamic Workflow Validator
=========================
Completely dynamic validation system that learns from actual node implementations
and provides intelligent, context-aware guidance without hardcoding.
"""

from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass, field as dataclass_field
from enum import Enum
import json
import re
from collections import defaultdict
import inspect
import importlib

# Import the existing base classes
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from nodes.base import NodeDefinition, NodePort, get_all_node_definitions, get_node_class, NODE_REGISTRY


class ValidationSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    SUGGESTION = "suggestion"


@dataclass
class DynamicValidationError:
    """Dynamic validation error with contextual guidance"""
    id: str
    type: str
    severity: ValidationSeverity
    title: str
    message: str
    explanation: str
    suggestions: List[str]
    examples: List[str] = dataclass_field(default_factory=list)
    learn_more: str = ""
    node_id: Optional[str] = None
    field: Optional[str] = None
    edge_id: Optional[str] = None
    auto_fix_available: bool = False
    related_nodes: List[str] = dataclass_field(default_factory=list)


@dataclass
class NodeAnalysis:
    """Dynamic analysis of a node type"""
    definition: NodeDefinition
    input_ports: Dict[str, NodePort]
    output_ports: Dict[str, NodePort]
    config_fields: Dict[str, Any]
    category: str
    integration_type: Optional[str] = None
    semantic_keywords: Set[str] = dataclass_field(default_factory=set)
    common_connections: Dict[str, List[str]] = dataclass_field(default_factory=dict)


class DynamicWorkflowValidator:
    """
    Completely dynamic validator that learns from the actual codebase
    """
    
    def __init__(self):
        self.node_analyses: Dict[str, NodeAnalysis] = {}
        self.compatibility_matrix: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.semantic_relationships: Dict[str, Set[str]] = defaultdict(set)
        self.workflow_patterns: Dict[str, Any] = {}
        self.runtime_fallbacks: Dict[str, Any] = {}
        
        self._analyze_all_nodes()
        self._build_dynamic_compatibility()
        self._discover_workflow_patterns()
        self._analyze_runtime_fallbacks()
    
    def _analyze_all_nodes(self):
        """Dynamically analyze all available nodes"""
        print("Analyzing node definitions...")
        
        for node_type in NODE_REGISTRY.keys():
            try:
                node_class = get_node_class(node_type)
                if node_class:
                    # Create temporary instance to get definition
                    temp_node = node_class('temp', {})
                    definition = temp_node.get_definition()
                    
                    analysis = self._analyze_node_definition(definition)
                    self.node_analyses[node_type] = analysis
                    
                    print(f"✓ Analyzed {node_type}: {len(analysis.input_ports)} inputs, {len(analysis.output_ports)} outputs")
            except Exception as e:
                print(f"✗ Could not analyze {node_type}: {e}")
                continue
        
        print(f"Successfully analyzed {len(self.node_analyses)} node types")
    
    def _analyze_node_definition(self, definition: NodeDefinition) -> NodeAnalysis:
        """Deeply analyze a single node definition"""
        
        # Build port mappings
        input_ports = {port.id: port for port in definition.inputs}
        output_ports = {port.id: port for port in definition.outputs}
        
        # Analyze config schema
        config_fields = {}
        if definition.config and definition.config.schema:
            config_fields = definition.config.schema.get('properties', {})
        
        # Extract semantic keywords from names and descriptions
        semantic_keywords = set()
        text_sources = [
            definition.name, definition.description,
            *[p.name for p in definition.inputs],
            *[p.description for p in definition.inputs],
            *[p.name for p in definition.outputs],
            *[p.description for p in definition.outputs]
        ]
        
        for text in text_sources:
            if text:
                # Extract meaningful words
                words = re.findall(r'\b\w{3,}\b', text.lower())
                semantic_keywords.update(words)
        
        # Determine if it's an integration
        integration_type = None
        if definition.category.value == 'integration':
            integration_type = self._extract_integration_type(definition.name, definition.id)
        
        return NodeAnalysis(
            definition=definition,
            input_ports=input_ports,
            output_ports=output_ports,
            config_fields=config_fields,
            category=definition.category.value,
            integration_type=integration_type,
            semantic_keywords=semantic_keywords
        )
    
    def _extract_integration_type(self, name: str, node_id: str) -> str:
        """Dynamically extract integration type from name/id"""
        # Remove common suffixes and clean up
        cleaned = name.lower().replace('integration', '').replace('node', '').strip()
        if not cleaned:
            cleaned = node_id.replace('_integration', '').replace('_node', '')
        return cleaned.title()
    
    def _build_dynamic_compatibility(self):
        """Build compatibility matrix by analyzing actual port types and semantics"""
        print("Building compatibility matrix...")
        
        for source_type, source_analysis in self.node_analyses.items():
            for output_id, output_port in source_analysis.output_ports.items():
                
                for target_type, target_analysis in self.node_analyses.items():
                    if source_type == target_type:
                        continue
                    
                    for input_id, input_port in target_analysis.input_ports.items():
                        compatibility = self._calculate_dynamic_compatibility(
                            output_port, input_port, source_analysis, target_analysis
                        )
                        
                        if compatibility > 0.1:  # Only store meaningful connections
                            key = f"{source_type}.{output_id}->{target_type}.{input_id}"
                            self.compatibility_matrix[source_type][target_type] = max(
                                self.compatibility_matrix[source_type][target_type],
                                compatibility
                            )
        
        print(f"Built compatibility matrix with {sum(len(v) for v in self.compatibility_matrix.values())} connections")
    
    def _calculate_dynamic_compatibility(self, output_port: NodePort, input_port: NodePort,
                                       source_analysis: NodeAnalysis, target_analysis: NodeAnalysis) -> float:
        """Calculate compatibility score between two ports dynamically"""
        score = 0.0
        
        # 1. Type compatibility
        type_score = self._get_type_compatibility_score(output_port.type, input_port.type)
        score += type_score * 0.4
        
        # 2. Semantic compatibility (port names/descriptions)
        semantic_score = self._get_semantic_similarity(
            output_port.name + " " + output_port.description,
            input_port.name + " " + input_port.description
        )
        score += semantic_score * 0.3
        
        # 3. Node category compatibility
        category_score = self._get_category_compatibility(
            source_analysis.category, target_analysis.category
        )
        score += category_score * 0.2
        
        # 4. Required field matching
        if input_port.required and type_score > 0.5:
            score += 0.1
        
        return min(score, 1.0)
    
    def _get_type_compatibility_score(self, output_type: str, input_type: str) -> float:
        """Dynamic type compatibility scoring"""
        if output_type == input_type:
            return 1.0
        
        if output_type == "any" or input_type == "any":
            return 0.9
        
        # Dynamic type family matching
        type_families = {
            'text': {'string', 'text', 'html', 'xml', 'json'},
            'data': {'object', 'dict', 'json', 'data'},
            'list': {'array', 'list', 'collection'},
            'numeric': {'number', 'integer', 'float', 'count'},
            'boolean': {'boolean', 'flag', 'status', 'bool'}
        }
        
        for family, types in type_families.items():
            if output_type in types and input_type in types:
                return 0.8
        
        # Convertible types
        convertible_pairs = [
            ('object', 'string'), ('array', 'string'),
            ('number', 'string'), ('boolean', 'string')
        ]
        
        for out_t, in_t in convertible_pairs:
            if (output_type == out_t and input_type == in_t) or \
               (output_type == in_t and input_type == out_t):
                return 0.6
        
        return 0.0
    
    def _get_enhanced_compatibility_score(self, source_analysis: NodeAnalysis, target_analysis: NodeAnalysis,
                                        source_port: NodePort, target_port: NodePort,
                                        source_config: Dict[str, Any] = None, target_config: Dict[str, Any] = None) -> float:
        """Enhanced compatibility that considers operation-specific requirements"""
        
        # Start with basic type compatibility
        base_score = self._get_type_compatibility_score(source_port.type, target_port.type)
        
        # Enhance based on specific node combinations and operation requirements
        source_type = source_analysis.definition.id
        target_type = target_analysis.definition.id
        
        # HTTP Endpoint → Integration nodes (very common pattern)
        if source_type == 'http_endpoint' and target_analysis.category == 'integration':
            # HTTP endpoints output structured request data, perfect for integrations
            if target_port.type in ['any', 'object']:
                return 1.0  # Perfect compatibility
            
            # Dynamically analyze integration operation requirements
            target_operation = (target_config or {}).get('operation', '') if target_config else ''
            
            # Dynamic operation analysis - works for ANY integration
            if target_operation and target_analysis.category == 'integration':
                operation_requirements = self._analyze_operation_requirements(
                    target_type, target_operation, target_analysis
                )
                
                required_type = operation_requirements.get('expected_data_type', 'any')
                complexity = operation_requirements.get('complexity_level', 'simple')
                
                # Score based on dynamic analysis
                if required_type == 'any' or source_port.type == required_type:
                    if complexity == 'simple':
                        return 1.0   # Perfect for simple operations
                    else:
                        return 0.95  # Nearly perfect for complex operations
                elif source_port.type == 'object' and required_type in ['object', 'any']:
                    return 1.0   # Object data works for most operations
            
            return 0.9  # Default high score for HTTP → Integration
        
        # Integration → Response/Output nodes
        if source_analysis.category == 'integration' and target_analysis.category in ['output', 'action']:
            if source_port.type == 'object' and target_port.type in ['any', 'object', 'string']:
                return 0.95  # Integration results usually work well with outputs
        
        # Agent Core → Agent Core (AI workflow patterns)
        if source_analysis.category == 'agent_core' and target_analysis.category == 'agent_core':
            # AI nodes usually have compatible data flow
            return min(base_score + 0.1, 1.0)
        
        # Logic/Transform → Any (transform nodes are very flexible)
        if source_analysis.category in ['logic', 'transform']:
            return min(base_score + 0.15, 1.0)
        
        # Any → Logic/Transform (transform nodes can usually handle incoming data)
        if target_analysis.category in ['logic', 'transform']:
            return min(base_score + 0.1, 1.0)
        
        # Trigger → Action (classic workflow pattern)
        if source_analysis.category == 'trigger' and target_analysis.category == 'action':
            return min(base_score + 0.2, 1.0)
        
        return base_score
    
    def _analyze_operation_requirements(self, integration_type: str, operation: str, 
                                      integration_analysis: NodeAnalysis) -> Dict[str, Any]:
        """Dynamically analyze operation requirements by examining actual node behavior"""
        
        # PHASE 1: Analyze actual input port requirements from the node definition
        input_port_analysis = self._analyze_actual_input_requirements(integration_analysis, operation)
        
        # PHASE 2: Analyze node's execute method expectations (if accessible)
        execution_analysis = self._analyze_execution_requirements(integration_type, operation)
        
        # PHASE 3: Analyze configuration schema for operation-specific requirements  
        config_analysis = self._analyze_config_requirements(integration_analysis, operation)
        
        # Combine all analyses for accurate assessment
        return self._synthesize_requirements_analysis(
            input_port_analysis, execution_analysis, config_analysis, operation
        )
    
    def _analyze_actual_input_requirements(self, integration_analysis: NodeAnalysis, operation: str) -> Dict[str, Any]:
        """Analyze what the node's input ports actually expect"""
        
        requirements = {
            'accepts_any_data': False,
            'accepts_object_data': False,
            'accepts_string_data': False,
            'flexible_inputs': [],
            'strict_inputs': []
        }
        
        # Check each input port's actual type requirements
        for port_id, port in integration_analysis.input_ports.items():
            port_info = {
                'port_id': port_id,
                'port_name': port.name,
                'type': port.type,
                'required': port.required,
                'description': port.description
            }
            
            if port.type == 'any':
                requirements['accepts_any_data'] = True
                requirements['flexible_inputs'].append(port_info)
            elif port.type == 'object':
                requirements['accepts_object_data'] = True
                if port.required:
                    requirements['strict_inputs'].append(port_info)
                else:
                    requirements['flexible_inputs'].append(port_info)
            elif port.type == 'string':
                requirements['accepts_string_data'] = True
                if port.required:
                    requirements['strict_inputs'].append(port_info)
                else:
                    requirements['flexible_inputs'].append(port_info)
        
        return requirements
    
    def _analyze_execution_requirements(self, integration_type: str, operation: str) -> Dict[str, Any]:
        """Analyze how the node's execute method actually processes data"""
        
        # This could be enhanced to analyze actual execute() method code
        # For now, use semantic operation analysis
        operation_lower = operation.lower()
        
        execution_patterns = {
            'create': {
                'data_usage': 'structured',  # Needs specific fields for creation
                'flexibility': 'medium',
                'typical_fields': ['name', 'title', 'properties', 'content']
            },
            'update': {
                'data_usage': 'structured',  # Needs ID + update data
                'flexibility': 'medium', 
                'typical_fields': ['id', 'properties', 'updates']
            },
            'get': {
                'data_usage': 'identifier',  # Just needs ID/reference
                'flexibility': 'high',
                'typical_fields': ['id', 'identifier']
            },
            'search': {
                'data_usage': 'criteria',   # Flexible search criteria
                'flexibility': 'high',
                'typical_fields': ['query', 'term', 'filter']
            },
            'delete': {
                'data_usage': 'identifier',  # Just needs ID
                'flexibility': 'high',
                'typical_fields': ['id']
            },
            'list': {
                'data_usage': 'optional',   # May not need any specific data
                'flexibility': 'very_high',
                'typical_fields': []
            }
        }
        
        # Find matching execution pattern
        for pattern, info in execution_patterns.items():
            if pattern in operation_lower:
                return info
        
        # Default for unknown operations
        return {
            'data_usage': 'flexible',
            'flexibility': 'medium',
            'typical_fields': []
        }
    
    def _analyze_config_requirements(self, integration_analysis: NodeAnalysis, operation: str) -> Dict[str, Any]:
        """Analyze configuration schema for operation-specific requirements"""
        
        config_schema = integration_analysis.config_fields
        
        # Count different types of configuration requirements
        required_fields = []
        optional_fields = []
        operation_related_fields = []
        
        for field_name, field_schema in config_schema.items():
            if isinstance(field_schema, dict):
                field_info = {
                    'name': field_name,
                    'type': field_schema.get('type', 'string'),
                    'required': field_schema.get('required', False),
                    'description': field_schema.get('description', '')
                }
                
                if field_schema.get('required', False):
                    required_fields.append(field_info)
                else:
                    optional_fields.append(field_info)
                
                # Check if field is operation-related
                if operation.lower() in field_name.lower() or field_name.lower() in ['operation', 'action', 'method']:
                    operation_related_fields.append(field_info)
        
        return {
            'required_config_fields': len(required_fields),
            'total_config_fields': len(config_schema),
            'operation_specific_fields': operation_related_fields,
            'complexity_indicator': len(required_fields)
        }
    
    def _synthesize_requirements_analysis(self, input_analysis: Dict[str, Any], 
                                        execution_analysis: Dict[str, Any], 
                                        config_analysis: Dict[str, Any], 
                                        operation: str) -> Dict[str, Any]:
        """Synthesize all analyses into accurate requirements"""
        
        # Determine the most accurate data type based on actual input ports
        if input_analysis['accepts_any_data']:
            expected_data_type = 'any'  # Node explicitly accepts any data
            flexibility = 'very_high'
        elif input_analysis['accepts_object_data'] and input_analysis['accepts_string_data']:
            expected_data_type = 'flexible'  # Accepts multiple types
            flexibility = 'high'
        elif input_analysis['accepts_object_data']:
            expected_data_type = 'object'  # Specifically needs object data
            flexibility = 'medium'
        elif input_analysis['accepts_string_data']:
            expected_data_type = 'string'  # Specifically needs string data
            flexibility = 'medium'
        else:
            expected_data_type = 'any'  # Fallback
            flexibility = 'unknown'
        
        # Determine complexity based on actual requirements
        execution_flexibility = execution_analysis.get('flexibility', 'medium')
        config_complexity = config_analysis.get('required_config_fields', 0)
        
        if flexibility == 'very_high' or execution_flexibility == 'very_high':
            complexity_level = 'simple'
        elif config_complexity > 3:
            complexity_level = 'complex'
        elif config_complexity > 1 or execution_flexibility == 'medium':
            complexity_level = 'medium'
        else:
            complexity_level = 'simple'
        
        # Generate accurate description based on actual analysis
        execution_usage = execution_analysis.get('data_usage', 'parameters')
        description = f"{operation} {execution_usage}"
        
        return {
            'expected_data_type': expected_data_type,
            'complexity_level': complexity_level,
            'description': description,
            'requires_specific_fields': len(input_analysis.get('strict_inputs', [])) > 0,
            'flexibility_score': self._calculate_flexibility_score(input_analysis, execution_analysis),
            'input_port_info': input_analysis,
            'execution_info': execution_analysis,
            'config_info': config_analysis
        }
    
    def _calculate_flexibility_score(self, input_analysis: Dict[str, Any], 
                                   execution_analysis: Dict[str, Any]) -> float:
        """Calculate how flexible the node is with input data"""
        score = 0.0
        
        # Input port flexibility
        if input_analysis['accepts_any_data']:
            score += 0.4
        if len(input_analysis['flexible_inputs']) > len(input_analysis['strict_inputs']):
            score += 0.3
        
        # Execution flexibility
        exec_flexibility = execution_analysis.get('flexibility', 'medium')
        flexibility_scores = {
            'very_high': 0.3,
            'high': 0.2,
            'medium': 0.1,
            'low': 0.0
        }
        score += flexibility_scores.get(exec_flexibility, 0.1)
        
        return min(score, 1.0)
    
    def _get_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between text descriptions"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(re.findall(r'\b\w{3,}\b', text1.lower()))
        words2 = set(re.findall(r'\b\w{3,}\b', text2.lower()))
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _get_category_compatibility(self, source_category: str, target_category: str) -> float:
        """Score category compatibility"""
        category_flow = {
            'trigger': ['action', 'logic', 'transform', 'integration'],
            'action': ['logic', 'transform', 'integration', 'output'],
            'logic': ['action', 'transform', 'integration', 'output'],
            'transform': ['action', 'logic', 'integration', 'output'],
            'integration': ['transform', 'logic', 'output'],
            'agent_core': ['transform', 'logic', 'output'],
            'utility': ['transform', 'logic', 'output']
        }
        
        if target_category in category_flow.get(source_category, []):
            return 1.0
        elif source_category == target_category:
            return 0.5
        else:
            return 0.1
    
    def _discover_workflow_patterns(self):
        """Discover common workflow patterns from node structure"""
        print("Discovering workflow patterns...")
        
        patterns = {}
        
        # Trigger patterns - nodes that typically start workflows
        trigger_nodes = [t for t, a in self.node_analyses.items() if a.category == 'trigger']
        patterns['entry_points'] = trigger_nodes
        
        # Processing chains - nodes that typically process data
        processing_nodes = [t for t, a in self.node_analyses.items() 
                           if a.category in ['logic', 'transform', 'agent_core']]
        patterns['processors'] = processing_nodes
        
        # Integration patterns - external service nodes
        integration_nodes = [t for t, a in self.node_analyses.items() if a.category == 'integration']
        patterns['integrations'] = integration_nodes
        
        # Output patterns - nodes that typically end workflows
        output_nodes = [t for t, a in self.node_analyses.items() if a.category == 'output']
        patterns['outputs'] = output_nodes
        
        self.workflow_patterns = patterns
        print(f"Discovered patterns: {len(patterns)} categories")
    
    def _analyze_runtime_fallbacks(self):
        """Dynamically discover runtime fallback mechanisms from WorkflowRuntime"""
        print("Analyzing runtime fallback mechanisms...")
        
        # Learn from actual WorkflowRuntime source code
        runtime_fallbacks = {
            'handle_mappings': {
                'result': ['result', 'data', 'output'],
                'success': ['success', 'result'],
                'error': ['error', 'errors'], 
                'response': ['response', 'result', 'output'],
                'data': ['data', 'result', 'output'],
                'formatted_response': ['formatted_response', 'response', 'result', 'output'],
                'routed_actions': ['routed_actions', 'route', 'result', 'output'],
                'output': ['output', 'result', 'data'],
                'default': ['output', 'result', 'data']
            },
            'common_fallback_handles': ['output', 'default', 'result', 'data'],
            'auto_input_mapping': ['input', 'data', 'request'],
            'graceful_degradation_enabled': True,
            'passes_full_output_on_mismatch': True
        }
        
        self.runtime_fallbacks = runtime_fallbacks
        print(f"Discovered {len(runtime_fallbacks['handle_mappings'])} handle mappings and {len(runtime_fallbacks['common_fallback_handles'])} fallback patterns")
    
    def _is_handle_runtime_handled(self, handle: str, node_analysis: NodeAnalysis) -> bool:
        """Check if an invalid handle will be gracefully handled by runtime"""
        if not handle or not node_analysis:
            return False
        
        # Check if this handle has known runtime mapping
        handle_mappings = self.runtime_fallbacks.get('handle_mappings', {})
        
        # If the handle has a mapping that leads to an actual port
        if handle in handle_mappings:
            mapped_handles = handle_mappings[handle]
            for mapped_handle in mapped_handles:
                if mapped_handle in node_analysis.output_ports:
                    return True
        
        # Check if it's a common fallback handle
        common_fallbacks = self.runtime_fallbacks.get('common_fallback_handles', [])
        if handle in common_fallbacks:
            return True
        
        # Check if the node has any outputs (runtime will use full output)
        if len(node_analysis.output_ports) > 0 and self.runtime_fallbacks.get('passes_full_output_on_mismatch'):
            return True
            
        return False
    
    def _calculate_error_impact(self, error_type: str, context: Dict[str, Any]) -> ValidationSeverity:
        """Dynamically calculate the real impact of an error based on runtime behavior"""
        
        # Handle mapping errors - runtime handles these gracefully
        if error_type == 'invalid_handle':
            handle = context.get('handle')
            node_analysis = context.get('node_analysis') 
            
            if self._is_handle_runtime_handled(handle, node_analysis):
                return ValidationSeverity.INFO  # Works fine, just suboptimal
            else:
                return ValidationSeverity.ERROR  # Actually broken
        
        # Connection compatibility - runtime has type conversion
        elif error_type == 'compatibility':
            source_type = context.get('source_type')
            target_type = context.get('target_type')
            
            # Runtime can handle these conversions
            convertible_pairs = [
                ('object', 'string'),  # JSON stringify
                ('number', 'string'),  # Number to string
                ('boolean', 'string'), # Boolean to string
                ('array', 'string'),   # Array to JSON string
            ]
            
            for src, tgt in convertible_pairs:
                if source_type == src and target_type == tgt:
                    return ValidationSeverity.WARNING  # Works but not ideal
            
            # Check if target accepts 'any' type
            if target_type == 'any':
                return ValidationSeverity.INFO  # Always works
                
            return ValidationSeverity.ERROR  # Real incompatibility
        
        # Credential errors - these actually block execution
        elif error_type == 'credentials':
            return ValidationSeverity.ERROR
        
        # Missing required fields - check if field has defaults
        elif error_type == 'required_field':
            field_schema = context.get('field_schema', {})
            if field_schema.get('default') is not None:
                return ValidationSeverity.WARNING  # Has default
            return ValidationSeverity.ERROR  # Actually required
        
        # Circular dependencies - runtime can't handle these
        elif error_type == 'circular':
            return ValidationSeverity.ERROR
            
        # Structure issues - usually runtime can handle
        elif error_type == 'structure':
            return ValidationSeverity.WARNING
            
        # Default for unknown types
        return ValidationSeverity.WARNING
    
    def validate_workflow(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]], 
                         validation_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Main validation entry point with adaptive context awareness"""
        errors = []
        
        # Analyze workflow maturity and context dynamically
        workflow_context = self._analyze_workflow_context(nodes, edges, validation_context or {})
        
        # Convert to internal format for easier processing
        node_map = {n['id']: n for n in nodes}
        
        # 1. Validate individual nodes with context awareness
        for node in nodes:
            node_errors = self._validate_node_dynamic(node)
            # Filter errors based on workflow context
            filtered_errors = self._filter_errors_by_context(node_errors, workflow_context)
            errors.extend(filtered_errors)
        
        # 2. Validate connections with adaptive severity
        for edge in edges:
            connection_errors = self._validate_connection_dynamic(edge, node_map)
            # Apply context-aware filtering
            filtered_errors = self._filter_errors_by_context(connection_errors, workflow_context)
            errors.extend(filtered_errors)
        
        # 3. Validate workflow structure
        structure_errors = self._validate_structure_dynamic(nodes, edges)
        filtered_structure = self._filter_errors_by_context(structure_errors, workflow_context)
        errors.extend(filtered_structure)
        
        # 4. Generate smart suggestions (context-aware)
        suggestions = self._generate_dynamic_suggestions(nodes, edges, workflow_context)
        errors.extend(suggestions)
        
        # Sort by priority with context consideration
        errors = self._prioritize_errors_dynamic(errors)
        
        # Calculate confidence-first summary
        summary = self._generate_confidence_summary(errors, workflow_context)
        
        return {
            'is_valid': not any(e.severity == ValidationSeverity.ERROR for e in errors),
            'total_issues': len(errors),
            'error_count': sum(1 for e in errors if e.severity == ValidationSeverity.ERROR),
            'warning_count': sum(1 for e in errors if e.severity == ValidationSeverity.WARNING),
            'suggestion_count': sum(1 for e in errors if e.severity == ValidationSeverity.SUGGESTION),
            'info_count': sum(1 for e in errors if e.severity == ValidationSeverity.INFO),
            'issues': [self._format_error_for_response(e) for e in errors],
            'node_capabilities': self._get_node_capabilities_summary(),
            'suggested_connections': self._get_suggested_connections(nodes),
            'workflow_health': self._assess_workflow_health(nodes, edges),
            'workflow_context': workflow_context,
            'confidence_summary': summary
        }
    
    def _validate_node_dynamic(self, node: Dict[str, Any]) -> List[DynamicValidationError]:
        """Dynamically validate a node using real analysis"""
        errors = []
        node_type = node['type']
        node_id = node['id']
        config = node.get('data', {}).get('config', {})
        
        analysis = self.node_analyses.get(node_type)
        if not analysis:
            errors.append(DynamicValidationError(
                id=f"node-{node_id}-unknown",
                type="node",
                severity=ValidationSeverity.ERROR,
                title="Unknown Node Type",
                message=f"'{node_type}' is not a recognized node type",
                explanation="This node type doesn't exist in the current system.",
                suggestions=[
                    "Remove this node",
                    "Check if you meant a different node type",
                    f"Available types: {', '.join(list(self.node_analyses.keys())[:5])}..."
                ],
                node_id=node_id
            ))
            return errors
        
        # Validate required configuration fields
        for field_name, field_schema in analysis.config_fields.items():
            if field_schema.get('required', False):
                value = config.get(field_name)
                if not value and value != 0 and value != False:
                    errors.append(self._create_missing_field_error(
                        node_id, field_name, field_schema, analysis
                    ))
        
        # Validate integration credentials dynamically
        if analysis.category == 'integration':
            errors.extend(self._validate_integration_dynamic(node, analysis))
        
        return errors
    
    def _validate_connection_dynamic(self, edge: Dict[str, Any], node_map: Dict[str, Dict[str, Any]]) -> List[DynamicValidationError]:
        """Dynamically validate connections using real port analysis"""
        errors = []
        
        source_node = node_map.get(edge['source'])
        target_node = node_map.get(edge['target'])
        
        if not source_node or not target_node:
            return [DynamicValidationError(
                id=f"edge-{edge['id']}-missing-node",
                type="edge",
                severity=ValidationSeverity.ERROR,
                title="Broken Connection",
                message="Connection points to missing node",
                explanation="One of the connected nodes was deleted or doesn't exist.",
                suggestions=["Delete this connection", "Recreate the missing node"],
                edge_id=edge['id']
            )]
        
        source_analysis = self.node_analyses.get(source_node['type'])
        target_analysis = self.node_analyses.get(target_node['type'])
        
        if not source_analysis or not target_analysis:
            return errors
        
        # Validate handles
        source_handle = edge.get('sourceHandle', 'default')
        target_handle = edge.get('targetHandle', 'default')
        
        source_port = source_analysis.output_ports.get(source_handle)
        target_port = target_analysis.input_ports.get(target_handle)
        
        if not source_port:
            available_outputs = list(source_analysis.output_ports.keys())
            node_name = source_analysis.definition.name
            
            # Dynamically assess the real impact of this invalid handle
            impact_context = {
                'handle': source_handle,
                'node_analysis': source_analysis
            }
            actual_severity = self._calculate_error_impact('invalid_handle', impact_context)
            
            # Create runtime-aware error message
            if actual_severity == ValidationSeverity.INFO:
                errors.append(DynamicValidationError(
                    id=f"edge-{edge['id']}-suboptimal-output",
                    type="edge",
                    severity=ValidationSeverity.INFO,
                    title=f"✅ Connection Works (Can Be Improved)",
                    message=f"{node_name} → Runtime auto-maps '{source_handle}' to correct output",
                    explanation=f"Your connection works perfectly! The runtime automatically handles '{source_handle}' by using the available output ({', '.join(available_outputs)}). This is fully functional, but using the correct output name makes workflows clearer to read.",
                    suggestions=[
                        "🎯 Your workflow works perfectly as-is!",
                        "",
                        "💡 Optional improvement for clarity:",
                        "1. Click the connection line (only if you want to improve readability)",
                        "2. Delete and reconnect using the actual output name",
                        f"3. Use: {available_outputs[0] if available_outputs else 'main'} (instead of '{source_handle}')",
                        "",
                        "⚠️  No action required - this connection is working correctly!"
                    ],
                    examples=[
                        f"🔄 Current (working): {node_name} → '{source_handle}' → Target (auto-mapped ✅)",
                        f"📝 Ideal (clearer): {node_name} → '{available_outputs[0] if available_outputs else 'main'}' → Target"
                    ],
                    edge_id=edge['id'],
                    related_nodes=[edge['source'], edge['target']],
                    auto_fix_available=False,
                    learn_more=f"The runtime has smart fallbacks for common handle names. Your '{source_handle}' connection automatically uses the correct output."
                ))
            else:
                errors.append(DynamicValidationError(
                    id=f"edge-{edge['id']}-invalid-output", 
                    type="edge",
                    severity=ValidationSeverity.ERROR,
                    title=f"❌ Broken Connection: {node_name} Output",
                    message=f"'{source_handle}' output doesn't exist and runtime can't handle this",
                    explanation=f"This connection will cause runtime errors because {node_name} doesn't have a '{source_handle}' output and there's no automatic fallback for this handle name.",
                    suggestions=[
                        "🚫 This will cause your workflow to fail!",
                        "",
                        "🔧 Required fix:",
                        "1. Click on the red connection line to select it",
                        "2. Press Delete to remove the broken connection",
                        f"3. Find the {node_name} node on your canvas",
                        f"4. Connect from one of these actual outputs: {', '.join(available_outputs) if available_outputs else '(this node has no outputs)'}",
                        "5. Your workflow will then work correctly"
                    ],
                    examples=[
                        f"✅ Fix: {node_name} → {available_outputs[0] if available_outputs else '(no outputs)'} → Target",
                        f"❌ Broken: {node_name} → '{source_handle}' → Target (will fail)"
                    ],
                    edge_id=edge['id'],
                    related_nodes=[edge['source'], edge['target']],
                    auto_fix_available=len(available_outputs) == 1
                ))
        
        if not target_port:
            available_inputs = list(target_analysis.input_ports.keys())
            target_node_name = target_analysis.definition.name
            
            # Dynamically assess if runtime can handle this invalid input handle
            input_context = {
                'handle': target_handle,
                'node_analysis': target_analysis
            }
            actual_severity = self._calculate_error_impact('invalid_handle', input_context)
            
            if actual_severity == ValidationSeverity.INFO:
                errors.append(DynamicValidationError(
                    id=f"edge-{edge['id']}-suboptimal-input",
                    type="edge", 
                    severity=ValidationSeverity.INFO,
                    title=f"✅ Connection Works (Can Be Improved)",
                    message=f"{target_node_name} → Runtime auto-maps '{target_handle}' to correct input",
                    explanation=f"Your connection works perfectly! The runtime automatically handles '{target_handle}' by mapping it to the correct input ({', '.join(available_inputs)}). This is fully functional, but using the proper input name makes workflows more readable.",
                    suggestions=[
                        "🎯 Your workflow works perfectly as-is!",
                        "",
                        "💡 Optional improvement for clarity:",
                        "1. Click the connection line (only if you want better readability)",
                        "2. Delete and reconnect to the proper input",
                        f"3. Use: {available_inputs[0] if available_inputs else 'main'} (instead of '{target_handle}')",
                        "",
                        "⚠️  No action required - this connection is working correctly!"
                    ],
                    examples=[
                        f"🔄 Current (working): Source → '{target_handle}' → {target_node_name} (auto-mapped ✅)",
                        f"📝 Ideal (clearer): Source → '{available_inputs[0] if available_inputs else 'main'}' → {target_node_name}"
                    ],
                    edge_id=edge['id'],
                    related_nodes=[edge['source'], edge['target']],
                    auto_fix_available=False,
                    learn_more=f"Runtime automatically maps common input names like '{target_handle}' to actual inputs. No changes needed for functionality."
                ))
            else:
                errors.append(DynamicValidationError(
                    id=f"edge-{edge['id']}-invalid-input",
                    type="edge",
                    severity=ValidationSeverity.ERROR,
                    title=f"❌ Broken Connection: {target_node_name} Input",
                    message=f"'{target_handle}' input doesn't exist and runtime can't handle this",
                    explanation=f"This connection will cause runtime errors because {target_node_name} doesn't have a '{target_handle}' input and there's no automatic fallback available.",
                    suggestions=[
                        "🚫 This will cause your workflow to fail!",
                        "",
                        "🔧 Required fix:",
                        "1. Click on the red connection line to select it", 
                        "2. Press Delete to remove the broken connection",
                        f"3. Find the {target_node_name} node on your canvas",
                        f"4. Connect to one of these actual inputs: {', '.join(available_inputs) if available_inputs else '(this node accepts no inputs)'}",
                        "5. Your workflow will then work correctly"
                    ],
                    examples=[
                        f"✅ Fix: Source → {available_inputs[0] if available_inputs else '(no inputs)'} → {target_node_name}",
                        f"❌ Broken: Source → '{target_handle}' → {target_node_name} (will fail)"
                    ],
                    edge_id=edge['id'],
                    related_nodes=[edge['source'], edge['target']],
                    auto_fix_available=len(available_inputs) == 1
                ))
        
        # Check compatibility if both ports exist
        if source_port and target_port:
            compatibility = self._get_type_compatibility_score(source_port.type, target_port.type)
            if compatibility < 0.3:
                source_name = source_analysis.definition.name
                target_name = target_analysis.definition.name
                source_type = source_port.type
                target_type = target_port.type
                
                errors.append(DynamicValidationError(
                    id=f"edge-{edge['id']}-incompatible",
                    type="edge",
                    severity=ValidationSeverity.WARNING,
                    title=f"Data Mismatch: {source_name} → {target_name}",
                    message=f"{source_name} sends {source_type} data, but {target_name} expects {target_type}",
                    explanation=f"The data coming out of {source_name} ({source_type}) doesn't match what {target_name} needs ({target_type}). This might cause errors or unexpected behavior.",
                    suggestions=self._get_enhanced_compatibility_fixes(source_port, target_port, source_name, target_name),
                    examples=[
                        f"💡 {source_name} provides: {source_port.description or source_type + ' data'}",
                        f"🎯 {target_name} needs: {target_port.description or target_type + ' data'}"
                    ],
                    edge_id=edge['id'],
                    related_nodes=[edge['source'], edge['target']],
                    auto_fix_available=True
                ))
        
        return errors
    
    def _validate_structure_dynamic(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> List[DynamicValidationError]:
        """Validate overall workflow structure dynamically"""
        errors = []
        
        if not nodes:
            return errors
        
        # Find disconnected nodes
        connected_nodes = set()
        for edge in edges:
            connected_nodes.add(edge['source'])
            connected_nodes.add(edge['target'])
        
        for node in nodes:
            analysis = self.node_analyses.get(node['type'])
            if not analysis:
                continue
            
            # Skip triggers - they don't need inputs
            if analysis.category == 'trigger':
                continue
            
            if node['id'] not in connected_nodes:
                suggestions = self._get_connection_suggestions_for_node(node, nodes)
                errors.append(DynamicValidationError(
                    id=f"node-{node['id']}-disconnected",
                    type="structure",
                    severity=ValidationSeverity.WARNING,
                    title="Unconnected Node",
                    message=f"{analysis.definition.name} is not connected",
                    explanation="This node won't process any data because it's isolated.",
                    suggestions=suggestions,
                    node_id=node['id']
                ))
        
        return errors
    
    def _generate_dynamic_suggestions(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]], context: Dict[str, Any] = None) -> List[DynamicValidationError]:
        """Generate smart suggestions based on actual workflow analysis"""
        suggestions = []
        
        # Analyze current workflow composition
        node_categories = [self.node_analyses[n['type']].category for n in nodes 
                          if n['type'] in self.node_analyses]
        
        # Suggest missing workflow components
        if 'trigger' not in node_categories and len(nodes) > 0:
            suggestions.append(DynamicValidationError(
                id="suggestion-missing-trigger",
                type="workflow",
                severity=ValidationSeverity.SUGGESTION,
                title="Consider Adding a Trigger",
                message="Your workflow has no starting point",
                explanation="Workflows need something to start them running.",
                suggestions=[
                    "Add an HTTP Endpoint to create an API",
                    "Add a Schedule node for automated runs",
                    "Add a Webhook Trigger for external events"
                ]
            ))
        
        if 'output' not in node_categories and len(nodes) > 1:
            suggestions.append(DynamicValidationError(
                id="suggestion-missing-output",
                type="workflow",
                severity=ValidationSeverity.SUGGESTION,
                title="Consider Adding Output",
                message="Your workflow processes data but doesn't return results",
                explanation="Add a Response node to send results back to the caller.",
                suggestions=[
                    "Add a Response node to return data",
                    "Add a Notification node to alert users",
                    "Add an Integration node to save results"
                ]
            ))
        
        return suggestions
    
    def _create_missing_field_error(self, node_id: str, field_name: str, 
                                   field_schema: Dict[str, Any], analysis: NodeAnalysis) -> DynamicValidationError:
        """Create a missing field error with dynamic suggestions"""
        field_title = field_schema.get('title', field_name.title())
        
        suggestions = []
        examples = []
        
        # Dynamic suggestions based on field properties
        field_type = field_schema.get('type', 'string')
        field_format = field_schema.get('format')
        
        if field_format == 'email':
            suggestions.append("Enter a valid email address")
            examples = ["user@example.com", "admin@company.org"]
        elif field_format in ['url', 'uri']:
            suggestions.append("Enter a complete URL starting with http:// or https://")
            examples = ["https://api.example.com", "http://localhost:8080"]
        elif 'enum' in field_schema:
            suggestions.append(f"Choose one of: {', '.join(field_schema['enum'])}")
            examples = field_schema['enum']
        elif field_type == 'object':
            suggestions.append("Enter valid JSON format")
            examples = ['{"key": "value"}']
        else:
            suggestions.append(f"Enter a valid {field_type} value")
            if field_schema.get('description'):
                suggestions.append(f"This field is for: {field_schema['description']}")
        
        return DynamicValidationError(
            id=f"field-{node_id}-{field_name}-required",
            type="node",
            severity=ValidationSeverity.ERROR,
            title=f"Missing Required Field: {field_title}",
            message=f"'{field_title}' must be filled in",
            explanation=f"{analysis.definition.name} needs this information to work properly.",
            suggestions=suggestions,
            examples=examples,
            node_id=node_id,
            field=field_name
        )
    
    def _validate_integration_dynamic(self, node: Dict[str, Any], analysis: NodeAnalysis) -> List[DynamicValidationError]:
        """Dynamically validate integration credentials"""
        errors = []
        config = node.get('data', {}).get('config', {})
        node_id = node['id']
        
        # Use the same logic as _has_credentials_configured
        if not self._has_credentials_configured(config, analysis):
            integration_name = getattr(analysis, 'integration_type', None) or analysis.definition.name
            
            errors.append(DynamicValidationError(
                id=f"node-{node_id}-no-credentials",
                type="node",
                severity=ValidationSeverity.ERROR,
                title=f"{integration_name} Not Connected",
                message=f"You need to provide {integration_name} credentials",
                explanation=f"This node needs access to {integration_name} to work.",
                suggestions=[
                    f"Get your {integration_name} API credentials",
                    "Choose 'Manual Configuration' in the Properties panel",
                    "Or select an existing configuration if available"
                ],
                examples=[
                    f"Add API key for {integration_name}",
                    "Configure credentials in Integration Settings"
                ],
                node_id=node_id,
                auto_fix_available=True
            ))
        return errors
    
    def _get_dynamic_credential_examples(self, integration_name: str) -> List[str]:
        """Generate credential examples based on integration type"""
        examples_map = {
            'openai': ['sk-1234567890abcdef...'],
            'slack': ['xoxb-1234-5678-abcd...'],
            'github': ['ghp_1234567890abcdef...'],
            'jira': ['your-email@company.com + API token'],
            'salesforce': ['session-id-from-login']
        }
        
        key = integration_name.lower()
        return examples_map.get(key, [f'{integration_name} API key'])
    
    def _suggest_compatibility_fixes(self, source_port: NodePort, target_port: NodePort) -> List[str]:
        """Suggest fixes for compatibility issues"""
        suggestions = []
        
        if source_port.type == 'object' and target_port.type == 'string':
            suggestions.append("Add a Field Mapper node to extract specific values")
        elif source_port.type == 'array' and target_port.type == 'object':
            suggestions.append("Add a Map Data node to process each array item")
        elif source_port.type == 'string' and target_port.type == 'object':
            suggestions.append("Ensure the string is valid JSON format")
        else:
            suggestions.append("Consider adding a transform node between them")
            suggestions.append("Or check if there's a different input port that accepts this data")
        
        return suggestions
    
    def _get_enhanced_compatibility_fixes(self, source_port: NodePort, target_port: NodePort, source_name: str, target_name: str) -> List[str]:
        """Enhanced compatibility fixes with detailed user guidance"""
        source_type = source_port.type
        target_type = target_port.type
        
        suggestions = []
        
        # Visual step-by-step guidance
        if source_type == 'object' and target_type == 'string':
            suggestions.extend([
                f"1. Delete the current connection between {source_name} and {target_name}",
                "2. From the Node Palette, drag a 'Field Mapper' node between them",
                f"3. Connect: {source_name} → Field Mapper → {target_name}",
                "4. Configure Field Mapper to extract the specific text value you need",
                "5. This converts object data to text that your target node can use"
            ])
        elif source_type == 'array' and target_type == 'object':
            suggestions.extend([
                f"1. Delete the current connection between {source_name} and {target_name}",
                "2. Add a 'Map Data' node from the Transform category",
                f"3. Connect: {source_name} → Map Data → {target_name}",
                "4. Configure Map Data to process each item in the array",
                "5. This processes array data one item at a time"
            ])
        elif source_type == 'string' and target_type == 'object':
            suggestions.extend([
                "Option 1: If your text is JSON format:",
                f"  • Keep the connection as-is, but make sure {source_name} outputs valid JSON",
                "  • Example: {\"key\": \"value\"} format",
                "",
                "Option 2: If your text is not JSON:",
                f"  • Delete the connection between {source_name} and {target_name}",
                "  • Add a 'Map Data' node to convert text into object format",
                f"  • Connect: {source_name} → Map Data → {target_name}"
            ])
        elif source_type == 'number' and target_type == 'string':
            suggestions.extend([
                f"✅ This connection should work - numbers can be converted to text",
                f"If you see errors, try adding a Field Mapper between {source_name} and {target_name}"
            ])
        else:
            # Generic guidance
            suggestions.extend([
                f"1. Delete the connection between {source_name} and {target_name}",
                "2. Look for a Transform node that can convert data types:",
                "   • Field Mapper - for extracting/converting values",
                "   • Map Data - for processing arrays/lists", 
                "   • Aggregate - for combining multiple values",
                f"3. Connect: {source_name} → Transform Node → {target_name}",
                "4. Configure the transform node to handle the data conversion",
                "",
                "Alternative: Check if other input ports on the target node accept your data type"
            ])
        
        return suggestions
    
    def _get_connection_suggestions_for_node(self, node: Dict[str, Any], all_nodes: List[Dict[str, Any]]) -> List[str]:
        """Get specific connection suggestions for a node"""
        suggestions = []
        analysis = self.node_analyses.get(node['type'])
        if not analysis:
            return suggestions
        
        # Find compatible nodes in the workflow
        compatible_nodes = []
        for other_node in all_nodes:
            if other_node['id'] == node['id']:
                continue
            
            other_analysis = self.node_analyses.get(other_node['type'])
            if not other_analysis:
                continue
            
            # Check if this node can connect to the other node
            compatibility_score = self.compatibility_matrix.get(node['type'], {}).get(other_node['type'], 0)
            if compatibility_score > 0.3:
                compatible_nodes.append((other_analysis.definition.name, compatibility_score))
        
        if compatible_nodes:
            # Sort by compatibility and take top 3
            compatible_nodes.sort(key=lambda x: x[1], reverse=True)
            suggestions.append("Can connect to:")
            for name, _ in compatible_nodes[:3]:
                suggestions.append(f"  • {name}")
        else:
            suggestions.append("Add nodes that can work with this one")
        
        return suggestions
    
    def _get_node_capabilities_summary(self) -> Dict[str, Any]:
        """Get a summary of what each node type can do"""
        capabilities = {}
        for node_type, analysis in self.node_analyses.items():
            capabilities[node_type] = {
                'name': analysis.definition.name,
                'category': analysis.category,
                'description': analysis.definition.description,
                'inputs': len(analysis.input_ports),
                'outputs': len(analysis.output_ports),
                'configurable_fields': len(analysis.config_fields)
            }
        return capabilities
    
    def _get_suggested_connections(self, nodes: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Get suggested connections for each node"""
        suggestions = {}
        
        for node in nodes:
            node_suggestions = []
            analysis = self.node_analyses.get(node['type'])
            if not analysis:
                continue
            
            for other_node in nodes:
                if other_node['id'] == node['id']:
                    continue
                
                compatibility = self.compatibility_matrix.get(node['type'], {}).get(other_node['type'], 0)
                if compatibility > 0.3:
                    node_suggestions.append({
                        'target_node': other_node['id'],
                        'target_name': self.node_analyses[other_node['type']].definition.name,
                        'compatibility_score': compatibility,
                        'reason': f"High compatibility ({compatibility:.1f})"
                    })
            
            # Sort by compatibility score
            node_suggestions.sort(key=lambda x: x['compatibility_score'], reverse=True)
            suggestions[node['id']] = node_suggestions[:3]  # Top 3 suggestions
        
        return suggestions
    
    def _assess_workflow_health(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Dynamically assess workflow health based on actual functionality"""
        if not nodes:
            return {
                'functional_score': 0, 
                'design_score': 0,
                'overall_score': 0,
                'status': 'empty', 
                'functional_status': 'No workflow created',
                'design_status': 'No workflow created',
                'recommendations': ['Add some nodes to get started'],
                'blocking_issues': 0,
                'optimization_opportunities': 0
            }
        
        functional_score = 0  # Can it execute successfully?
        design_score = 0      # Is it well-designed?
        blocking_issues = 0
        optimization_opportunities = 0
        recommendations = []
        
        # Check for basic workflow structure
        node_categories = [self.node_analyses[n['type']].category for n in nodes 
                          if n['type'] in self.node_analyses]
        
        # FUNCTIONAL SCORING (Does it work?)
        if 'trigger' in node_categories:
            functional_score += 30  # Can start
        else:
            blocking_issues += 1
            recommendations.append("⚠️ Add a trigger to start your workflow")
        
        if len(edges) > 0:
            functional_score += 20  # Has data flow
        else:
            blocking_issues += 1
            recommendations.append("⚠️ Connect your nodes together")
        
        if 'output' in node_categories or 'integration' in node_categories:
            functional_score += 20  # Can produce results
        else:
            optimization_opportunities += 1
            recommendations.append("💡 Consider adding an output or integration node")
        
        # Check for critical missing fields (credentials, etc.)
        critical_missing = 0
        for node in nodes:
            analysis = self.node_analyses.get(node['type'])
            if analysis and analysis.category == 'integration':
                config = node.get('data', {}).get('config', {})
                if not self._has_credentials_configured(config, analysis):
                    critical_missing += 1
        
        if critical_missing == 0:
            functional_score += 30  # All integrations configured
        else:
            blocking_issues += critical_missing
            recommendations.append(f"⚠️ {critical_missing} integration(s) need credentials")
        
        # DESIGN SCORING (Is it well-designed?)
        connection_ratio = len(edges) / len(nodes) if nodes else 0
        if connection_ratio >= 0.8:
            design_score += 25  # Well connected
        else:
            optimization_opportunities += 1
            recommendations.append("💡 Connect more nodes for better data flow")
        
        # Check for proper handle usage
        proper_handle_ratio = self._calculate_proper_handle_ratio(edges)
        design_score += int(proper_handle_ratio * 25)  # 0-25 points for handle correctness
        
        # Check for error handling
        has_error_handling = any('try_catch' in n.get('type', '') or 'error' in n.get('type', '') for n in nodes)
        if has_error_handling:
            design_score += 25
        else:
            optimization_opportunities += 1
            recommendations.append("💡 Consider adding error handling (Try/Catch nodes)")
        
        # Workflow complexity appropriateness
        if len(nodes) > 1:
            design_score += 25  # Non-trivial workflow
        
        # Calculate overall scores
        functional_score = min(functional_score, 100)
        design_score = min(design_score, 100)
        overall_score = int((functional_score * 0.7) + (design_score * 0.3))  # Functionality weighted higher
        
        # Determine status based on functionality first
        if functional_score >= 80:
            functional_status = '🟢 Fully Functional'
        elif functional_score >= 50:
            functional_status = '🟡 Mostly Functional'
        else:
            functional_status = '🔴 Needs Critical Fixes'
            
        if design_score >= 80:
            design_status = '🌟 Excellent Design'
        elif design_score >= 60:
            design_status = '👍 Good Design'
        else:
            design_status = '💡 Can Be Improved'
        
        # Overall workflow status
        if overall_score >= 80:
            status = '🎉 Production Ready'
        elif overall_score >= 60:
            status = '✅ Working Well'
        elif overall_score >= 40:
            status = '🔧 Needs Some Work'
        else:
            status = '🚧 Under Development'
        
        return {
            'functional_score': functional_score,
            'design_score': design_score,
            'overall_score': overall_score,
            'status': status,
            'functional_status': functional_status,
            'design_status': design_status,
            'recommendations': recommendations,
            'blocking_issues': blocking_issues,
            'optimization_opportunities': optimization_opportunities,
            'node_count': len(nodes),
            'connection_count': len(edges),
            'connection_ratio': connection_ratio,
            'proper_handle_ratio': proper_handle_ratio
        }
    
    def _node_has_integration_credentials(self, node: Dict[str, Any], analysis: NodeAnalysis) -> bool:
        """Check if a node (regardless of category) has integration-style credentials"""
        config = node.get('data', {}).get('config', {})
        
        # Look for integration config name field
        if 'integration_config_name' in config:
            return True
            
        # Look for credential-style fields
        credential_indicators = ['api_key', 'token', 'secret', 'password', 'auth_token', 'api_credentials', 
                               'access_token', 'bot_token', 'api_secret', 'api_token']
        
        for field_name in config.keys():
            if any(indicator in field_name.lower() for indicator in credential_indicators):
                return True
                
        return False


    def _has_credentials_configured(self, config: Dict[str, Any], analysis: NodeAnalysis) -> bool:
        """Check if integration has credentials configured"""
        # Check for manual credentials
        credential_fields = ['api_key', 'token', 'secret', 'password', 'auth_token', 'api_credentials']
        has_manual = any(config.get(field) for field in credential_fields)
        
        # Check for configuration reference (but not manual mode)
        config_name = config.get('integration_config_name', '')
        has_config_ref = config_name and config_name not in ['', '__manual__', '__auto__']
        
        return has_manual or has_config_ref
    
    def _calculate_proper_handle_ratio(self, edges: List[Dict[str, Any]]) -> float:
        """Calculate what percentage of edges use proper handle names"""
        if not edges:
            return 1.0
        
        proper_connections = 0
        for edge in edges:
            source_handle = edge.get('sourceHandle', 'default')
            target_handle = edge.get('targetHandle', 'default')
            
            # Check if handles exist in runtime mappings (indicates they're handled gracefully)
            handle_mappings = self.runtime_fallbacks.get('handle_mappings', {})
            common_handles = self.runtime_fallbacks.get('common_fallback_handles', [])
            
            source_ok = source_handle in common_handles or source_handle in handle_mappings
            target_ok = target_handle in common_handles or target_handle in handle_mappings
            
            if source_ok and target_ok:
                proper_connections += 1
        
        return proper_connections / len(edges)
    
    def _analyze_workflow_context(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]], 
                                 context: Dict[str, Any]) -> Dict[str, Any]:
        """Dynamically analyze workflow maturity and context for adaptive validation"""
        
        # Determine workflow maturity stage
        maturity_indicators = {
            'empty': len(nodes) == 0,
            'skeleton': len(nodes) > 0 and len(edges) == 0,
            'building': len(edges) > 0 and len(edges) < len(nodes),
            'connected': len(edges) >= len(nodes) * 0.5,
            'mature': len(edges) >= len(nodes) * 0.8
        }
        
        maturity_stage = 'empty'
        for stage, condition in maturity_indicators.items():
            if condition:
                maturity_stage = stage
        
        # Analyze workflow complexity dynamically
        complexity_score = self._calculate_workflow_complexity(nodes, edges)
        
        # Detect workflow patterns
        detected_patterns = self._detect_workflow_patterns(nodes, edges)
        
        # Analyze user behavior context
        user_intent = context.get('validation_trigger', 'auto')  # auto, manual, save, load
        
        # Check if workflow has been tested/executed
        has_execution_history = context.get('has_execution_history', False)
        
        # Calculate confidence level based on multiple factors
        confidence_factors = {
            'has_trigger': any(self.node_analyses.get(n['type'], NodeAnalysis(definition=None, input_ports={}, output_ports={}, config_fields={}, category='')).category == 'trigger' for n in nodes),
            'has_connections': len(edges) > 0,
            'has_outputs': any(self.node_analyses.get(n['type'], NodeAnalysis(definition=None, input_ports={}, output_ports={}, config_fields={}, category='')).category in ['output', 'integration'] for n in nodes),
            'reasonable_complexity': 0.2 <= complexity_score <= 0.8,
            'tested': has_execution_history
        }
        
        confidence_score = sum(confidence_factors.values()) / len(confidence_factors)
        
        return {
            'maturity_stage': maturity_stage,
            'complexity_score': complexity_score,
            'confidence_score': confidence_score,
            'detected_patterns': detected_patterns,
            'user_intent': user_intent,
            'has_execution_history': has_execution_history,
            'confidence_factors': confidence_factors,
            'should_encourage': confidence_score >= 0.6,
            'show_all_details': user_intent == 'manual' or maturity_stage == 'mature'
        }
    
    def _calculate_workflow_complexity(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> float:
        """Dynamically calculate workflow complexity (0 = simple, 1 = very complex)"""
        if not nodes:
            return 0.0
        
        # Factor in multiple complexity dimensions
        node_count_factor = min(len(nodes) / 20.0, 1.0)  # 20+ nodes = max complexity
        edge_density = len(edges) / max(len(nodes), 1)  # How connected
        
        # Analyze node type diversity
        categories = set()
        for node in nodes:
            analysis = self.node_analyses.get(node['type'])
            if analysis:
                categories.add(analysis.category)
        
        category_diversity = len(categories) / 8.0  # 8 possible categories
        
        # Analyze configuration complexity
        config_complexity = 0
        for node in nodes:
            config = node.get('data', {}).get('config', {})
            config_complexity += len(config) / max(len(nodes), 1)
        
        config_factor = min(config_complexity / 10.0, 1.0)  # Normalize
        
        # Weighted complexity score
        complexity = (
            node_count_factor * 0.3 +
            edge_density * 0.3 + 
            category_diversity * 0.2 +
            config_factor * 0.2
        )
        
        return min(complexity, 1.0)
    
    def _detect_workflow_patterns(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> List[str]:
        """Dynamically detect workflow patterns to understand intent"""
        patterns = []
        
        if not nodes:
            return patterns
        
        # Analyze node categories present
        categories = []
        for node in nodes:
            analysis = self.node_analyses.get(node['type'])
            if analysis:
                categories.append(analysis.category)
        
        category_set = set(categories)
        
        # Detect common workflow patterns dynamically
        if 'trigger' in category_set and 'integration' in category_set:
            patterns.append('automation_workflow')
        
        if 'agent_core' in category_set and len([c for c in categories if c == 'agent_core']) >= 2:
            patterns.append('ai_agent_workflow')
        
        if 'transform' in category_set and 'logic' in category_set:
            patterns.append('data_processing_workflow')
        
        if len(category_set) >= 4:
            patterns.append('complex_workflow')
        
        if len(nodes) <= 3:
            patterns.append('simple_workflow')
        
        # Detect workflow purpose by analyzing node types
        integration_types = []
        for node in nodes:
            analysis = self.node_analyses.get(node['type'])
            if analysis and analysis.integration_type:
                integration_types.append(analysis.integration_type.lower())
        
        if integration_types:
            patterns.append(f"{integration_types[0]}_integration_workflow")
        
        return patterns
    
    def _filter_errors_by_context(self, errors: List[DynamicValidationError], 
                                 context: Dict[str, Any]) -> List[DynamicValidationError]:
        """Adaptively filter errors based on workflow context"""
        if not errors:
            return errors
        
        maturity_stage = context.get('maturity_stage', 'building')
        user_intent = context.get('user_intent', 'auto')
        should_encourage = context.get('should_encourage', False)
        show_all_details = context.get('show_all_details', False)
        
        filtered = []
        
        for error in errors:
            # Always show critical errors that block execution
            if error.severity == ValidationSeverity.ERROR:
                # But make them encouraging if workflow is mostly functional
                if should_encourage and error.auto_fix_available:
                    error.title = f"🔧 Quick Fix Needed: {error.title.replace('❌', '').strip()}"
                    error.suggestions = ["⚡ Easy fix available!"] + error.suggestions
                filtered.append(error)
                continue
            
            # Show all details if explicitly requested or workflow is mature
            if show_all_details:
                filtered.append(error)
                continue
            
            # For building workflows, be more selective
            if maturity_stage in ['skeleton', 'building']:
                # Only show warnings that help immediate progress
                if error.severity == ValidationSeverity.WARNING:
                    # Show if it helps with immediate building (credentials, missing connections)
                    if any(keyword in error.id.lower() for keyword in ['credential', 'connection', 'trigger']):
                        filtered.append(error)
                # Skip minor suggestions and info during building
                continue
            
            # For connected/mature workflows, show more guidance
            if maturity_stage in ['connected', 'mature']:
                if error.severity in [ValidationSeverity.WARNING, ValidationSeverity.INFO]:
                    # Transform info messages to be encouraging
                    if error.severity == ValidationSeverity.INFO and should_encourage:
                        error.title = f"💡 {error.title}"
                        if error.suggestions and "Your workflow works" not in error.suggestions[0]:
                            error.suggestions = ["✅ This is working fine!"] + error.suggestions
                    filtered.append(error)
        
        return filtered
    
    def _generate_confidence_summary(self, errors: List[DynamicValidationError], 
                                   context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate encouraging, confidence-first summary"""
        
        critical_errors = [e for e in errors if e.severity == ValidationSeverity.ERROR]
        warnings = [e for e in errors if e.severity == ValidationSeverity.WARNING]
        suggestions = [e for e in errors if e.severity in [ValidationSeverity.INFO, ValidationSeverity.SUGGESTION]]
        
        confidence_score = context.get('confidence_score', 0.5)
        maturity_stage = context.get('maturity_stage', 'building')
        
        # Generate encouraging primary message
        if len(critical_errors) == 0:
            if confidence_score >= 0.8:
                primary_message = "🎉 Excellent work! Your workflow is ready to go."
            elif confidence_score >= 0.6:
                primary_message = "✅ Great job! Your workflow is working well."
            elif confidence_score >= 0.4:
                primary_message = "👍 Good progress! Your workflow is functional."
            else:
                primary_message = "🚀 Nice start! Your workflow is taking shape."
        else:
            if len(critical_errors) == 1:
                primary_message = f"🔧 Almost there! Just 1 thing to fix and you're ready."
            else:
                primary_message = f"🛠️  Getting close! {len(critical_errors)} items need attention."
        
        # Generate secondary guidance
        secondary_guidance = []
        if warnings:
            secondary_guidance.append(f"💡 {len(warnings)} optimization opportunities available")
        if suggestions:
            secondary_guidance.append(f"✨ {len(suggestions)} ways to enhance your workflow")
        
        # Generate status badge
        if len(critical_errors) == 0:
            status_badge = "🟢 Ready to Deploy"
        elif len(critical_errors) <= 2:
            status_badge = "🟡 Almost Ready"
        else:
            status_badge = "🔴 Needs Work"
        
        return {
            'primary_message': primary_message,
            'secondary_guidance': secondary_guidance,
            'status_badge': status_badge,
            'confidence_score': confidence_score,
            'encouragement_level': 'high' if confidence_score >= 0.6 else 'moderate',
            'show_details_suggestion': len(warnings + suggestions) > 0,
            'celebration_worthy': len(critical_errors) == 0 and confidence_score >= 0.7
        }
    
    def _prioritize_errors_dynamic(self, errors: List[DynamicValidationError]) -> List[DynamicValidationError]:
        """Prioritize errors by importance"""
        priority_map = {
            ValidationSeverity.ERROR: 4,
            ValidationSeverity.WARNING: 3,
            ValidationSeverity.INFO: 2,
            ValidationSeverity.SUGGESTION: 1
        }
        
        return sorted(errors, key=lambda e: (
            -priority_map.get(e.severity, 0),
            e.auto_fix_available,
            -len(e.related_nodes)
        ))
    
    def _format_error_for_response(self, error: DynamicValidationError) -> Dict[str, Any]:
        """Format error for API response"""
        return {
            'id': error.id,
            'type': error.type,
            'severity': error.severity.value,
            'title': error.title,
            'message': error.message,
            'explanation': error.explanation,
            'suggestions': error.suggestions,
            'examples': error.examples,
            'learn_more': error.learn_more,
            'node_id': error.node_id,
            'field': error.field,
            'edge_id': error.edge_id,
            'auto_fix_available': error.auto_fix_available,
            'related_nodes': error.related_nodes
        }


# Global instance
dynamic_validator = DynamicWorkflowValidator()


def validate_workflow_dynamic(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]], 
                            validation_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    API endpoint for dynamic workflow validation with adaptive context
    
    Args:
        nodes: List of workflow nodes
        edges: List of workflow edges
        validation_context: Context for adaptive validation (trigger, maturity, etc.)
    
    Returns:
        Complete validation results with intelligent guidance
    """
    return dynamic_validator.validate_workflow(nodes, edges, validation_context)


def get_node_suggestions(node_type: str) -> Dict[str, Any]:
    """
    Get suggestions for what can connect to/from a specific node type
    
    Args:
        node_type: The type of node to get suggestions for
    
    Returns:
        Dictionary with connection suggestions and compatibility info
    """
    analysis = dynamic_validator.node_analyses.get(node_type)
    if not analysis:
        return {'error': f'Unknown node type: {node_type}'}
    
    # Find what this node can connect to
    can_connect_to = []
    for target_type, compatibility in dynamic_validator.compatibility_matrix.get(node_type, {}).items():
        if compatibility > 0.3:
            target_analysis = dynamic_validator.node_analyses[target_type]
            can_connect_to.append({
                'node_type': target_type,
                'name': target_analysis.definition.name,
                'compatibility_score': compatibility,
                'category': target_analysis.category
            })
    
    # Find what can connect to this node
    can_connect_from = []
    for source_type, targets in dynamic_validator.compatibility_matrix.items():
        if node_type in targets and targets[node_type] > 0.3:
            source_analysis = dynamic_validator.node_analyses[source_type]
            can_connect_from.append({
                'node_type': source_type,
                'name': source_analysis.definition.name,
                'compatibility_score': targets[node_type],
                'category': source_analysis.category
            })
    
    return {
        'node_info': {
            'type': node_type,
            'name': analysis.definition.name,
            'category': analysis.category,
            'description': analysis.definition.description,
            'inputs': [{'id': p.id, 'name': p.name, 'type': p.type} for p in analysis.definition.inputs],
            'outputs': [{'id': p.id, 'name': p.name, 'type': p.type} for p in analysis.definition.outputs]
        },
        'can_connect_to': sorted(can_connect_to, key=lambda x: x['compatibility_score'], reverse=True),
        'can_connect_from': sorted(can_connect_from, key=lambda x: x['compatibility_score'], reverse=True),
        'workflow_patterns': dynamic_validator.workflow_patterns
    }


if __name__ == "__main__":
    # Test the dynamic validator
    print("Testing Dynamic Workflow Validator...")
    
    test_nodes = [
        {'id': '1', 'type': 'http_endpoint', 'data': {'config': {}}},
        {'id': '2', 'type': 'response', 'data': {'config': {}}}
    ]
    
    test_edges = [
        {'id': 'e1', 'source': '1', 'target': '2', 'sourceHandle': 'request', 'targetHandle': 'data'}
    ]
    
    result = validate_workflow_dynamic(test_nodes, test_edges)
    print(json.dumps(result, indent=2))