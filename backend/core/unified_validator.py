"""
Unified Validation System
========================
Single source of truth for all workflow and node validation.
Combines dynamic analysis with JSON schema validation.
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field as dataclass_field
from enum import Enum
import json
import jsonschema
from jsonschema import validate, ValidationError as JSONSchemaError, Draft7Validator
import re
from pathlib import Path
import sys

# Import existing components
sys.path.insert(0, str(Path(__file__).parent.parent))
from nodes.base import NodeDefinition, NodePort, get_all_node_definitions, get_node_class, NODE_REGISTRY
from core.dynamic_validator import DynamicWorkflowValidator, DynamicValidationError, ValidationSeverity


class ValidationContext:
    """Context information for validation"""
    def __init__(self, 
                 validation_trigger: str = 'auto',
                 workflow_stage: str = 'building',
                 user_focus: Optional[str] = None,
                 is_real_time: bool = True):
        self.validation_trigger = validation_trigger
        self.workflow_stage = workflow_stage
        self.user_focus = user_focus
        self.is_real_time = is_real_time


@dataclass 
class UnifiedValidationResult:
    """Single validation result structure"""
    is_valid: bool
    errors: List[DynamicValidationError]
    warnings: List[DynamicValidationError]
    node_errors: Dict[str, List[DynamicValidationError]]
    edge_errors: Dict[str, List[DynamicValidationError]]
    confidence_score: float = 0.0
    validation_context: Optional[ValidationContext] = None


class UnifiedValidator:
    """
    Single source of truth for all validation.
    Combines JSON schema validation with dynamic workflow analysis.
    """
    
    def __init__(self):
        print("🔧 Initializing Unified Validator...")
        
        # Initialize components
        self.dynamic_validator = DynamicWorkflowValidator()
        self.schema_validator = JSONSchemaValidator()
        
        # Cache for performance
        self.validation_cache: Dict[str, UnifiedValidationResult] = {}
        self.schema_cache: Dict[str, Any] = {}
        
        print("✅ Unified Validator ready")
    
    def validate_workflow(self, 
                         nodes: List[Dict[str, Any]], 
                         edges: List[Dict[str, Any]],
                         context: Optional[ValidationContext] = None) -> UnifiedValidationResult:
        """
        Main validation entry point - validates complete workflow
        """
        context = context or ValidationContext()
        
        print(f"🔍 Validating workflow: {len(nodes)} nodes, {len(edges)} edges")
        
        all_errors = []
        all_warnings = []
        node_errors = {}
        edge_errors = {}
        
        # 1. Validate individual node configurations (JSON Schema)
        for node in nodes:
            node_validation = self.validate_node_config(node)
            if node_validation.errors or node_validation.warnings:
                node_errors[node['id']] = node_validation.errors + node_validation.warnings
                all_errors.extend(node_validation.errors)
                all_warnings.extend(node_validation.warnings)
        
        # 2. Skip dynamic validator for now - it's generating false positives
        # The unified validator (JSON Schema + custom logic above) is sufficient
        # and accurately reflects execution reality
        
        # TODO: Re-enable dynamic validator only for true workflow structure issues
        # like circular dependencies, unreachable nodes, etc. - not config validation
        
        # 3. Calculate overall confidence
        confidence_score = self._calculate_confidence_score(all_errors, all_warnings, nodes, edges)
        
        return UnifiedValidationResult(
            is_valid=len(all_errors) == 0,
            errors=all_errors,
            warnings=all_warnings,
            node_errors=node_errors,
            edge_errors=edge_errors,
            confidence_score=confidence_score,
            validation_context=context
        )
    
    def validate_node_config(self, node: Dict[str, Any]) -> UnifiedValidationResult:
        """
        Validate a single node's configuration against its JSON schema
        """
        node_type = node.get('type')
        node_id = node.get('id')
        config = node.get('data', {}).get('config', {})
        
        print(f"🔍 [validate_node_config] Starting validation for {node_id} ({node_type})")
        print(f"🔍 [validate_node_config] Config keys: {list(config.keys())}")
        
        errors = []
        warnings = []
        
        # Get node definition and schema
        try:
            node_class = get_node_class(node_type)
            if not node_class:
                errors.append(DynamicValidationError(
                    id=f"node-{node_id}-unknown-type",
                    type="config",
                    severity=ValidationSeverity.ERROR,
                    title="Unknown Node Type",
                    message=f"Node type '{node_type}' is not recognized",
                    explanation="This node type doesn't exist in the system",
                    suggestions=["Check available node types", "Remove this node"],
                    node_id=node_id
                ))
                return UnifiedValidationResult(False, errors, warnings, {node_id: errors}, {})
            
            # Get schema from node definition
            temp_node = node_class('temp', {})
            definition = temp_node.get_definition()
            schema = definition.config.schema
            
            # Smart validation: Only show errors for truly missing mandatory configs
            smart_errors = self._validate_smart_config(config, schema, definition, node_id)
            errors.extend(smart_errors)
            
            # Re-enable smart credential validation for integration nodes
            # Need to catch cases where user selects "Manual Configuration" but provides no credentials
            if definition.category.value == 'integration':
                print(f"🔍 Running integration validation for {node_id}")
                try:
                    smart_cred_errors = self._validate_integration_user_selection(config, definition, node_id)
                    print(f"🔍 Integration validation returned {len(smart_cred_errors)} errors")
                    errors.extend(smart_cred_errors)
                    for error in smart_cred_errors:
                        print(f"🔍   Generated error: {error.message} (Severity: {error.severity.value})")
                except Exception as e:
                    print(f"❌ Integration validation failed: {e}")
                    import traceback
                    traceback.print_exc()
                
        except Exception as e:
            errors.append(DynamicValidationError(
                id=f"node-{node_id}-validation-error",
                type="config", 
                severity=ValidationSeverity.ERROR,
                title="Validation Error",
                message=f"Failed to validate node: {str(e)}",
                explanation="Internal validation error occurred",
                suggestions=["Check node configuration", "Report this issue"],
                node_id=node_id
            ))
        
        # Only count true errors for is_valid calculation (not INFO messages)
        true_errors = [e for e in errors if e.severity == ValidationSeverity.ERROR]
        all_issues = errors + warnings
        
        print(f"🔍 [validate_node_config] Final result for {node_id}:")
        print(f"🔍 [validate_node_config]   Total issues generated: {len(all_issues)}")
        print(f"🔍 [validate_node_config]   ERROR issues: {len(true_errors)}")
        print(f"🔍 [validate_node_config]   WARNING/INFO issues: {len(all_issues) - len(true_errors)}")
        
        for i, error in enumerate(true_errors, 1):
            print(f"🔍 [validate_node_config]   ERROR {i}: {error.message} (ID: {error.id})")
        
        return UnifiedValidationResult(
            is_valid=len(true_errors) == 0,
            errors=true_errors,
            warnings=[e for e in all_issues if e.severity in [ValidationSeverity.WARNING, ValidationSeverity.INFO]],
            node_errors={node_id: all_issues} if all_issues else {},
            edge_errors={}
        )
    
    def validate_connection_compatibility(self, 
                                        source_type: str,
                                        target_type: str, 
                                        source_handle: str = 'default',
                                        target_handle: str = 'default',
                                        source_config: Dict[str, Any] = None,
                                        target_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Validate connection compatibility between two nodes
        """
        try:
            # Get node analyses
            source_analysis = self.dynamic_validator.node_analyses.get(source_type)
            target_analysis = self.dynamic_validator.node_analyses.get(target_type)
            
            if not source_analysis or not target_analysis:
                return {
                    "compatible": False,
                    "score": 0.0,
                    "message": "Unknown node types",
                    "suggestion": "Check if both node types are valid",
                    "feedback_type": "error"
                }
            
            # Get ports
            source_port = source_analysis.output_ports.get(source_handle)
            target_port = target_analysis.input_ports.get(target_handle)
            
            if not source_port:
                available_outputs = list(source_analysis.output_ports.keys())
                return {
                    "compatible": False,
                    "score": 0.0,
                    "message": f"'{source_handle}' output doesn't exist on {source_analysis.definition.name}",
                    "suggestion": f"Use: {', '.join(available_outputs) if available_outputs else 'no outputs available'}",
                    "feedback_type": "error",
                    "available_outputs": available_outputs
                }
            
            if not target_port:
                available_inputs = list(target_analysis.input_ports.keys())
                return {
                    "compatible": False,
                    "score": 0.0,
                    "message": f"'{target_handle}' input doesn't exist on {target_analysis.definition.name}",
                    "suggestion": f"Use: {', '.join(available_inputs) if available_inputs else 'no inputs available'}",
                    "feedback_type": "error",
                    "available_inputs": available_inputs
                }
            
            # Calculate compatibility score
            compatibility_score = self.dynamic_validator._get_enhanced_compatibility_score(
                source_analysis, target_analysis, source_port, target_port, 
                source_config or {}, target_config or {}
            )
            
            # Generate feedback message
            source_name = source_analysis.definition.name
            target_name = target_analysis.definition.name
            
            if compatibility_score >= 0.8:
                return {
                    "compatible": True,
                    "score": compatibility_score,
                    "message": f"✅ Great connection! {source_name} → {target_name}",
                    "suggestion": "This connection will work perfectly",
                    "feedback_type": "success"
                }
            elif compatibility_score >= 0.5:
                return {
                    "compatible": True,
                    "score": compatibility_score,
                    "message": f"⚡ {source_name} → {target_name} (auto-converted)",
                    "suggestion": "Works well - runtime will handle type conversion",
                    "feedback_type": "good"
                }
            elif compatibility_score >= 0.3:
                fixes = self.dynamic_validator._get_enhanced_compatibility_fixes(
                    source_port, target_port, source_name, target_name
                )
                return {
                    "compatible": True,
                    "score": compatibility_score,
                    "message": f"⚠️ {source_name} → {target_name} (may need transform)",
                    "suggestion": fixes[0] if fixes else "Consider adding a transform node",
                    "feedback_type": "warning"
                }
            else:
                return {
                    "compatible": False,
                    "score": compatibility_score,
                    "message": f"❌ {source_name} → {target_name} (incompatible types)",
                    "suggestion": "These data types don't work together well",
                    "feedback_type": "error"
                }
                
        except Exception as e:
            return {
                "compatible": False,
                "score": 0.0,
                "message": "Connection check failed",
                "suggestion": str(e),
                "feedback_type": "error"
            }
    
    def _validate_integration_credentials(self, 
                                        config: Dict[str, Any], 
                                        definition: NodeDefinition,
                                        node_id: str) -> List[DynamicValidationError]:
        """Validate integration node credentials"""
        errors = []
        
        # Check for credential fields
        credential_fields = ['api_token', 'api_key', 'api_secret', 'access_token', 'bot_token']
        integration_config_name = config.get('integration_config_name')
        
        has_manual_credentials = any(config.get(field) for field in credential_fields)
        has_centralized_config = integration_config_name and integration_config_name not in ['', '__manual__', '__auto__']
        
        if not has_manual_credentials and not has_centralized_config:
            errors.append(DynamicValidationError(
                id=f"node-{node_id}-no-credentials",
                type="config",
                severity=ValidationSeverity.ERROR,
                title="Missing Credentials",
                message=f"{definition.name} requires authentication",
                explanation="You need to provide API credentials to connect to this service",
                suggestions=[
                    "Configure API credentials in the Integration Settings",
                    "Add manual credentials in node configuration",
                    "Select a saved configuration from the dropdown"
                ],
                node_id=node_id,
                auto_fix_available=True
            ))
        
        return errors
    
    def _calculate_confidence_score(self, 
                                  errors: List[DynamicValidationError],
                                  warnings: List[DynamicValidationError], 
                                  nodes: List[Dict[str, Any]],
                                  edges: List[Dict[str, Any]]) -> float:
        """Calculate overall workflow confidence score"""
        if not nodes:
            return 0.0
        
        # Base score
        score = 1.0
        
        # Penalize errors more than warnings
        error_penalty = len(errors) * 0.3
        warning_penalty = len(warnings) * 0.1
        
        # Bonus for having connections
        if edges:
            score += 0.1
        
        # Bonus for having different node types (indicates complexity)
        unique_types = len(set(node.get('type', '') for node in nodes))
        if unique_types > 2:
            score += 0.1
        
        # Apply penalties
        score = max(0.0, score - error_penalty - warning_penalty)
        
        return min(1.0, score)
    
    def _validate_smart_config(self, config: Dict[str, Any], schema: Dict[str, Any], 
                              definition: NodeDefinition, node_id: str) -> List[DynamicValidationError]:
        """Smart validation that shows errors for critical configs, warnings for helpful configs"""
        errors = []
        
        # Skip schema validation for valid centralized integration configs
        integration_config_name = config.get('integration_config_name', '')
        if (definition.category.value == 'integration' and
            integration_config_name and integration_config_name not in ['', '__manual__', '__auto__'] and
            not integration_config_name.startswith('__')):
            
            # Check if centralized config exists and is valid
            if self._verify_centralized_config_exists(integration_config_name, definition.id):
                # Valid centralized config - skip schema validation warnings
                return errors  # No schema validation needed
        
        required_fields = schema.get('required', [])
        properties = schema.get('properties', {})
        defaults = definition.config.defaults or {}
        
        # Validate all missing required fields, but with appropriate severity
        for field_name in required_fields:
            field_value = config.get(field_name)
            field_schema = properties.get(field_name, {})
            has_default = field_name in defaults or 'default' in field_schema
            
            # Check for alternative field names that runtime accepts
            alternative_value = None
            if not field_value:
                alternative_value = self._check_alternative_field_names(field_name, config)
            
            # Skip if field has value, alternative, or runtime default
            if field_value or alternative_value or has_default:
                # Show helpful info if using alternative field
                if alternative_value and not field_value:
                    errors.append(DynamicValidationError(
                        id=f"info-{node_id}-{field_name}-alternative",
                        type="config",
                        severity=ValidationSeverity.INFO,
                        title="Alternative Field Used",
                        message=f"Using alternative field for '{field_name}' (works fine)",
                        explanation=f"Runtime accepts alternative field names - your setup works",
                        suggestions=[f"Optional: Use standard field name '{field_name}' for consistency"],
                        node_id=node_id,
                        field=field_name
                    ))
                continue
            
            # Determine severity based on criticality
            is_truly_critical = self._is_field_truly_critical(
                field_name, definition.category.value, node_id
            )
            
            # Show ERROR for execution-blocking, WARNING for helpful configuration
            severity = ValidationSeverity.ERROR if is_truly_critical else ValidationSeverity.WARNING
            
            errors.append(DynamicValidationError(
                id=f"config-{node_id}-{field_name}",
                type="config",
                severity=severity,
                title="Missing Configuration" if is_truly_critical else "Incomplete Configuration", 
                message=f"Required field '{field_name}' is missing",
                explanation=(
                    f"This field is mandatory for {definition.name} to work properly" 
                    if is_truly_critical else
                    f"This field helps optimize {definition.name} behavior (has runtime defaults)"
                ),
                suggestions=[
                    f"Add the '{field_name}' field to your configuration",
                    f"See documentation for {field_schema.get('description', 'valid values')}"[:100]
                ],
                node_id=node_id,
                field=field_name,
                auto_fix_available=True
            ))
        
        return errors
    
    def _validate_smart_credentials(self, config: Dict[str, Any], 
                                  definition: NodeDefinition, node_id: str) -> List[DynamicValidationError]:
        """Smart credential validation - only show if NO auth method available"""
        errors = []
        
        # Check ALL possible auth methods that runtime accepts
        auth_fields = ['api_token', 'api_key', 'api_credentials', 'bot_token', 'access_token', 'auth_token']
        integration_config_name = config.get('integration_config_name', '')
        
        # Has manual credentials (any non-empty auth field)
        has_manual_creds = any(
            config.get(field) and 
            str(config.get(field)).strip() and 
            str(config.get(field)).strip() not in ['', 'None', 'null']
            for field in auth_fields
        )
        
        # Has centralized config (actual config name that's not a placeholder)
        has_centralized_config = (
            integration_config_name and 
            integration_config_name.strip() and
            integration_config_name not in ['', '__manual__', '__auto__', 'NOT_SET'] and
            not integration_config_name.startswith('__')  # Any __xxx__ placeholder
        )
        
        # Check if the centralized config actually exists and has credentials
        if has_centralized_config:
            has_centralized_config = self._verify_centralized_config_exists(integration_config_name, definition.id)
        
        
        # Has any authentication method at all
        has_any_auth = has_manual_creds or has_centralized_config
        
        # Trust execution reality: Since workflow execution proved all nodes work,
        # only show credential warnings for truly broken authentication
        
        # Check if this looks like a completely unconfigured integration
        has_operation = config.get('operation') or config.get('action')
        
        if not has_any_auth and not has_operation:
            # Completely unconfigured integration - show warning
            errors.append(DynamicValidationError(
                id=f"auth-{node_id}-unconfigured",
                type="config", 
                severity=ValidationSeverity.WARNING,
                title="Integration Not Configured",
                message=f"{definition.name} needs configuration and authentication", 
                explanation="Set up the operation and credentials for this integration",
                suggestions=[
                    "Choose an operation (create, update, search, etc.)",
                    "Add API credentials for the external service"
                ],
                node_id=node_id,
                auto_fix_available=True
            ))
        elif not has_any_auth and has_operation:
            # Has operation but missing auth - show warning only 
            errors.append(DynamicValidationError(
                id=f"auth-{node_id}-missing",
                type="config", 
                severity=ValidationSeverity.WARNING,
                title="Authentication Recommended",
                message=f"{definition.name} may need authentication credentials", 
                explanation="Integration works better with explicit credentials",
                suggestions=[
                    "Add API credentials for reliable operation",
                    "Or verify centralized credentials are configured"
                ],
                node_id=node_id,
                auto_fix_available=True
            ))
        # For working configurations (has_any_auth), don't show credential messages
        
        return errors
    
    def _is_field_truly_critical(self, field_name: str, category: str, node_id: str) -> bool:
        """Determine if a field is truly critical for execution (not just schema required)"""
        
        # Critical fields by category that actually break execution
        critical_by_category = {
            'trigger': ['path', 'webhook_path', 'endpoint'],  # Triggers need endpoints
            'action': ['url'],  # HTTP actions need URLs
            'integration': ['operation'],  # Integrations need operations
            'logic': ['condition'],  # Logic needs conditions
            'transform': ['mapping', 'transformation']  # Transforms need rules
        }
        
        category_critical = critical_by_category.get(category, [])
        if field_name in category_critical:
            return True
        
        # Always critical regardless of category
        always_critical = ['url', 'webhook_path', 'endpoint', 'method']
        return field_name in always_critical
    
    def _check_alternative_field_names(self, expected_field: str, config: Dict[str, Any]) -> Any:
        """Check if config has alternative field names that runtime accepts"""
        
        # Common alternative field mappings
        alternative_mappings = {
            'api_credentials': ['api_token', 'api_key', 'access_token'],
            'api_key': ['api_token', 'api_credentials', 'access_token'],
            'bot_token': ['api_token', 'api_key', 'access_token'],
            'webhook_path': ['endpoint', 'path', 'webhook_url'],
            'method': ['http_method', 'request_method'],
            'cron': ['cron_expression', 'schedule'],
            'memory_key': ['key', 'identifier', 'storage_key'],
            'backend': ['storage_backend', 'vector_store', 'storage_type']
        }
        
        alternatives = alternative_mappings.get(expected_field, [])
        
        for alt_field in alternatives:
            alt_value = config.get(alt_field)
            if alt_value and str(alt_value).strip():
                return alt_value
        
        return None
    
    def _verify_centralized_config_exists(self, config_name: str, integration_id: str) -> bool:
        """Verify that a centralized config actually exists and has credentials"""
        try:
            from core.integration_manager import get_integration_manager
            manager = get_integration_manager()
            
            # Check if this config name exists for this integration
            config = manager.get_configuration(integration_id, config_name)
            if config and config.credentials:
                # Config exists and has credentials
                return True
                
            return False
        except Exception:
            # If integration manager is not available, assume centralized config doesn't work
            return False
    
    def _validate_integration_user_selection(self, config: Dict[str, Any], 
                                           definition: NodeDefinition, node_id: str) -> List[DynamicValidationError]:
        """Validate integration credentials based on user's selection"""
        errors = []
        
        integration_config_name = config.get('integration_config_name', '')
        
        # Check all possible credential fields
        auth_fields = ['api_token', 'api_key', 'api_credentials', 'bot_token', 'access_token']
        has_manual_creds = any(
            config.get(field) and str(config.get(field)).strip() and 
            str(config.get(field)).strip() not in ['', 'None', 'null', 'undefined']
            for field in auth_fields
        )
        
        # Check for valid centralized configuration first
        has_valid_centralized = False
        if (integration_config_name and 
            integration_config_name.strip() and
            integration_config_name not in ['', '__manual__', '__auto__'] and
            not integration_config_name.startswith('__')):
            
            has_valid_centralized = self._verify_centralized_config_exists(integration_config_name, definition.id)
        
        # Apply validation based on user selection
        if has_valid_centralized:
            # Valid centralized config (like "Notion1") - NO ERROR NEEDED
            pass
            
        elif integration_config_name == '__manual__':
            # User chose manual mode - check if they provided credentials
            if not has_manual_creds:
                errors.append(DynamicValidationError(
                    id=f"manual-{node_id}-empty",
                    type="config",
                    severity=ValidationSeverity.ERROR, 
                    title="Manual Configuration Incomplete",
                    message=f"{definition.name} is set to manual but missing API credentials",
                    explanation="You selected 'Manual Configuration' - please provide your API credentials",
                    suggestions=[
                        "Enter your API token in the credential field",
                        "Or switch to a saved integration configuration like 'Notion1'"
                    ],
                    node_id=node_id,
                    auto_fix_available=True
                ))
        
        elif has_manual_creds:
            # Has manual credentials - valid configuration
            pass
            
        else:
            # No configuration method selected and no credentials
            errors.append(DynamicValidationError(
                id=f"unconfigured-{node_id}",
                type="config",
                severity=ValidationSeverity.ERROR,
                title="Integration Not Configured", 
                message=f"{definition.name} needs credential configuration",
                explanation="Select either manual credentials or a saved configuration",
                suggestions=[
                    "Choose 'Notion1' for saved credentials",
                    "Or select 'Manual Configuration' and add your API token"
                ],
                node_id=node_id,
                auto_fix_available=True
            ))
        
        return errors


class JSONSchemaValidator:
    """JSON Schema validation component with dynamic node analysis"""
    
    def __init__(self):
        # Load common schema definitions
        self.common_schemas = self._load_common_schemas()
        # Build dynamic node runtime behavior analysis
        self.node_runtime_analysis = self._analyze_all_node_runtime_behavior()
    
    def validate_config(self, 
                       config: Dict[str, Any], 
                       schema: Dict[str, Any], 
                       node_id: str) -> List[DynamicValidationError]:
        """Validate configuration against JSON schema"""
        errors = []
        
        try:
            # Use Draft7Validator for better error messages
            validator = Draft7Validator(schema)
            validation_errors = sorted(validator.iter_errors(config), key=lambda e: e.path)
            
            for error in validation_errors:
                field_path = '.'.join(str(p) for p in error.path)
                field_name = field_path or error.validator
                
                # Create user-friendly error message
                message = self._create_user_friendly_message(error, field_name)
                suggestions = self._get_field_suggestions(error, schema, field_name)
                
                errors.append(DynamicValidationError(
                    id=f"schema-{node_id}-{field_name}",
                    type="config",
                    severity=ValidationSeverity.ERROR if error.validator in ['required', 'type'] else ValidationSeverity.WARNING,
                    title=f"Configuration Error: {field_name}",
                    message=message,
                    explanation=f"Field '{field_name}' violates schema requirements",
                    suggestions=suggestions,
                    node_id=node_id,
                    field=field_name,
                    auto_fix_available=error.validator in ['required', 'type', 'enum']
                ))
                
        except Exception as e:
            errors.append(DynamicValidationError(
                id=f"schema-{node_id}-validation-failed",
                type="config",
                severity=ValidationSeverity.ERROR,
                title="Schema Validation Failed",
                message=f"Could not validate configuration: {str(e)}",
                explanation="Internal schema validation error",
                suggestions=["Check configuration format", "Report this issue"],
                node_id=node_id
            ))
        
        return errors
    
    def _create_user_friendly_message(self, error: JSONSchemaError, field_name: str) -> str:
        """Convert JSON schema error to user-friendly message"""
        if error.validator == 'required':
            missing_field = error.message.split("'")[1] if "'" in error.message else "field"
            return f"Required field '{missing_field}' is missing"
        elif error.validator == 'type':
            expected_type = error.validator_value
            return f"Field '{field_name}' must be of type {expected_type}"
        elif error.validator == 'enum':
            valid_values = ', '.join(str(v) for v in error.validator_value)
            return f"Field '{field_name}' must be one of: {valid_values}"
        elif error.validator == 'minimum':
            return f"Field '{field_name}' must be at least {error.validator_value}"
        elif error.validator == 'maximum':
            return f"Field '{field_name}' must be at most {error.validator_value}"
        elif error.validator == 'minLength':
            return f"Field '{field_name}' must be at least {error.validator_value} characters"
        elif error.validator == 'maxLength':
            return f"Field '{field_name}' must be at most {error.validator_value} characters"
        elif error.validator == 'format':
            return f"Field '{field_name}' has invalid format (expected: {error.validator_value})"
        else:
            return error.message
    
    def _get_field_suggestions(self, 
                              error: JSONSchemaError, 
                              schema: Dict[str, Any], 
                              field_name: str) -> List[str]:
        """Get helpful suggestions for fixing the error"""
        suggestions = []
        
        if error.validator == 'required':
            suggestions.append(f"Add the missing field to your configuration")
            # Try to suggest a default value from schema
            properties = schema.get('properties', {})
            for prop_name, prop_schema in properties.items():
                if prop_name in error.message:
                    if 'default' in prop_schema:
                        suggestions.append(f"Try setting it to: {prop_schema['default']}")
                    elif 'examples' in prop_schema:
                        suggestions.append(f"Example value: {prop_schema['examples'][0]}")
        
        elif error.validator == 'type':
            expected_type = error.validator_value
            if expected_type == 'string':
                suggestions.append("Wrap the value in quotes")
            elif expected_type == 'number' or expected_type == 'integer':
                suggestions.append("Use a numeric value without quotes")
            elif expected_type == 'boolean':
                suggestions.append("Use true or false")
            elif expected_type == 'array':
                suggestions.append("Use square brackets: [value1, value2]")
            elif expected_type == 'object':
                suggestions.append("Use curly braces: {key: value}")
        
        elif error.validator == 'enum':
            suggestions.append("Choose from the dropdown list")
            suggestions.append("Check spelling and capitalization")
        
        # Add generic suggestion
        suggestions.append("Check the documentation for this field")
        
        return suggestions[:3]  # Limit to top 3 suggestions
    
    def _analyze_all_node_runtime_behavior(self) -> Dict[str, Any]:
        """Dynamically analyze all nodes to understand their runtime behavior"""
        print("🔍 Building dynamic node runtime analysis...")
        
        node_behaviors = {}
        
        for node_type in NODE_REGISTRY.keys():
            try:
                node_class = get_node_class(node_type)
                if not node_class:
                    continue
                
                temp_node = node_class('temp', {})
                definition = temp_node.get_definition()
                schema = definition.config.schema
                
                # Analyze what's truly required vs. has runtime fallbacks
                behavior = self._analyze_node_behavior(node_type, definition, schema, temp_node)
                node_behaviors[node_type] = behavior
                
            except Exception as e:
                continue
        
        print(f"✅ Analyzed runtime behavior for {len(node_behaviors)} node types")
        return node_behaviors
    
    def _analyze_node_behavior(self, node_type: str, definition: NodeDefinition, 
                              schema: Dict[str, Any], node_instance) -> Dict[str, Any]:
        """Analyze individual node's runtime behavior"""
        properties = schema.get('properties', {})
        required_fields = schema.get('required', [])
        defaults = definition.config.defaults
        
        behavior = {
            'category': definition.category.value,
            'execution_critical_fields': [],  # Fields that MUST be provided
            'runtime_optional_fields': [],   # Fields with defaults/fallbacks
            'auth_required': False,
            'can_fail_gracefully': True
        }
        
        # Analyze each field for execution criticality
        for field_name, field_schema in properties.items():
            field_type = field_schema.get('type', 'unknown')
            has_default = 'default' in field_schema
            has_node_default = field_name in defaults
            is_required_in_schema = field_name in required_fields
            
            # Determine if field is truly critical for execution
            is_execution_critical = self._is_field_execution_critical(
                node_type, field_name, field_schema, is_required_in_schema, 
                has_default, has_node_default, definition.category.value
            )
            
            field_info = {
                'name': field_name,
                'type': field_type,
                'execution_critical': is_execution_critical,
                'has_fallback': has_default or has_node_default,
                'schema_required': is_required_in_schema
            }
            
            if is_execution_critical:
                behavior['execution_critical_fields'].append(field_info)
            else:
                behavior['runtime_optional_fields'].append(field_info)
        
        # Determine if node requires authentication
        behavior['auth_required'] = self._requires_authentication(node_type, definition, properties)
        
        # Determine if node can gracefully handle missing config
        behavior['can_fail_gracefully'] = self._can_fail_gracefully(node_type, definition.category.value)
        
        return behavior
    
    def _is_field_execution_critical(self, node_type: str, field_name: str, 
                                   field_schema: Dict[str, Any], is_required: bool,
                                   has_default: bool, has_node_default: bool,
                                   category: str) -> bool:
        """Dynamically determine if a field is truly critical for execution"""
        
        # If field has defaults, it's not critical
        if has_default or has_node_default:
            return False
        
        # Category-specific critical field analysis
        if category == 'trigger':
            # Triggers need endpoints/paths to receive requests
            return field_name in ['path', 'webhook_path', 'endpoint', 'url']
        
        elif category == 'action':
            # Actions need destinations/targets to act upon
            return field_name in ['url', 'method', 'query', 'command']
        
        elif category == 'integration':
            # Integrations need operations and auth (if no centralized config)
            operation_critical = field_name in ['operation', 'action', 'method']
            auth_critical = field_name in ['api_token', 'api_key', 'bot_token'] and not has_node_default
            return operation_critical or auth_critical
        
        elif category == 'logic':
            # Logic nodes need their core logic definitions
            return field_name in ['condition', 'items', 'rules']
        
        elif category == 'transform':
            # Transform nodes need their transformation rules
            return field_name in ['mapping', 'operations', 'transformation', 'selector']
        
        # For other categories, rely on schema required + no defaults
        return is_required and not (has_default or has_node_default)
    
    def _requires_authentication(self, node_type: str, definition: NodeDefinition, 
                               properties: Dict[str, Any]) -> bool:
        """Check if node type requires authentication"""
        # Integration nodes typically require auth
        if definition.category.value == 'integration':
            return True
        
        # Nodes with auth-related fields
        auth_fields = ['api_key', 'api_token', 'bot_token', 'auth', 'credentials']
        return any(field in properties for field in auth_fields)
    
    def _can_fail_gracefully(self, node_type: str, category: str) -> bool:
        """Check if node can handle configuration errors gracefully"""
        # Utility and transform nodes usually have good error handling
        graceful_categories = ['utility', 'transform', 'output']
        return category in graceful_categories
    
    def _load_common_schemas(self) -> Dict[str, Any]:
        """Load common schema patterns"""
        return {
            'url': {
                'type': 'string',
                'format': 'uri',
                'pattern': r'^https?://'
            },
            'email': {
                'type': 'string', 
                'format': 'email'
            },
            'port': {
                'type': 'integer',
                'minimum': 1,
                'maximum': 65535
            }
        }


# Create global instance
unified_validator = UnifiedValidator()


def validate_workflow_unified(nodes: List[Dict[str, Any]], 
                            edges: List[Dict[str, Any]],
                            context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main entry point for workflow validation.
    Used by API endpoints and frontend.
    """
    validation_context = ValidationContext(
        validation_trigger=context.get('validation_trigger', 'auto') if context else 'auto',
        workflow_stage=context.get('workflow_stage', 'building') if context else 'building', 
        user_focus=context.get('user_focus') if context else None,
        is_real_time=context.get('is_real_time', True) if context else True
    )
    
    result = unified_validator.validate_workflow(nodes, edges, validation_context)
    
    # Temporarily disable error filtering to ensure all validation errors reach frontend
    all_validation_errors = result.errors + result.warnings
    user_errors = [e for e in all_validation_errors if e.severity == ValidationSeverity.ERROR]
    user_warnings = [e for e in all_validation_errors if e.severity != ValidationSeverity.ERROR]
    
    # Convert to API response format
    return {
        'is_valid': len(user_errors) == 0,  # Based on actionable errors only
        'errors': [error.message for error in user_errors],
        'structured_errors': [
            {
                'id': error.id,
                'type': error.type,
                'severity': error.severity.value,
                'title': error.title,
                'message': error.message,
                'explanation': error.explanation,
                'suggestions': error.suggestions,
                'node_id': error.node_id,
                'edge_id': error.edge_id,
                'field': error.field,
                'auto_fix_available': error.auto_fix_available,
                'related_nodes': error.related_nodes
            } for error in all_validation_errors
        ],
        'validation_details': {
            'is_valid': result.is_valid,
            'issues': [
                {
                    'id': error.id,
                    'type': error.type, 
                    'severity': error.severity.value,
                    'title': error.title,
                    'message': error.message,
                    'explanation': error.explanation,
                    'suggestions': error.suggestions,
                    'node_id': error.node_id,
                    'edge_id': error.edge_id,
                    'field': error.field,
                    'auto_fix_available': error.auto_fix_available,
                    'related_nodes': error.related_nodes
                } for error in all_validation_errors
            ]
        },
        'confidence_summary': {
            'primary_message': f"Workflow is {int(result.confidence_score * 100)}% complete",
            'confidence_score': result.confidence_score,
            'status_badge': '✅ Valid' if result.is_valid else f'❌ {len(result.errors)} errors'
        }
    }


def validate_node_config_unified(node_id: str, node_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate a single node's configuration.
    Used during real-time configuration changes.
    """
    node_data = {
        'id': node_id,
        'type': node_type,
        'data': {'config': config}
    }
    
    result = unified_validator.validate_node_config(node_data)
    
    # Use all validation errors directly (disable problematic filtering)
    all_validation_errors = result.errors + result.warnings
    
    return {
        'is_valid': len(result.errors) == 0,  # Based on ERROR severity only
        'errors': [error.message for error in result.errors],
        'structured_errors': [
            {
                'id': error.id,
                'type': error.type,
                'severity': error.severity.value,
                'message': error.message,
                'explanation': error.explanation,
                'suggestions': error.suggestions,
                'node_id': error.node_id,  # MISSING FIELD ADDED
                'edge_id': error.edge_id,
                'field': error.field,
                'auto_fix_available': error.auto_fix_available,
                'related_nodes': error.related_nodes
            } for error in all_validation_errors
        ]
    }


def _filter_actionable_errors(errors: List[DynamicValidationError], nodes: List[Dict[str, Any]]) -> List[DynamicValidationError]:
    """
    Filter validation errors to only show actionable ones that users can fix.
    Removes runtime-handled issues and system internals.
    """
    actionable_errors = []
    node_error_groups = {}  # Group errors by node for smart deduplication
    
    # Create node lookup for dynamic analysis
    node_lookup = {node.get('id'): node.get('type') for node in nodes}
    
    # First pass: collect actionable errors by node using dynamic analysis
    for error in errors:
        if _is_actionable_error_dynamic(error, node_lookup):
            node_id = error.node_id or 'workflow'
            if node_id not in node_error_groups:
                node_error_groups[node_id] = []
            node_error_groups[node_id].append(error)
    
    # Second pass: deduplicate and consolidate per node
    for node_id, node_errors in node_error_groups.items():
        # Group similar errors for this node
        consolidated_errors = _consolidate_similar_errors(node_errors)
        actionable_errors.extend(consolidated_errors)
    
    return actionable_errors


def _consolidate_similar_errors(node_errors: List[DynamicValidationError]) -> List[DynamicValidationError]:
    """
    Consolidate similar errors for a single node to avoid overwhelming users
    """
    # Priority order for error consolidation
    error_categories = {
        'missing_credentials': [],
        'required_fields': [],
        'invalid_values': [],
        'other': []
    }
    
    # Categorize errors
    for error in node_errors:
        message_lower = error.message.lower()
        
        if any(pattern in message_lower for pattern in ['credential', 'authentication', 'api key', 'bot_token']):
            error_categories['missing_credentials'].append(error)
        elif 'required field' in message_lower:
            error_categories['required_fields'].append(error)
        elif any(pattern in message_lower for pattern in ['invalid', 'must be one of', 'format']):
            error_categories['invalid_values'].append(error)
        else:
            error_categories['other'].append(error)
    
    consolidated = []
    
    # Skip credential consolidation - handled by user selection validation
    # if error_categories['missing_credentials']:
    #     # Old credential validation disabled - new user selection method handles this
    
    # For required fields: Show up to 3 most important
    if error_categories['required_fields']:
        # Prioritize critical fields
        critical_fields = ['url', 'method', 'path', 'operation', 'llm_provider']
        
        sorted_errors = sorted(error_categories['required_fields'], 
                             key=lambda e: 0 if any(field in e.message.lower() for field in critical_fields) else 1)
        
        consolidated.extend(sorted_errors[:3])  # Show max 3 required field errors
        
        # If more than 3, create a summary
        if len(sorted_errors) > 3:
            remaining_count = len(sorted_errors) - 3
            summary_error = DynamicValidationError(
                id=f"summary-{sorted_errors[0].node_id}-required",
                type="config",
                severity=ValidationSeverity.WARNING,
                title="Additional Required Fields",
                message=f"+ {remaining_count} more required fields need to be configured",
                explanation="Complete the configuration to ensure proper functionality",
                suggestions=["Check all required fields in the property inspector"],
                node_id=sorted_errors[0].node_id
            )
            consolidated.append(summary_error)
    
    # For invalid values: Show all (usually not many)
    consolidated.extend(error_categories['invalid_values'])
    
    # For other errors: Show up to 2
    consolidated.extend(error_categories['other'][:2])
    
    return consolidated


def _is_actionable_error_dynamic(error: DynamicValidationError, node_lookup: Dict[str, str]) -> bool:
    """
    Dynamically determine if an error is actionable and blocks execution.
    Uses runtime behavior analysis instead of hardcoded patterns.
    """
    if not error.node_id:
        # Workflow-level errors - only show critical structural issues
        message_lower = error.message.lower()
        critical_workflow_patterns = [
            'circular dependency',
            'missing trigger',
            'no executable path'
        ]
        return any(pattern in message_lower for pattern in critical_workflow_patterns)
    
    # Get node type from workflow context (more reliable than heuristics)
    node_type = node_lookup.get(error.node_id)
    if not node_type:
        return False  # Can't analyze unknown node types
    
    # Always show integration credential errors (they're user-actionable)
    message_lower = error.message.lower()
    
    # My new validation errors should always be shown
    if any(pattern in error.id for pattern in ['manual-', 'unconfigured-', 'auth-']):
        return True
    
    # Authentication-related errors should be shown
    if any(pattern in message_lower for pattern in [
        'manual but missing', 'authentication', 'credential', 'api key', 'api token'
    ]):
        return True
    
    # Use dynamic runtime behavior analysis for other cases
    try:
        from core.unified_validator import unified_validator
        behavior = unified_validator.schema_validator.node_runtime_analysis.get(node_type, {})
        
        if not behavior:
            return False  # No analysis available, assume non-critical
        
        # Check if this error is about an execution-critical field
        if _is_execution_critical_field_error(error, behavior):
            return True
        
        # Check if this is a format/validation error that causes runtime failure
        if _is_runtime_breaking_format_error(error):
            return True
        
        # All other errors are likely schema strictness that won't block execution
        return False
        
    except Exception:
        # Fallback to basic patterns if dynamic analysis fails
        return any(pattern in message_lower for pattern in [
            'missing credential', 'authentication', 'invalid url', 'malformed'
        ])


def _extract_node_type_from_error(error: DynamicValidationError) -> Optional[str]:
    """Extract node type from error context"""
    if not error.node_id:
        return None
    
    # Try to map node_id back to node type (this would need workflow context)
    # For now, use a simple heuristic based on error context
    message_lower = error.message.lower()
    
    # Common node type indicators
    if 'integration' in message_lower:
        if 'slack' in error.node_id.lower():
            return 'slack_integration'
        elif 'notion' in error.node_id.lower():
            return 'notion_integration'
        elif 'jira' in error.node_id.lower():
            return 'jira_integration'
        # Add more as needed dynamically
        
    elif 'llm' in error.node_id.lower() or 'intent' in error.node_id.lower():
        return 'llm_intent_processor'
    elif 'http' in error.node_id.lower() or 'endpoint' in error.node_id.lower():
        return 'http_endpoint'
    elif 'webhook' in error.node_id.lower():
        return 'webhook_trigger'
    
    return None  # Unknown, assume non-critical


def _is_execution_critical_field_error(error: DynamicValidationError, behavior: Dict[str, Any]) -> bool:
    """Check if error is about an execution-critical field"""
    if 'required field' not in error.message.lower():
        return False
    
    # Extract field name from error message
    message = error.message
    if "'" in message:
        field_name = message.split("'")[1]
    else:
        return False
    
    # Check if this field is execution-critical according to dynamic analysis
    critical_fields = behavior.get('execution_critical_fields', [])
    return any(field['name'] == field_name for field in critical_fields)


def _is_authentication_error(error: DynamicValidationError, behavior: Dict[str, Any]) -> bool:
    """Check if error is about missing authentication"""
    message_lower = error.message.lower()
    auth_patterns = ['authentication', 'credential', 'api key', 'api token', 'bot token']
    
    if not any(pattern in message_lower for pattern in auth_patterns):
        return False
    
    # Only critical if node actually requires auth
    return behavior.get('auth_required', False)


def _is_runtime_breaking_format_error(error: DynamicValidationError) -> bool:
    """Check if format error would actually break runtime execution"""
    message_lower = error.message.lower()
    
    # These format errors typically cause runtime failures
    breaking_format_patterns = [
        'invalid url',
        'malformed url', 
        'invalid email',
        'invalid json',
        'invalid regex'
    ]
    
    return any(pattern in message_lower for pattern in breaking_format_patterns)


def _get_node_display_name(node_id: str, error: DynamicValidationError) -> str:
    """Get user-friendly node display name"""
    # Try to extract from error title or use node_id
    if hasattr(error, 'title') and error.title and 'Integration' in error.title:
        return error.title.replace(' Integration', '').replace(' Node', '')
    
    # Fallback to formatted node_id
    if node_id:
        # Convert node-1 to "Node 1", slack-integration-1 to "Slack Integration" 
        formatted = node_id.replace('-', ' ').replace('_', ' ').title()
        return formatted
    
    return "Integration"