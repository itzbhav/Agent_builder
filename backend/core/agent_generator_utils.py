"""
Agent Generator Utilities
=========================
Helper functions for universal agent generation.
"""

from typing import Dict, Any, List, Optional
import re
from pathlib import Path


class AgentGeneratorUtils:
    """Utility methods for agent generation"""
    
    @staticmethod
    def generate_tool_description(node: Dict[str, Any], node_def: Any, config: Dict[str, Any]) -> str:
        """Generate tool description from node"""
        # Use custom description if provided
        if 'description' in config:
            return config['description']
        
        # Generate based on node type
        node_type = node['type']
        if node_type == 'http_request':
            method = config.get('method', 'GET')
            url = config.get('url', '')
            resource = AgentGeneratorUtils._extract_resource_name(url)
            
            if method.upper() == 'POST':
                return f"Create a new {resource}"
            elif method.upper() in ['PUT', 'PATCH']:
                return f"Update an existing {resource}"
            elif method.upper() == 'DELETE':
                return f"Delete a {resource}"
            else:
                return f"Retrieve {resource} information"
        elif node_type == 'database':
            operation = config.get('operation', 'query')
            table = config.get('table', 'data')
            return f"{operation.title()} {table} in database"
        elif node_type == 'webhook':
            return f"Handle webhook event"
        else:
            return f"Execute {node_type.replace('_', ' ')}"
    
    @staticmethod
    def _extract_resource_name(url: str) -> str:
        """Extract resource name from URL"""
        if not url:
            return 'resource'
            
        # Remove query parameters
        url = url.split('?')[0]
        
        # Split path and find likely resource name
        path_parts = [part for part in url.split('/') if part and not part.startswith('{')]
        
        if len(path_parts) >= 4:  # protocol, domain, api, resource
            resource = path_parts[3]
        elif len(path_parts) >= 1:
            resource = path_parts[-1]
        else:
            resource = 'resource'
        
        # Clean up resource name
        resource = re.sub(r'[^a-zA-Z0-9]', '_', resource.lower())
        
        # Handle plural -> singular
        if resource.endswith('s') and len(resource) > 1:
            resource = resource[:-1]
            
        return resource
    
    @staticmethod
    def get_node_integration(node: Dict[str, Any]) -> Optional[str]:
        """Get integration name for node"""
        node_type = node['type']
        config = node.get('config', {})
        
        if node_type == 'http_request':
            url = config.get('url', '')
            service_name, _, _ = AgentGeneratorUtils._detect_service_type(url)
            return service_name
        elif node_type == 'database':
            return config.get('db_type', 'database')
        elif node_type == 'webhook':
            return 'webhook'
        
        return None
    
    @staticmethod
    def _detect_service_type(url: str) -> tuple:
        """Detect service type from URL - matches universal_agent_generator.py"""
        if not url:
            return 'generic', 'Generic API', 'bearer'
            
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
            try:
                domain = url.split('/')[2].replace('www.', '').split('.')[0]
                return domain, domain.title(), 'bearer'
            except:
                return 'generic', 'Generic API', 'bearer'
    
    @staticmethod
    def generate_api_method_name(node: Dict[str, Any], node_def: Any) -> str:
        """Generate API method name for integration client"""
        config = node.get('config', {})
        node_type = node['type']
        
        if node_type == 'http_request':
            method = config.get('method', 'GET').upper()
            url = config.get('url', '')
            resource = AgentGeneratorUtils._extract_resource_name(url)
            
            if method == 'POST':
                return f'create_{resource}'
            elif method in ['PUT', 'PATCH']:
                return f'update_{resource}'
            elif method == 'DELETE':
                return f'delete_{resource}'
            else:
                return f'get_{resource}'
        elif node_type == 'database':
            operation = config.get('operation', 'query')
            return f'execute_{operation}'
        else:
            return f'execute_{node_type}'
    
    @staticmethod
    def generate_success_message(node: Dict[str, Any], node_def: Any) -> str:
        """Generate success message for tool"""
        config = node.get('config', {})
        
        if 'success_message' in config:
            return config['success_message']
        
        tool_name = AgentGeneratorUtils._generate_tool_name_from_node(node, node_def)
        action = tool_name.split('_')[0]
        resource = '_'.join(tool_name.split('_')[1:])
        
        if action == 'create':
            return f"{resource.replace('_', ' ').title()} created successfully"
        elif action == 'update':
            return f"{resource.replace('_', ' ').title()} updated successfully"
        elif action == 'delete':
            return f"{resource.replace('_', ' ').title()} deleted successfully"
        elif action == 'get':
            return f"{resource.replace('_', ' ').title()} retrieved successfully"
        else:
            return f"{tool_name.replace('_', ' ').title()} completed successfully"
    
    @staticmethod
    def _generate_tool_name_from_node(node: Dict[str, Any], node_def: Any) -> str:
        """Generate tool name - matches universal_agent_generator.py"""
        config = node.get('config', {})
        
        if 'tool_name' in config:
            return re.sub(r'[^a-zA-Z0-9]', '_', config['tool_name'].lower())
        
        node_type = node['type']
        if node_type == 'http_request':
            method = config.get('method', 'get').lower()
            url = config.get('url', '')
            resource = AgentGeneratorUtils._extract_resource_name(url)
            
            if 'create' in url or method == 'post':
                return f'create_{resource}'
            elif 'update' in url or method in ['put', 'patch']:
                return f'update_{resource}'
            elif 'delete' in url or method == 'delete':
                return f'delete_{resource}'
            else:
                return f'get_{resource}'
        else:
            name = node_def.name if hasattr(node_def, 'name') else node_type
            return re.sub(r'[^a-zA-Z0-9]', '_', name.lower())
    
    @staticmethod
    def extract_tool_parameters(node: Dict[str, Any], node_def: Any) -> List[Dict[str, Any]]:
        """Extract parameters for tool from node configuration"""
        parameters = []
        config = node.get('config', {})
        
        # Get parameters from node definition schema
        if hasattr(node_def, 'config') and hasattr(node_def.config, 'schema'):
            schema = node_def.config.schema
            if 'properties' in schema:
                for param_name, param_schema in schema['properties'].items():
                    parameters.append({
                        'name': param_name,
                        'type': param_schema.get('type', 'string'),
                        'description': param_schema.get('description', f'{param_name} parameter'),
                        'required': param_name in schema.get('required', []),
                        'default': param_schema.get('default')
                    })
        
        # Add common parameters based on node type
        node_type = node['type']
        if node_type == 'http_request':
            # Add URL path parameters
            url = config.get('url', '')
            path_params = re.findall(r'\{(\w+)\}', url)
            for param in path_params:
                if not any(p['name'] == param for p in parameters):
                    parameters.append({
                        'name': param,
                        'type': 'string',
                        'description': f'{param} identifier',
                        'required': True,
                        'in_path': True
                    })
        
        return parameters
    
    @staticmethod
    def generate_validation_rules(config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate validation rules for parameters"""
        rules = []
        
        # Add validation from config
        if 'validation' in config:
            validation_config = config['validation']
            for param, rules_list in validation_config.items():
                for rule in rules_list:
                    rules.append({
                        'param': param,
                        'validation_code': AgentGeneratorUtils._generate_validation_code(rule)
                    })
        
        return rules
    
    @staticmethod
    def _generate_validation_code(rule: Dict[str, Any]) -> str:
        """Generate Python validation code from rule"""
        rule_type = rule.get('type')
        param_name = rule.get('param', 'value')
        
        if rule_type == 'required':
            return f"if not params.get('{param_name}'):\n    raise ValueError('{param_name} is required')"
        elif rule_type == 'min_length':
            min_len = rule.get('value', 1)
            return f"if len(str(params.get('{param_name}', ''))) < {min_len}:\n    raise ValueError('{param_name} must be at least {min_len} characters')"
        elif rule_type == 'max_length':
            max_len = rule.get('value', 255)
            return f"if len(str(params.get('{param_name}', ''))) > {max_len}:\n    raise ValueError('{param_name} must be no more than {max_len} characters')"
        elif rule_type == 'pattern':
            pattern = rule.get('value', r'.*')
            return f"import re\nif not re.match(r'{pattern}', str(params.get('{param_name}', ''))):\n    raise ValueError('{param_name} format is invalid')"
        else:
            return f"# Validation rule: {rule_type}"
    
    @staticmethod
    def generate_dockerfile_content(context: Dict[str, Any]) -> str:
        """Generate Dockerfile content"""
        return f"""# Generated Dockerfile for {context['agent_name']}
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash agent
USER agent

# Expose port
EXPOSE {context.get('port', 5000)}

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:{context.get('port', 5000)}/health || exit 1

# Start the application
CMD ["python", "agent.py"]"""
    
    @staticmethod
    def generate_readme_content(context: Dict[str, Any]) -> str:
        """Generate README.md content"""
        integrations_list = '\n'.join([f"- {integration['title']}" for integration in context['integrations']])
        capabilities_list = '\n'.join([f"- {tool['name']}: {tool['description']}" for tool in context['tools']])
        
        env_vars = []
        for integration in context['integrations']:
            for param in integration['config_params']:
                env_vars.append(f"{param['env_var']}=your_{param['name']}_here")
        
        return f"""# {context['agent_name']}

{context['agent_description']}

Generated on: {context['generated_at']}

## Features

- **Domain**: {context['domain_title']}
- **Version**: {context['version']}
- **LLM-Powered**: Natural language intent extraction
- **OrgGPT Compatible**: Works as remote agent

## Integrations

{integrations_list}

## Capabilities

{capabilities_list}

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start the agent:
```bash
python agent.py
```

## Configuration

Required environment variables:

```
{chr(10).join(env_vars)}
OPENAI_API_KEY=your_openai_key_here  # Optional, for LLM features
```

## API Endpoints

- `GET /health` - Health check
- `GET /discovery` - Agent capabilities 
- `POST /process` - Process requests
- `GET /capabilities` - List all tools

## Usage

Send requests to `/process` endpoint:

```json
{{
    "message": "create a new order for customer 123"
}}
```

Or use structured format:

```json
{{
    "action": "create_order",
    "parameters": {{
        "customer_id": "123"
    }}
}}
```

## Docker

Build and run with Docker:

```bash
docker build -t {context['agent_name'].lower()} .
docker run -p 5000:5000 --env-file .env {context['agent_name'].lower()}
```

## Development

This agent was generated from a visual workflow using AgentBuilder.
To modify capabilities, update the workflow and regenerate the agent.
"""