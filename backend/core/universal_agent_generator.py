"""
Universal Agent Generator
=========================
Generates agents using Jira-compatible architecture for any domain.
"""

from typing import Dict, Any, List, Optional, Set
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
import re
from jinja2 import Environment, FileSystemLoader, Template

from .workflow_runtime import WorkflowDefinition
from nodes.base import NODE_REGISTRY


class UniversalAgentGenerator:
    """
    Generates complete agents with Jira-compatible architecture for any domain.
    """
    
    def __init__(self, templates_dir: Optional[Path] = None):
        self.templates_dir = templates_dir or Path(__file__).parent.parent / "templates" / "agent"
        
        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # Add custom filters
        self.jinja_env.filters['title'] = self._title_filter
        self.jinja_env.filters['snake_case'] = self._snake_case_filter
        self.jinja_env.filters['camel_case'] = self._camel_case_filter
        
    def generate_agent(self, 
                      workflow: WorkflowDefinition,
                      output_dir: Path,
                      agent_config: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """
        Generate a complete Jira-compatible agent from workflow.
        
        Args:
            workflow: The workflow definition
            output_dir: Directory to write agent files
            agent_config: Additional agent configuration
            
        Returns:
            Dict mapping filenames to their content
        """
        agent_config = agent_config or {}
        
        # Extract comprehensive context from workflow
        context = self._prepare_universal_context(workflow, agent_config)
        
        # Generate all agent files using templates
        files = {}
        
        # Agent package structure
        package_name = context['package_name']
        
        # Main application file
        files['agent.py'] = self._render_template('main_app.py.jinja2', context)
        
        # Package init
        files[f'{package_name}/__init__.py'] = ''
        
        # Base agent (ADK compatible) - use enhanced version if advanced features detected
        base_template = 'enhanced_base_agent.py.jinja2' if context.get('use_enhanced_base', False) else 'base_agent.py.jinja2'
        files[f'{package_name}/base_agent.py'] = self._render_template(base_template, context)
        
        # Domain-specific agent
        files[f'{package_name}/agent.py'] = self._render_template('domain_agent.py.jinja2', context)
        
        # Action executor
        files[f'{package_name}/actions/__init__.py'] = ''
        files[f'{package_name}/actions/action_executor.py'] = self._render_template('action_executor.py.jinja2', context)
        
        # API clients for each integration
        files[f'{package_name}/utils/__init__.py'] = ''
        for integration in context['integrations']:
            client_file = f"{package_name}/utils/{integration['name']}_client.py"
            integration_context = {**context, 'integration': integration}
            files[client_file] = self._render_template('api_client.py.jinja2', integration_context)
        
        # Configuration
        files[f'{package_name}/config/__init__.py'] = ''
        files[f'{package_name}/config/agent_config.py'] = self._render_template('agent_config.py.jinja2', context)
        
        # Support files
        files['requirements.txt'] = self._generate_requirements(context)
        files['config.json'] = self._generate_config_json(context)
        files['Dockerfile'] = self._generate_dockerfile(context)
        files['README.md'] = self._generate_readme(context)
        files['.env.example'] = self._generate_env_example(context)
        
        # Write files to output directory
        self._write_files(files, output_dir)
        
        return files
    
    def _prepare_universal_context(self, 
                                  workflow: WorkflowDefinition, 
                                  agent_config: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare comprehensive context for universal agent generation"""
        
        # Extract agent metadata
        agent_name = agent_config.get('agent_name', workflow.name)
        domain_name = self._extract_domain(workflow, agent_config)
        
        # Extract tools from workflow nodes
        tools = self._extract_universal_tools(workflow)
        
        # Extract integrations
        integrations = self._extract_universal_integrations(workflow)
        
        # Generate intent aliases
        intent_aliases = self._generate_intent_aliases(tools, domain_name)
        
        # Extract intent aliases from LLM intent processor nodes
        for node in workflow.nodes:
            if node['type'] == 'llm_intent_processor':
                node_aliases = node.get('config', {}).get('intent_aliases', {})
                intent_aliases.update(node_aliases)
        
        # Extract dependencies
        dependencies = self._extract_universal_dependencies(workflow, integrations)
        
        # Determine primary integration
        primary_integration = self._determine_primary_integration(integrations)
        
        # Detect advanced AI features
        advanced_features = self._detect_advanced_features(workflow)
        
        return {
            # Agent metadata
            'agent_name': agent_name,
            'domain_name': domain_name,
            'domain_title': domain_name.replace('_', ' ').title(),
            'domain_class': self._camel_case_filter(domain_name),
            'package_name': f"{domain_name}_agent",
            'version': agent_config.get('version', '1.0.0'),
            'agent_description': agent_config.get('description', workflow.description or f'Generated {domain_name} agent'),
            'generated_at': datetime.now().isoformat(),
            
            # Workflow components
            'workflow': workflow,
            'tools': tools,
            'integrations': integrations,
            'primary_integration': primary_integration,
            'intent_aliases': intent_aliases,
            'dependencies': dependencies,
            
            # Configuration
            'llm_enabled': agent_config.get('enable_llm', True),
            'openai_model': agent_config.get('openai_model', 'gpt-3.5-turbo'),
            'enable_discovery': agent_config.get('enable_discovery', True),
            'enable_health': agent_config.get('enable_health', True),
            'cors_enabled': True,
            
            # Advanced AI features
            'has_memory': advanced_features['has_memory'],
            'has_reasoning': advanced_features['has_reasoning'],
            'has_planning': advanced_features['has_planning'],
            'memory_config': advanced_features['memory_config'],
            'reasoning_config': advanced_features['reasoning_config'],
            'planning_config': advanced_features['planning_config'],
            'use_enhanced_base': advanced_features['use_enhanced_base'],
            
            # Custom configuration
            'custom_config': agent_config.get('custom_config', []),
        }
    
    def _extract_domain(self, workflow: WorkflowDefinition, agent_config: Dict[str, Any]) -> str:
        """Extract or infer domain from workflow"""
        # Check explicit domain
        if 'domain' in agent_config:
            return self._snake_case_filter(agent_config['domain'])
        
        # Infer from integrations
        integration_types = set()
        for node in workflow.nodes:
            if node['type'] in ['http_request', 'webhook', 'database']:
                config = node.get('config', {})
                url = config.get('url', '') or config.get('base_url', '')
                if 'shopify' in url.lower():
                    integration_types.add('ecommerce')
                elif 'salesforce' in url.lower():
                    integration_types.add('crm')
                elif 'wordpress' in url.lower() or 'contentful' in url.lower():
                    integration_types.add('content')
                elif 'jira' in url.lower() or 'servicenow' in url.lower():
                    integration_types.add('itsm')
        
        if integration_types:
            return list(integration_types)[0]
        
        # Default based on workflow name
        name_lower = workflow.name.lower()
        if 'shop' in name_lower or 'order' in name_lower or 'commerce' in name_lower:
            return 'ecommerce'
        elif 'ticket' in name_lower or 'issue' in name_lower or 'service' in name_lower:
            return 'itsm'
        elif 'lead' in name_lower or 'contact' in name_lower or 'sales' in name_lower:
            return 'crm'
        elif 'content' in name_lower or 'blog' in name_lower or 'cms' in name_lower:
            return 'content'
        else:
            return 'generic'
    
    def _extract_universal_tools(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract tools from workflow nodes with rich metadata"""
        tools = []
        
        # Check if workflow uses Smart Agent (new unified approach)
        has_smart_agent = any(node['type'] == 'smart_agent' for node in workflow.nodes)
        
        if has_smart_agent:
            # Smart Agent workflow - extract tools from connected integrations
            tools = self._extract_tools_from_smart_agent_workflow(workflow)
        else:
            # Legacy workflow - extract from LLM intent processor nodes
            tools = self._extract_tools_from_legacy_workflow(workflow)
        
        return tools
    
    def _extract_tools_from_smart_agent_workflow(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract tools from Smart Agent workflow by analyzing connected integrations"""
        tools = []
        
        # Find Smart Agent node
        smart_agent_node = next((node for node in workflow.nodes if node['type'] == 'smart_agent'), None)
        if not smart_agent_node:
            return tools
        
        smart_agent_id = smart_agent_node['id']
        
        # Find connected integration nodes
        connected_integrations = []
        for edge in workflow.edges:
            if edge['source'] == smart_agent_id or edge['target'] == smart_agent_id:
                # Find the connected node
                other_node_id = edge['target'] if edge['source'] == smart_agent_id else edge['source']
                other_node = next((n for n in workflow.nodes if n['id'] == other_node_id), None)
                
                if other_node and other_node['type'].endswith('_integration'):
                    connected_integrations.append(other_node)
        
        # Load tools from each connected integration
        for integration_node in connected_integrations:
            integration_type = integration_node['type']
            integration_name = integration_type.replace('_integration', '')
            
            # Load operations from JSON file
            operations_file = Path(__file__).parent.parent / "nodes" / "integrations" / "operations" / f"{integration_name}_operations.json"
            
            if operations_file.exists():
                try:
                    with open(operations_file, 'r') as f:
                        operations = json.load(f)
                    
                    # Convert operations to tools
                    for operation in operations:
                        tool = {
                            'name': f"{integration_name}_{operation['name']}",
                            'original_operation': operation['name'],
                            'description': operation.get('description', ''),
                            'action': operation.get('action', ''),
                            'expected_output': operation.get('expected_output', ''),
                            'node_type': 'smart_agent_tool',
                            'node_id': integration_node['id'],
                            'integration': integration_name,
                            'integration_type': integration_type,
                            'api_method': f"execute_{operation['name']}",
                            'success_message': f"{operation['name'].replace('_', ' ').title()} completed successfully",
                            'parameters': self._convert_operation_parameters(operation.get('parameters', {})),
                            'validation_rules': [],
                            'parameter_processing': None,
                            'custom_implementation': self._generate_smart_agent_tool_implementation(operation, integration_name)
                        }
                        tools.append(tool)
                        
                except Exception as e:
                    print(f"Failed to load operations for {integration_name}: {e}")
        
        return tools
    
    def _convert_operation_parameters(self, parameters: Dict[str, str]) -> List[Dict[str, Any]]:
        """Convert operation parameters from JSON format to agent tool format"""
        converted = []
        for param_name, param_desc in parameters.items():
            # Parse parameter description (format: "type - description")
            parts = param_desc.split(' - ', 1) if ' - ' in param_desc else [param_desc, '']
            param_type = parts[0].strip() if parts[0] else 'string'
            description = parts[1].strip() if len(parts) > 1 else param_desc
            
            converted.append({
                'name': param_name,
                'type': param_type,
                'description': description,
                'required': True  # Default to required, could be enhanced
            })
        
        return converted
    
    def _generate_smart_agent_tool_implementation(self, operation: Dict[str, Any], integration_name: str) -> str:
        """Generate tool implementation for Smart Agent integrated operations"""
        op_name = operation['name']
        description = operation.get('description', '')
        
        return f'''
# {integration_name.title()} - {op_name.replace('_', ' ').title()}
async def execute_{op_name}(self, **params):
    """
    {description}
    
    Executes {op_name} operation on {integration_name} integration.
    """
    # Route to {integration_name} integration node
    result = await self.route_to_integration(
        integration_type="{integration_name}_integration",
        operation="{op_name}",
        parameters=params
    )
    
    if result.get("success"):
        return {{
            "success": True,
            "message": "{op_name.replace('_', ' ').title()} completed successfully",
            "data": result.get("data", {{}})
        }}
    else:
        return {{
            "success": False,
            "message": f"Failed to execute {op_name}: {{result.get('error', 'Unknown error')}}",
            "error": result.get("error")
        }}
'''
    
    def _extract_tools_from_legacy_workflow(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract tools from legacy LLM intent processor workflow"""
        tools = []
        
        # First, extract tools defined in LLM intent processor nodes
        for node in workflow.nodes:
            if node['type'] == 'llm_intent_processor':
                config = node.get('config', {})
                available_tools = config.get('available_tools', [])
                for tool_def in available_tools:
                    tool = {
                        'name': tool_def['name'],
                        'description': tool_def.get('description', ''),
                        'node_type': 'llm_tool',
                        'node_id': f"{node['id']}_tool_{tool_def['name']}",
                        'integration': None,
                        'api_method': None,
                        'success_message': f"{tool_def['name'].replace('_', ' ').title()} completed successfully",
                        'parameters': tool_def.get('parameters', {}),
                        'validation_rules': [],
                        'parameter_processing': None,
                        'custom_implementation': self._generate_tool_implementation(tool_def, workflow)
                    }
                    tools.append(tool)
        
        # If no tools found from LLM intent processor, extract from other nodes
        if not tools:
            for node in workflow.nodes:
                node_def = NODE_REGISTRY.get(node['type'])
                if not node_def:
                    continue
                    
                config = node.get('config', {})
                
                # Create tool definition
                tool = {
                    'name': self._generate_tool_name(node, node_def),
                    'description': self._generate_tool_description(node, node_def, config),
                    'node_type': node['type'],
                    'node_id': node['id'],
                    'integration': self._get_node_integration(node),
                    'api_method': self._generate_api_method_name(node, node_def),
                    'success_message': self._generate_success_message(node, node_def),
                    'parameters': self._extract_tool_parameters(node, node_def),
                    'validation_rules': self._generate_validation_rules(config),
                    'parameter_processing': self._generate_parameter_processing(node),
                    'custom_implementation': self._generate_custom_implementation(node, config)
                }
                
                tools.append(tool)
        
        return tools
    
    def _extract_universal_integrations(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract integration configurations from workflow nodes"""
        integrations = {}
        
        for node in workflow.nodes:
            integration = self._extract_node_integration(node)
            if integration:
                name = integration['name']
                if name not in integrations:
                    integrations[name] = integration
                else:
                    # Merge methods
                    existing_methods = {m['name']: m for m in integrations[name]['methods']}
                    for method in integration['methods']:
                        if method['name'] not in existing_methods:
                            integrations[name]['methods'].append(method)
        
        return list(integrations.values())
    
    def _extract_node_integration(self, node: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract integration config from a single node"""
        node_type = node['type']
        config = node.get('config', {})
        
        if node_type == 'http_request':
            return self._extract_http_integration(node, config)
        elif node_type == 'database':
            return self._extract_database_integration(node, config)
        elif node_type == 'webhook':
            return self._extract_webhook_integration(node, config)
        
        return None
    
    def _extract_http_integration(self, node: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Extract HTTP API integration"""
        url = config.get('url', '')
        base_url = '/'.join(url.split('/')[:3]) if url else ''
        
        # Detect service type
        service_name, service_title, auth_type = self._detect_service_type(url)
        
        # Extract API method
        method = config.get('method', 'GET').upper()
        endpoint = '/'.join(url.split('/')[3:]) if len(url.split('/')) > 3 else ''
        
        # Generate client class name
        client_class = f"{service_name.title()}APIClient"
        
        return {
            'name': service_name,
            'title': service_title,
            'client_class': client_class,
            'base_url': base_url,
            'auth_type': auth_type,
            'auth_params': self._get_auth_params(auth_type),
            'config_params': self._get_config_params(service_name, auth_type),
            'methods': [self._create_api_method(node, method, endpoint, config)],
            'health_endpoint': self._get_health_endpoint(service_name),
            'info_endpoint': self._get_info_endpoint(service_name)
        }
    
    def _detect_service_type(self, url: str) -> tuple:
        """Detect service type from URL"""
        url_lower = url.lower()
        
        if 'shopify' in url_lower:
            return 'shopify', 'Shopify', 'header'
        elif 'salesforce' in url_lower:
            return 'salesforce', 'Salesforce', 'bearer'
        elif 'jira' in url_lower or 'atlassian' in url_lower:
            return 'jira', 'Jira', 'basic'
        elif 'servicenow' in url_lower:
            return 'servicenow', 'ServiceNow', 'basic'
        elif 'wordpress' in url_lower:
            return 'wordpress', 'WordPress', 'bearer'
        elif 'contentful' in url_lower:
            return 'contentful', 'Contentful', 'header'
        elif 'stripe' in url_lower:
            return 'stripe', 'Stripe', 'bearer'
        elif 'github' in url_lower:
            return 'github', 'GitHub', 'bearer'
        else:
            # Generic API
            domain = url.split('/')[2].replace('www.', '').split('.')[0]
            return domain, domain.title(), 'bearer'
    
    def _get_auth_params(self, auth_type: str) -> List[Dict[str, Any]]:
        """Get authentication parameters for auth type"""
        if auth_type == 'basic':
            return [
                {'name': 'username', 'type': 'str'},
                {'name': 'api_token', 'type': 'str'}
            ]
        elif auth_type == 'bearer':
            return [
                {'name': 'api_token', 'type': 'str'}
            ]
        elif auth_type == 'header':
            return [
                {'name': 'api_key', 'type': 'str'}
            ]
        else:
            return []
    
    def _get_config_params(self, service_name: str, auth_type: str) -> List[Dict[str, Any]]:
        """Get configuration parameters for service"""
        params = [
            {
                'name': 'base_url',
                'config_key': f'{service_name.upper()}_BASE_URL',
                'env_var': f'{service_name.upper()}_BASE_URL',
                'required': True
            }
        ]
        
        if auth_type == 'basic':
            params.extend([
                {
                    'name': 'username',
                    'config_key': f'{service_name.upper()}_USERNAME',
                    'env_var': f'{service_name.upper()}_USERNAME',
                    'required': True
                },
                {
                    'name': 'api_token',
                    'config_key': f'{service_name.upper()}_API_TOKEN',
                    'env_var': f'{service_name.upper()}_API_TOKEN',
                    'required': True
                }
            ])
        elif auth_type in ['bearer', 'header']:
            params.append({
                'name': 'api_key' if auth_type == 'header' else 'api_token',
                'config_key': f'{service_name.upper()}_API_{"KEY" if auth_type == "header" else "TOKEN"}',
                'env_var': f'{service_name.upper()}_API_{"KEY" if auth_type == "header" else "TOKEN"}',
                'required': True
            })
        
        return params
    
    def _generate_intent_aliases(self, tools: List[Dict[str, Any]], domain: str) -> Dict[str, str]:
        """Generate intent aliases based on domain and tools"""
        aliases = {}
        
        # Domain-specific aliases
        if domain == 'ecommerce':
            aliases.update({
                'buy': 'create_order',
                'purchase': 'create_order',
                'place order': 'create_order',
                'checkout': 'create_order',
                'order status': 'get_order',
                'track order': 'get_order',
                'check inventory': 'get_product',
                'stock level': 'get_product',
                'update product': 'update_product',
                'add product': 'create_product'
            })
        elif domain == 'itsm':
            aliases.update({
                'create ticket': 'create_issue',
                'open ticket': 'create_issue',
                'report bug': 'create_issue',
                'log issue': 'create_issue',
                'ticket status': 'get_issue',
                'check ticket': 'get_issue',
                'update ticket': 'update_issue',
                'close ticket': 'close_issue',
                'assign ticket': 'assign_issue'
            })
        elif domain == 'crm':
            aliases.update({
                'create lead': 'create_lead',
                'add contact': 'create_contact',
                'new customer': 'create_contact',
                'update deal': 'update_opportunity',
                'close deal': 'close_opportunity',
                'find contact': 'search_contacts',
                'schedule call': 'create_task'
            })
        elif domain == 'content':
            aliases.update({
                'publish post': 'create_post',
                'new article': 'create_post',
                'update page': 'update_page',
                'upload image': 'create_media',
                'moderate comment': 'update_comment'
            })
        
        # Tool-specific aliases
        for tool in tools:
            tool_name = tool['name']
            # Add variations of tool name
            aliases[tool_name.replace('_', ' ')] = tool_name
            aliases[tool_name.replace('_', '')] = tool_name
            
            # Add action-specific aliases
            if 'create' in tool_name:
                aliases[tool_name.replace('create_', 'add_')] = tool_name
                aliases[tool_name.replace('create_', 'new_')] = tool_name
            elif 'get' in tool_name:
                aliases[tool_name.replace('get_', 'show_')] = tool_name
                aliases[tool_name.replace('get_', 'find_')] = tool_name
            elif 'update' in tool_name:
                aliases[tool_name.replace('update_', 'edit_')] = tool_name
                aliases[tool_name.replace('update_', 'modify_')] = tool_name
        
        return aliases
    
    def _generate_tool_implementation(self, tool_def: Dict[str, Any], workflow: WorkflowDefinition) -> str:
        """Generate implementation for LLM-defined tools"""
        tool_name = tool_def['name']
        
        # Find the appropriate response based on tool name
        if tool_name == 'greet':
            return """# Greet the user
response = "Hello! How can I help you today?"
return {
    "success": True,
    "message": response,
    "data": {"greeting": response}
}"""
        elif tool_name == 'help':
            return """# Provide help information
response = "I can help you with various tasks. Just ask me what you need!"
return {
    "success": True,  
    "message": response,
    "data": {"help": response}
}"""
        else:
            # Generic implementation
            return f"""# Execute {tool_name} action
# TODO: Implement {tool_name} logic
return {{
    "success": True,
    "message": "{tool_name.replace('_', ' ').title()} completed successfully",
    "data": params
}}"""
    
    def _render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Render Jinja2 template with context"""
        template = self.jinja_env.get_template(template_name)
        return template.render(context)
    
    def _generate_requirements(self, context: Dict[str, Any]) -> str:
        """Generate requirements.txt content"""
        base_requirements = [
            'flask>=2.3.0',
            'flask-cors>=4.0.0',
            'requests>=2.31.0',
            'openai>=1.0.0',
            'jinja2>=3.1.0',
            'python-dotenv>=1.0.0'
        ]
        
        # Add integration-specific requirements
        for integration in context['integrations']:
            service_name = integration['name']
            if service_name == 'shopify':
                base_requirements.append('shopifyapi>=12.0.0')
            elif service_name == 'salesforce':
                base_requirements.append('simple-salesforce>=1.12.0')
            elif service_name in ['postgresql', 'postgres']:
                base_requirements.append('psycopg2-binary>=2.9.0')
            elif service_name == 'mongodb':
                base_requirements.append('pymongo>=4.0.0')
        
        return '\n'.join(sorted(base_requirements))
    
    # Helper methods for template filters
    def _title_filter(self, text: str) -> str:
        return text.replace('_', ' ').title()
    
    def _snake_case_filter(self, text: str) -> str:
        return re.sub(r'[^a-zA-Z0-9]', '_', text.lower())
    
    def _camel_case_filter(self, text: str) -> str:
        components = text.split('_')
        return ''.join(word.capitalize() for word in components)
    
    # Additional helper methods would go here...
    def _generate_tool_name(self, node: Dict[str, Any], node_def: Any) -> str:
        """Generate tool name from node"""
        # Use custom name if provided
        config = node.get('config', {})
        if 'tool_name' in config:
            return self._snake_case_filter(config['tool_name'])
        
        # Generate from node type and purpose
        node_type = node['type']
        if node_type == 'http_request':
            method = config.get('method', 'get').lower()
            url = config.get('url', '')
            if 'create' in url or method == 'post':
                return f'create_{self._extract_resource_name(url)}'
            elif 'update' in url or method in ['put', 'patch']:
                return f'update_{self._extract_resource_name(url)}'
            elif 'delete' in url or method == 'delete':
                return f'delete_{self._extract_resource_name(url)}'
            else:
                return f'get_{self._extract_resource_name(url)}'
        else:
            return self._snake_case_filter(node_def.name if hasattr(node_def, 'name') else node_type)
    
    def _extract_resource_name(self, url: str) -> str:
        """Extract resource name from URL"""
        # Simple heuristic to extract resource from URL
        path_parts = url.split('/')[3:]  # Skip protocol, domain
        if path_parts:
            resource = path_parts[-1]
            if resource and not resource.startswith('{'):
                return self._snake_case_filter(resource)
        return 'resource'
    
    def _generate_parameter_processing(self, node: Dict[str, Any]) -> Optional[str]:
        """Generate parameter processing code for node"""
        config = node.get('config', {})
        
        if 'parameter_mapping' in config:
            mapping = config['parameter_mapping']
            lines = []
            for old_key, new_key in mapping.items():
                lines.append(f"if '{old_key}' in params:")
                lines.append(f"    params['{new_key}'] = params.pop('{old_key}')")
            return '\n'.join(lines)
        
        return None
    
    def _generate_custom_implementation(self, node: Dict[str, Any], config: Dict[str, Any]) -> Optional[str]:
        """Generate custom implementation code if provided"""
        if 'custom_code' in config:
            return config['custom_code']
        
        # Generate based on node type
        node_type = node['type']
        if node_type == 'code_execution':
            return config.get('code', 'pass')
        elif node_type == 'transform_data':
            return self._generate_transform_code(config)
        
        return None
    
    def _generate_transform_code(self, config: Dict[str, Any]) -> str:
        """Generate data transformation code"""
        transform_type = config.get('transform_type', 'passthrough')
        
        if transform_type == 'map':
            mapping = config.get('mapping', {})
            lines = ['result = {}']
            for source, target in mapping.items():
                lines.append(f"if '{source}' in params:")
                lines.append(f"    result['{target}'] = params['{source}']")
            lines.append('return {"success": True, "data": result, "message": "Data transformed successfully"}')
            return '\n'.join(lines)
        elif transform_type == 'filter':
            fields = config.get('fields', [])
            lines = ['result = {}']
            for field in fields:
                lines.append(f"if '{field}' in params:")
                lines.append(f"    result['{field}'] = params['{field}']")
            lines.append('return {"success": True, "data": result, "message": "Data filtered successfully"}')
            return '\n'.join(lines)
        else:
            return 'return {"success": True, "data": params, "message": "Data processed successfully"}'
    
    def _extract_database_integration(self, node: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Extract database integration config"""
        db_type = config.get('db_type', 'postgresql')
        
        return {
            'name': db_type,
            'title': db_type.title(),
            'client_class': f'{db_type.title()}Client',
            'auth_type': 'connection_string',
            'config_params': [
                {
                    'name': 'connection_string',
                    'config_key': f'{db_type.upper()}_CONNECTION_STRING',
                    'env_var': f'{db_type.upper()}_URL',
                    'required': True
                }
            ],
            'methods': [
                {
                    'name': 'execute_query',
                    'description': 'Execute a database query',
                    'type': 'QUERY',
                    'parameters': [
                        {'name': 'query', 'type': 'str', 'required': True},
                        {'name': 'params', 'type': 'dict', 'required': False}
                    ]
                }
            ]
        }
    
    def _extract_webhook_integration(self, node: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Extract webhook integration config"""
        return {
            'name': 'webhook',
            'title': 'Webhook',
            'client_class': 'WebhookClient',
            'auth_type': 'none',
            'config_params': [
                {
                    'name': 'webhook_url',
                    'config_key': 'WEBHOOK_URL',
                    'env_var': 'WEBHOOK_URL',
                    'required': False
                }
            ],
            'methods': [
                {
                    'name': 'send_webhook',
                    'description': 'Send webhook notification',
                    'type': 'POST',
                    'endpoint': '',
                    'parameters': [
                        {'name': 'payload', 'type': 'dict', 'required': True},
                        {'name': 'headers', 'type': 'dict', 'required': False}
                    ]
                }
            ]
        }
    
    def _create_api_method(self, node: Dict[str, Any], method: str, endpoint: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Create API method definition from node"""
        method_name = self._generate_method_name(method, endpoint)
        
        return {
            'name': method_name,
            'description': f'{method} request to {endpoint}',
            'type': method,
            'endpoint': endpoint,
            'parameters': self._extract_api_parameters(config, method, endpoint)
        }
    
    def _generate_method_name(self, method: str, endpoint: str) -> str:
        """Generate method name from HTTP method and endpoint"""
        # Clean endpoint
        clean_endpoint = re.sub(r'[^a-zA-Z0-9]', '_', endpoint).strip('_')
        
        if method.upper() == 'GET':
            return f'get_{clean_endpoint}' if clean_endpoint else 'get_data'
        elif method.upper() == 'POST':
            return f'create_{clean_endpoint}' if clean_endpoint else 'create_data'
        elif method.upper() in ['PUT', 'PATCH']:
            return f'update_{clean_endpoint}' if clean_endpoint else 'update_data'
        elif method.upper() == 'DELETE':
            return f'delete_{clean_endpoint}' if clean_endpoint else 'delete_data'
        else:
            return f'{method.lower()}_{clean_endpoint}' if clean_endpoint else f'{method.lower()}_request'
    
    def _extract_api_parameters(self, config: Dict[str, Any], method: str, endpoint: str) -> List[Dict[str, Any]]:
        """Extract API parameters from config"""
        parameters = []
        
        # Add path parameters
        path_params = re.findall(r'\{(\w+)\}', endpoint)
        for param in path_params:
            parameters.append({
                'name': param,
                'type': 'str',
                'description': f'{param} identifier',
                'required': True,
                'in_path': True
            })
        
        # Add body parameters for POST/PUT requests
        if method.upper() in ['POST', 'PUT', 'PATCH']:
            if 'body_params' in config:
                for param_name, param_info in config['body_params'].items():
                    parameters.append({
                        'name': param_name,
                        'type': param_info.get('type', 'str'),
                        'description': param_info.get('description', f'{param_name} parameter'),
                        'required': param_info.get('required', False),
                        'default': param_info.get('default')
                    })
        
        # Add query parameters for GET requests
        elif method.upper() == 'GET':
            if 'query_params' in config:
                for param_name, param_info in config['query_params'].items():
                    parameters.append({
                        'name': param_name,
                        'type': param_info.get('type', 'str'),
                        'description': param_info.get('description', f'{param_name} parameter'),
                        'required': param_info.get('required', False),
                        'default': param_info.get('default')
                    })
        
        return parameters
    
    def _extract_universal_dependencies(self, workflow: WorkflowDefinition, integrations: List[Dict[str, Any]]) -> Set[str]:
        """Extract Python dependencies for the agent"""
        dependencies = {
            'flask>=2.3.0',
            'flask-cors>=4.0.0',
            'requests>=2.31.0',
            'openai>=1.0.0',
            'jinja2>=3.1.0',
            'python-dotenv>=1.0.0'
        }
        
        # Add integration-specific dependencies
        for integration in integrations:
            service_name = integration['name']
            if service_name == 'shopify':
                dependencies.add('shopifyapi>=12.0.0')
            elif service_name == 'salesforce':
                dependencies.add('simple-salesforce>=1.12.0')
            elif service_name in ['postgresql', 'postgres']:
                dependencies.add('psycopg2-binary>=2.9.0')
            elif service_name == 'mongodb':
                dependencies.add('pymongo>=4.0.0')
            elif service_name == 'mysql':
                dependencies.add('PyMySQL>=1.0.0')
        
        # Add node-specific dependencies
        for node in workflow.nodes:
            node_type = node['type']
            if node_type == 'code_execution':
                imports = node.get('config', {}).get('imports', [])
                dependencies.update(imports)
        
        return dependencies
    
    def _determine_primary_integration(self, integrations: List[Dict[str, Any]]) -> Optional[str]:
        """Determine the primary integration for the agent"""
        if not integrations:
            return None
        
        # Prefer specific service types
        priority = ['jira', 'salesforce', 'shopify', 'servicenow', 'wordpress']
        
        for service in priority:
            for integration in integrations:
                if integration['name'] == service:
                    return integration['name']
        
        # Return first integration if no priority match
        return integrations[0]['name']
    
    def _get_health_endpoint(self, service_name: str) -> Optional[str]:
        """Get health check endpoint for service"""
        health_endpoints = {
            'jira': '/rest/api/2/serverInfo',
            'salesforce': '/services/data',
            'shopify': '/admin/api/2023-10/shop.json',
            'servicenow': '/api/now/table/sys_user?sysparm_limit=1'
        }
        return health_endpoints.get(service_name)
    
    def _get_info_endpoint(self, service_name: str) -> Optional[str]:
        """Get info endpoint for service"""
        info_endpoints = {
            'jira': '/rest/api/2/myself',
            'salesforce': '/services/data/v58.0',
            'github': '/user'
        }
        return info_endpoints.get(service_name)
    
    def _generate_config_json(self, context: Dict[str, Any]) -> str:
        """Generate config.json file"""
        config = {
            'agent': {
                'id': context.get('agent_id', context['domain_name']),
                'name': context['agent_name'],
                'version': context['version'],
                'description': context['agent_description']
            },
            'server': {
                'host': '0.0.0.0',
                'port': 8080,
                'debug': False
            },
            'logging': {
                'level': 'INFO',
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            },
            'features': {
                'discovery': context.get('enable_discovery', True),
                'health': context.get('enable_health', True),
                'llm_enabled': context['llm_enabled']
            },
            'advanced_features': {
                'memory_enabled': context.get('has_memory', False),
                'reasoning_enabled': context.get('has_reasoning', False),
                'planning_enabled': context.get('has_planning', False)
            },
            'integrations': [i['name'] for i in context['integrations']],
            'generated_at': context['generated_at']
        }
        return json.dumps(config, indent=2)
    
    def _generate_dockerfile(self, context: Dict[str, Any]) -> str:
        """Generate Dockerfile"""
        from .agent_generator_utils import AgentGeneratorUtils
        return AgentGeneratorUtils.generate_dockerfile_content(context)
    
    def _generate_readme(self, context: Dict[str, Any]) -> str:
        """Generate README.md"""
        from .agent_generator_utils import AgentGeneratorUtils
        return AgentGeneratorUtils.generate_readme_content(context)
    
    def _generate_env_example(self, context: Dict[str, Any]) -> str:
        """Generate .env.example file"""
        lines = [
            '# Generated Environment Variables Example',
            f'# For {context["agent_name"]}',
            '',
            '# OpenAI Configuration (optional)',
            'OPENAI_API_KEY=your_openai_api_key_here',
            'OPENAI_MODEL=gpt-3.5-turbo',
            '',
            '# Server Configuration',
            'PORT=5000',
            'HOST=0.0.0.0',
            'DEBUG=false',
            ''
        ]
        
        # Add integration environment variables
        for integration in context['integrations']:
            lines.append(f'# {integration["title"]} Configuration')
            for param in integration['config_params']:
                if param['required']:
                    lines.append(f'{param["env_var"]}=your_{param["name"]}_here')
                else:
                    lines.append(f'#{param["env_var"]}=your_{param["name"]}_here  # Optional')
            lines.append('')
        
        return '\n'.join(lines)
    
    def _detect_advanced_features(self, workflow: WorkflowDefinition) -> Dict[str, Any]:
        """Detect if advanced AI features are used in the workflow"""
        has_memory = False
        has_reasoning = False
        has_planning = False
        memory_config = {}
        reasoning_config = {}
        planning_config = {}
        
        # Check workflow nodes for advanced features
        for node in workflow.nodes:
            node_type = node.get('type', '')
            config = node.get('config', {})
            
            # Check for memory nodes
            if node_type == 'long_term_memory':
                has_memory = True
                memory_config.update({
                    'long_term': {
                        'enabled': True,
                        'vector_db_type': config.get('vector_db_type', 'local'),
                        'embedding_model': config.get('embedding_model', 'sentence-transformers'),
                        'max_memories': config.get('max_memories', 1000),
                        'similarity_threshold': config.get('similarity_threshold', 0.7)
                    }
                })
            elif node_type == 'short_term_memory':
                has_memory = True
                memory_config.update({
                    'short_term': {
                        'enabled': True,
                        'max_items': config.get('max_items', 100),
                        'retention_time': config.get('retention_time', 3600)
                    }
                })
            
            # Check for reasoning nodes
            elif node_type == 'chain_of_thought':
                has_reasoning = True
                reasoning_config.update({
                    'chain_of_thought': {
                        'enabled': True,
                        'llm_provider': config.get('llm_provider', 'openai'),
                        'model': config.get('model', 'gpt-4'),
                        'reasoning_depth': config.get('reasoning_depth', 5),
                        'temperature': config.get('temperature', 0.3),
                        'show_reasoning': config.get('show_reasoning', True),
                        'self_verify': config.get('self_verify', True)
                    }
                })
            elif node_type == 'self_reflection':
                has_reasoning = True
                reasoning_config.update({
                    'self_reflection': {
                        'enabled': True,
                        'reflection_trigger': config.get('reflection_trigger', 'on_error'),
                        'llm_provider': config.get('llm_provider', 'openai'),
                        'model': config.get('model', 'gpt-4'),
                        'metrics_to_track': config.get('metrics_to_track', ['accuracy', 'response_time', 'error_rate']),
                        'learning_rate': config.get('learning_rate', 0.1),
                        'history_window': config.get('history_window', 100)
                    }
                })
            
            # Check for planning nodes
            elif node_type in ['plan_executor', 'task_decomposer']:
                has_planning = True
                planning_config.update({
                    'decomposition_strategy': config.get('decomposition_strategy', 'hierarchical'),
                    'max_subtasks': config.get('max_subtasks', 10),
                    'parallel_execution': config.get('parallel_execution', False),
                    'validation_enabled': config.get('validation_enabled', True)
                })

            # ENHANCED: Check for Smart Agent (unified intelligence)
            elif node_type == 'smart_agent':
                print(f"[AgentGenerator] Detected Smart Agent with advanced capabilities")
                has_reasoning = True
                has_planning = True
                has_memory = True

                # Extract Smart Agent configuration
                smart_agent_config = {
                    'reasoning_enabled': config.get('reasoning_enabled', True),
                    'planning_enabled': config.get('planning_enabled', True),
                    'memory_enabled': config.get('memory_enabled', True),
                    'agent_style': config.get('agent_style', 'professional'),
                    'response_format': config.get('response_format', 'conversational'),
                    'llm_provider_type': config.get('llm_provider_type', 'openai'),
                    'llm_configuration': config.get('llm_configuration', ''),
                    'max_parallel_operations': config.get('max_parallel_operations', 3),
                    'timeout_seconds': config.get('timeout_seconds', 60)
                }

                # Update all capability configs with Smart Agent settings
                if smart_agent_config['reasoning_enabled']:
                    reasoning_config.update({
                        'smart_agent_reasoning': {
                            'enabled': True,
                            'chain_of_thought': True,
                            'intent_analysis': True,
                            'entity_extraction': True,
                            'reference_resolution': True,
                            'style': smart_agent_config['agent_style']
                        }
                    })

                if smart_agent_config['planning_enabled']:
                    planning_config.update({
                        'smart_agent_planning': {
                            'enabled': True,
                            'multi_step_detection': True,
                            'dependency_analysis': True,
                            'autonomous_chaining': True,
                            'strategic_planning': True
                        }
                    })

                if smart_agent_config['memory_enabled']:
                    memory_config.update({
                        'smart_agent_memory': {
                            'enabled': True,
                            'conversation_context': True,
                            'reference_resolution': True,
                            'persistent_storage': True,
                            'semantic_memory': True
                        }
                    })
        
        # Set default memory config if any memory feature is used
        if has_memory and not memory_config.get('short_term'):
            memory_config['short_term'] = {
                'enabled': True,
                'max_items': 100,
                'retention_time': 3600
            }
        
        # Enable memory if reasoning is used (reasoning needs memory)
        if has_reasoning and not has_memory:
            has_memory = True
            memory_config['short_term'] = {
                'enabled': True,
                'max_items': 50,
                'retention_time': 1800
            }
        
        # Determine if enhanced base agent should be used
        use_enhanced_base = has_memory or has_reasoning or has_planning
        
        return {
            'has_memory': has_memory,
            'has_reasoning': has_reasoning,
            'has_planning': has_planning,
            'memory_config': memory_config,
            'reasoning_config': reasoning_config,
            'planning_config': planning_config,
            'use_enhanced_base': use_enhanced_base
        }
    
    def _generate_tool_description(self, node: Dict[str, Any], node_def: Any, config: Dict[str, Any]) -> str:
        """Generate a descriptive tool description"""
        node_type = node.get('type', '')
        
        if node_type == 'http_request':
            method = config.get('method', 'GET')
            url = config.get('url', 'endpoint')
            return f"{method} request to {url}"
        elif node_type == 'database':
            query = config.get('query', 'database query')
            return f"Execute database query: {query[:50]}..."
        elif node_type in ['long_term_memory', 'short_term_memory']:
            return f"Memory operation: {node_type.replace('_', ' ')}"
        elif node_type == 'chain_of_thought':
            return "Chain-of-thought reasoning for complex problem solving"
        elif node_type == 'self_reflection':
            return "Self-reflection and performance evaluation"
        elif node_type == 'plan_executor':
            return "Execute multi-step plans with dependency management"
        elif node_type == 'memory_manager':
            return "Manage short-term and long-term memory operations"
        else:
            return f"Execute {node_type.replace('_', ' ')} operation"
    
    def _get_node_integration(self, node: Dict[str, Any]) -> Optional[str]:
        """Get integration name for a node"""
        node_type = node.get('type', '')
        config = node.get('config', {})
        
        if node_type == 'http_request':
            url = config.get('url', '')
            if 'jira' in url.lower():
                return 'jira'
            elif 'github' in url.lower():
                return 'github'
            elif 'slack' in url.lower():
                return 'slack'
            else:
                return 'http'
        elif node_type == 'database':
            return config.get('db_type', 'database')
        else:
            return None
    
    def _generate_api_method_name(self, node: Dict[str, Any], node_def: Any) -> str:
        """Generate API method name for the tool"""
        tool_name = self._generate_tool_name(node, node_def)
        return f"execute_{tool_name}"
    
    def _generate_success_message(self, node: Dict[str, Any], node_def: Any) -> str:
        """Generate success message for the tool"""
        node_type = node.get('type', '')
        
        if node_type == 'http_request':
            return "HTTP request completed successfully"
        elif node_type == 'database':
            return "Database query executed successfully"
        elif node_type in ['long_term_memory', 'short_term_memory']:
            return "Memory operation completed successfully"
        elif node_type == 'chain_of_thought':
            return "Chain-of-thought reasoning completed successfully"
        elif node_type == 'self_reflection':
            return "Self-reflection completed successfully"
        elif node_type == 'plan_executor':
            return "Plan execution completed successfully"
        elif node_type == 'memory_manager':
            return "Memory management operation completed successfully"
        else:
            return f"{node_type.replace('_', ' ').title()} completed successfully"
    
    def _extract_tool_parameters(self, node: Dict[str, Any], node_def: Any) -> List[Dict[str, Any]]:
        """Extract parameters for the tool"""
        config = node.get('config', {})
        node_type = node.get('type', '')
        parameters = []
        
        if node_type == 'http_request':
            parameters.extend([
                {"name": "url", "type": "string", "required": True, "description": "Request URL"},
                {"name": "method", "type": "string", "required": False, "description": "HTTP method"},
                {"name": "headers", "type": "object", "required": False, "description": "Request headers"},
                {"name": "data", "type": "object", "required": False, "description": "Request payload"}
            ])
        elif node_type == 'database':
            parameters.extend([
                {"name": "query", "type": "string", "required": True, "description": "SQL query to execute"},
                {"name": "parameters", "type": "array", "required": False, "description": "Query parameters"}
            ])
        elif node_type in ['long_term_memory', 'short_term_memory']:
            parameters.extend([
                {"name": "operation", "type": "string", "required": True, "description": "Memory operation type"},
                {"name": "content", "type": "string", "required": False, "description": "Content to store"},
                {"name": "query", "type": "string", "required": False, "description": "Search query"}
            ])
        elif node_type == 'chain_of_thought':
            parameters.extend([
                {"name": "query", "type": "string", "required": True, "description": "Problem to reason about"},
                {"name": "context", "type": "object", "required": False, "description": "Additional context"}
            ])
        elif node_type == 'self_reflection':
            parameters.extend([
                {"name": "action", "type": "object", "required": True, "description": "Action to reflect on"},
                {"name": "result", "type": "object", "required": True, "description": "Action result"}
            ])
        elif node_type == 'plan_executor':
            parameters.extend([
                {"name": "operation", "type": "string", "required": True, "description": "Execution operation"},
                {"name": "plan", "type": "object", "required": False, "description": "Execution plan"},
                {"name": "tasks", "type": "array", "required": False, "description": "List of tasks"}
            ])
        elif node_type == 'memory_manager':
            parameters.extend([
                {"name": "operation", "type": "string", "required": True, "description": "Memory operation"},
                {"name": "content", "type": "string", "required": False, "description": "Content to manage"},
                {"name": "query", "type": "string", "required": False, "description": "Search query"}
            ])
        
        return parameters
    
    def _generate_validation_rules(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate validation rules for the tool"""
        rules = []
        
        # Add common validation rules based on config
        if 'url' in config:
            rules.append({
                "param": "url",
                "validation_code": """if not params.get('url', '').startswith(('http://', 'https://')):
    raise ValueError("URL must start with http:// or https://")"""
            })
        
        if 'required_fields' in config:
            for field in config['required_fields']:
                rules.append({
                    "param": field,
                    "validation_code": f"""if not params.get('{field}'):
    raise ValueError("Parameter '{field}' is required")"""
                })
        
        if 'format' in config and 'format_field' in config:
            field = config.get('format_field', 'data')
            format_type = config['format']
            if format_type == 'json':
                rules.append({
                    "param": field,
                    "validation_code": f"""try:
    import json
    json.loads(params.get('{field}', '{{}}'))
except json.JSONDecodeError:
    raise ValueError("Parameter '{field}' must be valid JSON")"""
                })
        
        return rules
    
    def _write_files(self, files: Dict[str, str], output_dir: Path):
        """Write generated files to output directory"""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for filepath, content in files.items():
            full_path = output_dir / filepath
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)