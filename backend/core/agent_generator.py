"""
Agent Generator
===============
Converts visual workflows into executable Python agents.
"""

from typing import Dict, Any, List, Optional, Set
import os
import json
from pathlib import Path
from datetime import datetime
import re

from .workflow_runtime import WorkflowDefinition
from nodes.base import NODE_REGISTRY


class AgentGenerator:
    """
    Generates complete agent applications from workflow definitions.
    """
    
    def __init__(self, templates_dir: Optional[Path] = None):
        self.templates_dir = templates_dir or Path(__file__).parent.parent / "templates"
        
    def generate_agent(self, 
                      workflow: WorkflowDefinition,
                      output_dir: Path,
                      agent_config: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """
        Generate a complete agent from a workflow.
        
        Args:
            workflow: The workflow definition
            output_dir: Directory to write agent files
            agent_config: Additional agent configuration
            
        Returns:
            Dict mapping filenames to their content
        """
        agent_config = agent_config or {}
        
        # Prepare generation context
        context = self._prepare_context(workflow, agent_config)
        
        # Generate agent files
        files = {}
        
        # Main agent file
        files['agent.py'] = self._generate_agent_py(context)
        
        # Base agent with workflow logic
        files['agent_core.py'] = self._generate_agent_core(context)
        
        # Requirements file
        files['requirements.txt'] = self._generate_requirements(context)
        
        # Configuration file
        files['config.json'] = self._generate_config(context)
        
        # Dockerfile
        files['Dockerfile'] = self._generate_dockerfile(context)
        
        # Documentation
        files['README.md'] = self._generate_readme(context)
        
        # Write files to output directory
        self._write_files(files, output_dir)
        
        return files
    
    def _prepare_context(self, 
                        workflow: WorkflowDefinition, 
                        agent_config: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare context for template generation"""
        # Extract tools from workflow nodes
        tools = self._extract_tools(workflow)
        
        # Extract integrations
        integrations = self._extract_integrations(workflow)
        
        # Extract endpoints
        endpoints = self._extract_endpoints(workflow)
        
        # Extract dependencies
        dependencies = self._extract_dependencies(workflow)
        
        return {
            'agent_id': agent_config.get('agent_id', workflow.id),
            'agent_name': agent_config.get('agent_name', workflow.name),
            'agent_description': agent_config.get('description', workflow.description),
            'version': agent_config.get('version', '1.0.0'),
            'workflow': workflow,
            'tools': tools,
            'integrations': integrations,
            'endpoints': endpoints,
            'dependencies': dependencies,
            'generated_at': datetime.now().isoformat(),
            'intent_extraction': agent_config.get('intent_extraction', 'pattern'),
            'enable_discovery': agent_config.get('enable_discovery', True),
            'enable_health': agent_config.get('enable_health', True)
        }
    
    def _extract_tools(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract tool definitions from workflow nodes"""
        tools = []
        
        for node in workflow.nodes:
            node_type = node.get('type')
            if node_type in ['http_request', 'database', 'generic_api', 'code_execution']:
                # Create tool definition from node
                node_class = NODE_REGISTRY.get(node_type)
                if node_class:
                    instance = node_class(node['id'], node.get('config', {}))
                    definition = instance.get_definition()
                    
                    tool = {
                        'name': node['id'].replace('-', '_'),
                        'description': definition.description,
                        'node_id': node['id'],
                        'node_type': node_type,
                        'config': node.get('config', {}),
                        'code': instance.generate_code()
                    }
                    tools.append(tool)
        
        return tools
    
    def _extract_integrations(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract integration configurations from workflow"""
        integrations = []
        integration_names = set()
        
        for node in workflow.nodes:
            config = node.get('config', {})
            
            # Check for HTTP integrations
            if node['type'] == 'http_request':
                base_url = config.get('url', '')
                if base_url:
                    # Extract base URL
                    match = re.match(r'(https?://[^/]+)', base_url)
                    if match:
                        integration_name = f"http_{node['id']}"
                        if integration_name not in integration_names:
                            integrations.append({
                                'name': integration_name,
                                'type': 'http',
                                'config': {
                                    'base_url': match.group(1),
                                    'headers': config.get('headers', {})
                                }
                            })
                            integration_names.add(integration_name)
            
            # Check for database integrations
            elif node['type'] == 'database':
                db_name = config.get('database', 'default')
                if db_name not in integration_names:
                    integrations.append({
                        'name': db_name,
                        'type': 'database',
                        'config': {
                            'type': config.get('db_type', 'postgresql'),
                            'connection_string': config.get('connection_string', '')
                        }
                    })
                    integration_names.add(db_name)
            
            # Check for generic API integrations
            elif node['type'] == 'generic_api':
                integration_name = config.get('integration_name')
                if integration_name and integration_name not in integration_names:
                    integrations.append({
                        'name': integration_name,
                        'type': 'api',
                        'config': config
                    })
                    integration_names.add(integration_name)
        
        return integrations
    
    def _extract_endpoints(self, workflow: WorkflowDefinition) -> List[Dict[str, Any]]:
        """Extract HTTP endpoints from trigger nodes"""
        endpoints = []
        
        for node in workflow.nodes:
            if node['type'] == 'http_endpoint':
                config = node.get('config', {})
                endpoints.append({
                    'path': config.get('path', '/process'),
                    'method': config.get('method', 'POST'),
                    'node_id': node['id'],
                    'auth': config.get('auth', {'type': 'none'})
                })
        
        return endpoints
    
    def _extract_dependencies(self, workflow: WorkflowDefinition) -> Set[str]:
        """Extract Python dependencies from workflow"""
        dependencies = {
            'flask>=2.0.0',
            'aiohttp>=3.8.0',
            'asyncio',
            'logging',
            'json',
            'uuid',
            'datetime'
        }
        
        for node in workflow.nodes:
            if node['type'] == 'database':
                db_type = node.get('config', {}).get('db_type', 'postgresql')
                if db_type == 'postgresql':
                    dependencies.add('asyncpg>=0.25.0')
                elif db_type == 'mongodb':
                    dependencies.add('motor>=2.5.0')
            
            elif node['type'] == 'code_execution':
                # Add any imports specified in code nodes
                imports = node.get('config', {}).get('imports', [])
                dependencies.update(imports)
        
        return dependencies
    
    def _generate_agent_py(self, context: Dict[str, Any]) -> str:
        """Generate main agent.py file"""
        endpoints_code = []
        for endpoint in context['endpoints']:
            endpoints_code.append(f'''
@app.route("{endpoint['path']}", methods=["{endpoint['method']}"])
async def endpoint_{endpoint['node_id'].replace('-', '_')}():
    """Auto-generated endpoint from workflow"""
    try:
        # Get request data
        if request.method == "POST":
            data = request.get_json() or {{}}
        else:
            data = request.args.to_dict()
        
        # Execute workflow
        result = await agent_core.execute_workflow(
            trigger_node_id="{endpoint['node_id']}",
            trigger_data=data,
            request_context={{
                'headers': dict(request.headers),
                'method': request.method,
                'path': request.path
            }}
        )
        
        # Return response
        if isinstance(result, dict) and 'response' in result:
            response_data = result['response']
            status_code = result.get('status_code', 200)
            headers = result.get('headers', {{}})
            
            response = make_response(jsonify(response_data), status_code)
            for key, value in headers.items():
                response.headers[key] = value
            return response
        else:
            return jsonify(result)
            
    except Exception as e:
        app.logger.error(f"Endpoint error: {{e}}")
        return jsonify({{"error": str(e)}}), 500
''')
        
        return f'''"""
Auto-generated Agent: {context['agent_name']}
Generated at: {context['generated_at']}
"""

from flask import Flask, request, jsonify, make_response
import asyncio
import logging
import json
from pathlib import Path

# Import agent core
import agent_core

# Initialize Flask app
app = Flask(__name__)
app.logger.setLevel(logging.INFO)

# Load configuration
config_path = Path(__file__).parent / "config.json"
with open(config_path) as f:
    config = json.load(f)

# Initialize agent
agent_core.initialize(config)

# Health endpoint
@app.route("/health", methods=["GET"])
async def health():
    """Health check endpoint"""
    return jsonify({{
        "status": "healthy",
        "agent": {{
            "id": "{context['agent_id']}",
            "name": "{context['agent_name']}",
            "version": "{context['version']}"
        }}
    }})

# Discovery endpoint
@app.route("/discover", methods=["GET"])
async def discover():
    """Service discovery endpoint"""
    return jsonify({{
        "id": "{context['agent_id']}",
        "name": "{context['agent_name']}",
        "description": "{context['agent_description']}",
        "version": "{context['version']}",
        "endpoints": {json.dumps(context['endpoints'])},
        "capabilities": agent_core.get_capabilities()
    }})

# Generated endpoints
{''.join(endpoints_code)}

# Main entry point
if __name__ == "__main__":
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
    
    app.run(
        host=config.get("host", "0.0.0.0"),
        port=config.get("port", 8080),
        debug=config.get("debug", False)
    )
'''
    
    def _generate_agent_core(self, context: Dict[str, Any]) -> str:
        """Generate agent_core.py with workflow logic"""
        tools_code = []
        for tool in context['tools']:
            tools_code.append(f'''
# Tool: {tool['name']}
{tool['code']}

tools["{tool['name']}"] = {{
    "function": {tool['name']},
    "description": "{tool['description']}",
    "node_id": "{tool['node_id']}"
}}
''')
        
        integrations_code = []
        for integration in context['integrations']:
            if integration['type'] == 'http':
                integrations_code.append(f'''
    integrations["{integration['name']}"] = HTTPIntegration({{
        'base_url': '{integration['config']['base_url']}',
        'headers': {json.dumps(integration['config'].get('headers', {}))}
    }})
''')
            elif integration['type'] == 'database':
                integrations_code.append(f'''
    integrations["{integration['name']}"] = DatabaseIntegration({{
        'type': '{integration['config']['type']}',
        'connection_string': config.get('database', {{}}).get('connection_string', '')
    }})
''')
        
        return f'''"""
Agent Core - Workflow Execution Logic
Generated from workflow: {context['workflow'].name}
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import traceback

# Import required integrations
from integrations import HTTPIntegration, DatabaseIntegration, create_integration

# Configure logging
logger = logging.getLogger(__name__)

# Global state
workflow_definition = {json.dumps({
    'id': context['workflow'].id,
    'name': context['workflow'].name,
    'nodes': context['workflow'].nodes,
    'edges': context['workflow'].edges
}, indent=2)}

tools = {{}}
integrations = {{}}
config = {{}}

# Generated tool functions
{''.join(tools_code)}

def initialize(app_config: Dict[str, Any]) -> None:
    """Initialize the agent with configuration"""
    global config
    config = app_config
    
    # Initialize integrations
    {''.join(integrations_code)}
    
    # Initialize all integrations
    for name, integration in integrations.items():
        try:
            asyncio.create_task(integration.initialize())
            logger.info(f"Initialized integration: {{name}}")
        except Exception as e:
            logger.error(f"Failed to initialize integration {{name}}: {{e}}")

def get_capabilities() -> List[Dict[str, Any]]:
    """Get agent capabilities"""
    capabilities = []
    for tool_name, tool_info in tools.items():
        capabilities.append({{
            'name': tool_name,
            'description': tool_info['description'],
            'type': 'tool'
        }})
    return capabilities

async def execute_workflow(trigger_node_id: str, 
                         trigger_data: Any,
                         request_context: Optional[Dict[str, Any]] = None) -> Any:
    """Execute the workflow starting from a trigger node"""
    try:
        # Create execution context
        execution_id = datetime.now().isoformat()
        context = {{
            'execution_id': execution_id,
            'trigger_node': trigger_node_id,
            'trigger_data': trigger_data,
            'request_context': request_context or {{}},
            'integrations': integrations,
            'tools': tools,
            'variables': {{}}
        }}
        
        # Execute nodes in dependency order
        result = await _execute_workflow_nodes(context)
        
        return result
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {{e}}")
        logger.error(traceback.format_exc())
        return {{'error': str(e), 'execution_id': execution_id}}

async def _execute_workflow_nodes(context: Dict[str, Any]) -> Any:
    """Execute workflow nodes based on the workflow definition"""
    # This is a simplified execution - in production, use WorkflowRuntime
    nodes = workflow_definition['nodes']
    edges = workflow_definition['edges']
    
    # Find and execute nodes
    node_outputs = {{}}
    final_output = None
    
    # Start with trigger node
    trigger_node_id = context['trigger_node']
    node_outputs[trigger_node_id] = context['trigger_data']
    
    # Execute connected nodes (simplified - doesn't handle all cases)
    executed = {{trigger_node_id}}
    
    while True:
        made_progress = False
        
        for edge in edges:
            source = edge['source']
            target = edge['target']
            
            if source in executed and target not in executed:
                # Find target node
                target_node = next((n for n in nodes if n['id'] == target), None)
                if not target_node:
                    continue
                
                # Get node type and execute
                node_type = target_node['type']
                node_config = target_node.get('config', {{}})
                
                # Get input from source node
                input_data = node_outputs.get(source, {{}})
                
                # Execute based on node type
                if node_type in ['http_request', 'database', 'code_execution']:
                    # Find corresponding tool
                    tool_name = target.replace('-', '_')
                    if tool_name in tools:
                        tool_func = tools[tool_name]['function']
                        output = await tool_func(input_data, context)
                        node_outputs[target] = output
                        executed.add(target)
                        made_progress = True
                
                elif node_type == 'response':
                    # This is the final output
                    final_output = input_data
                    executed.add(target)
                    made_progress = True
        
        if not made_progress:
            break
    
    return final_output or {{'message': 'Workflow completed'}}

# Intent extraction (if configured)
{'async def extract_intent(user_input: str) -> Dict[str, Any]:' if context['intent_extraction'] == 'llm' else ''}
{'''    """Extract intent using LLM"""
    # This would integrate with an LLM service
    # For now, return a default
    return {
        'intent': 'unknown',
        'confidence': 0.0,
        'parameters': {}
    }''' if context['intent_extraction'] == 'llm' else ''}
'''
    
    def _generate_requirements(self, context: Dict[str, Any]) -> str:
        """Generate requirements.txt"""
        deps = sorted(context['dependencies'])
        return '\n'.join(deps)
    
    def _generate_config(self, context: Dict[str, Any]) -> str:
        """Generate config.json"""
        config = {
            'agent': {
                'id': context['agent_id'],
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
            'integrations': {},
            'features': {
                'discovery': context['enable_discovery'],
                'health': context['enable_health']
            }
        }
        
        return json.dumps(config, indent=2)
    
    def _generate_dockerfile(self, context: Dict[str, Any]) -> str:
        """Generate Dockerfile"""
        return f'''FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy agent files
COPY . .

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8080/health || exit 1

# Run agent
CMD ["python", "agent.py"]
'''
    
    def _generate_readme(self, context: Dict[str, Any]) -> str:
        """Generate README.md"""
        endpoints_docs = []
        for endpoint in context['endpoints']:
            endpoints_docs.append(f'''
### {endpoint['method']} {endpoint['path']}

Trigger endpoint for workflow execution.

**Authentication**: {endpoint['auth']['type']}

**Request Body** (for POST):
```json
{{
  "your": "data"
}}
```

**Response**:
```json
{{
  "result": "..."
}}
```
''')
        
        return f'''# {context['agent_name']}

{context['agent_description']}

## Overview

This agent was auto-generated from a visual workflow on {context['generated_at']}.

- **Agent ID**: {context['agent_id']}
- **Version**: {context['version']}
- **Workflow**: {context['workflow'].name}

## Quick Start

### Using Docker

```bash
docker build -t {context['agent_id']} .
docker run -p 8080:8080 {context['agent_id']}
```

### Local Development

```bash
pip install -r requirements.txt
python agent.py
```

## API Endpoints

### GET /health

Health check endpoint.

**Response**:
```json
{{
  "status": "healthy",
  "agent": {{
    "id": "{context['agent_id']}",
    "name": "{context['agent_name']}",
    "version": "{context['version']}"
  }}
}}
```

### GET /discover

Service discovery endpoint.

**Response**:
```json
{{
  "id": "{context['agent_id']}",
  "name": "{context['agent_name']}",
  "description": "{context['agent_description']}",
  "version": "{context['version']}",
  "endpoints": [...],
  "capabilities": [...]
}}
```

{''.join(endpoints_docs)}

## Configuration

Edit `config.json` to customize:

- Server settings (host, port)
- Logging configuration
- Integration credentials
- Feature flags

## Architecture

This agent follows a workflow-based architecture:

1. **Triggers**: HTTP endpoints that initiate workflow execution
2. **Actions**: Operations performed by the workflow (API calls, database queries, etc.)
3. **Logic**: Conditional branching and flow control
4. **Outputs**: Response formatting and delivery

## Development

To modify this agent:

1. Edit the workflow in AgentBuilder
2. Regenerate the agent
3. Or manually edit the generated code

## License

[Your License]
'''
    
    def _write_files(self, files: Dict[str, str], output_dir: Path) -> None:
        """Write generated files to output directory"""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for filename, content in files.items():
            file_path = output_dir / filename
            
            # Create subdirectories if needed
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            with open(file_path, 'w') as f:
                f.write(content)
            
            # Make Python files executable
            if filename.endswith('.py'):
                os.chmod(file_path, 0o755)