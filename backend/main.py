"""
AgentBuilder Backend API
========================
FastAPI backend for the visual agent builder.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import uuid
import shutil
from datetime import datetime

from nodes.base import get_all_node_definitions, NODE_REGISTRY
from core.workflow_runtime import WorkflowDefinition, WorkflowRuntime
from core.unified_validator import validate_workflow_unified
from core.universal_agent_generator import UniversalAgentGenerator
from core.agent_tester import AgentTester, ChatMessage
from core.agent_templates import template_library, AgentTemplate
from core.llm_providers import (
    LLMProvider, LLMProviderConfig, OpenAIConfig, AnthropicConfig,
    AzureOpenAIConfig, GoogleConfig, LocalModelConfig, CustomProviderConfig,
    llm_registry
)
from api.database import router as database_router
from api.debug import router as debug_router
from api.integrations import router as integrations_router

# Initialize FastAPI app
app = FastAPI(
    title="AgentBuilder API",
    description="Visual agent builder backend",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(database_router)
app.include_router(debug_router)
app.include_router(integrations_router)

# Storage paths
WORKFLOWS_DIR = Path("storage/workflows")
AGENTS_DIR = Path("storage/agents")
TEMPLATES_DIR = Path("storage/templates")
TESTING_DIR = Path("storage/testing")

# Create directories
WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
AGENTS_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
TESTING_DIR.mkdir(parents=True, exist_ok=True)

# Initialize tester
agent_tester = AgentTester(TESTING_DIR)

# Load LLM configurations on startup
def load_llm_configurations():
    """Load saved LLM configurations with support for named configs"""
    llm_config_file = Path("storage/llm_config.json")
    if llm_config_file.exists():
        try:
            with open(llm_config_file) as f:
                config_data = json.load(f)
                for provider_data in config_data.get("providers", []):
                    provider_type = LLMProvider(provider_data["provider"])
                    
                    # Ensure config_name exists (for backward compatibility)
                    if "config_name" not in provider_data:
                        provider_data["config_name"] = f"{provider_type.value.title()} Default"
                    
                    if provider_type == LLMProvider.OPENAI:
                        config = OpenAIConfig(**provider_data)
                    elif provider_type == LLMProvider.ANTHROPIC:
                        config = AnthropicConfig(**provider_data)
                    elif provider_type == LLMProvider.AZURE_OPENAI:
                        config = AzureOpenAIConfig(**provider_data)
                    elif provider_type == LLMProvider.GOOGLE:
                        config = GoogleConfig(**provider_data)
                    elif provider_type == LLMProvider.LOCAL:
                        config = LocalModelConfig(**provider_data)
                    elif provider_type == LLMProvider.CUSTOM:
                        config = CustomProviderConfig(**provider_data)
                    else:
                        continue
                    
                    llm_registry.register_provider(config)
        except Exception as e:
            print(f"Failed to load LLM configurations: {e}")

# Load configurations on startup
load_llm_configurations()

# Pydantic models
class WorkflowCreate(BaseModel):
    name: str
    description: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, str]]
    variables: Dict[str, Any] = {}
    config: Dict[str, Any] = {}

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[List[Dict[str, Any]]] = None
    edges: Optional[List[Dict[str, str]]] = None
    variables: Optional[Dict[str, Any]] = None
    config: Optional[Dict[str, Any]] = None

class AgentGenerateRequest(BaseModel):
    workflow_id: str
    agent_config: Dict[str, Any] = {}

class WorkflowExecuteRequest(BaseModel):
    workflow_id: str
    trigger_data: Any = None
    test_mode: bool = True

class TestSessionCreate(BaseModel):
    workflow_id: str
    agent_config: Dict[str, Any] = {}

class TestMessage(BaseModel):
    message: str
    test_mode: str = "workflow"

# API Routes

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AgentBuilder API",
        "version": "1.0.0",
        "endpoints": {
            "nodes": "/api/nodes",
            "workflows": "/api/workflows",
            "agents": "/api/agents"
        }
    }

# Node endpoints

@app.get("/api/nodes")
async def get_nodes():
    """Get all available node types"""
    definitions = get_all_node_definitions()
    
    # Group by category
    nodes_by_category = {}
    for node_def in definitions:
        category = node_def.category.value
        if category not in nodes_by_category:
            nodes_by_category[category] = []
        nodes_by_category[category].append(node_def.to_dict())
    
    return {
        "total": len(definitions),
        "categories": nodes_by_category
    }

@app.get("/api/nodes/{node_type}")
async def get_node(node_type: str):
    """Get details for a specific node type"""
    node_class = NODE_REGISTRY.get(node_type)
    if not node_class:
        raise HTTPException(status_code=404, detail=f"Node type '{node_type}' not found")
    
    # Special handling for Smart Agent to ensure fresh LLM configuration data
    if node_type == 'smart_agent':
        # Force reload LLM configurations to ensure fresh data matches main server
        load_llm_configurations()
        print(f"[API] Refreshed LLM configurations for Smart Agent API call")
    
    instance = node_class('temp', {})
    definition = instance.get_definition()
    
    return definition.to_dict()

@app.get("/api/nodes/smart_agent/llm_configs/{provider_type}")
async def get_smart_agent_llm_configs(provider_type: str):
    """Get LLM configurations for a specific provider type (for Smart Agent)"""
    try:
        from nodes.agent_core.smart_agent import SmartAgentNode

        # Create temporary Smart Agent instance to get configurations
        temp_node = SmartAgentNode('temp', {})
        config_names, config_titles = temp_node.get_configurations_for_provider(provider_type)

        return {
            "provider_type": provider_type,
            "configurations": [
                {"name": name, "title": title}
                for name, title in zip(config_names, config_titles)
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get configurations: {str(e)}")

@app.get("/api/nodes/dspy_smart_agent/llm_configs/{provider_type}")
async def get_dspy_smart_agent_llm_configs(provider_type: str):
    """Get LLM configurations for a specific provider type (for DSPy Smart Agent)"""
    try:
        from nodes.agent_core.dspy_smart_agent import DSPySmartAgentNode

        # Create temporary DSPy Smart Agent instance to get configurations
        temp_node = DSPySmartAgentNode('temp', {})
        config_names, config_titles = temp_node.get_configurations_for_provider(provider_type)

        return {
            "provider_type": provider_type,
            "configurations": [
                {"name": name, "title": title}
                for name, title in zip(config_names, config_titles)
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get configurations: {str(e)}")

# REMOVED: Separate Smart Agent discovery API endpoint - using direct discovery instead

# Workflow endpoints

@app.get("/api/workflows")
async def list_workflows():
    """List all workflows"""
    workflows = []
    
    for workflow_file in WORKFLOWS_DIR.glob("*.json"):
        with open(workflow_file) as f:
            workflow_data = json.load(f)
            workflows.append({
                "id": workflow_file.stem,
                "name": workflow_data.get("name"),
                "description": workflow_data.get("description"),
                "created_at": workflow_data.get("created_at"),
                "updated_at": workflow_data.get("updated_at")
            })
    
    return {
        "total": len(workflows),
        "workflows": workflows
    }

@app.post("/api/workflows")
async def create_workflow(workflow: WorkflowCreate):
    """Create a new workflow"""
    # Generate ID
    workflow_id = str(uuid.uuid4())
    
    # Create workflow definition
    workflow_def = WorkflowDefinition(
        id=workflow_id,
        name=workflow.name,
        description=workflow.description,
        nodes=workflow.nodes,
        edges=workflow.edges,
        variables=workflow.variables,
        config=workflow.config
    )
    
    # Validate workflow using unified validator
    validation_context = {
        'validation_trigger': 'create',
        'workflow_stage': 'new'
    }
    validation_result = validate_workflow_unified(workflow.nodes, workflow.edges, validation_context)
    
    # Only block creation for critical structural errors
    critical_errors = [issue for issue in validation_result['structured_errors'] 
                      if issue['severity'] == 'error' and 
                      issue.get('type') in ['config', 'workflow', 'structure']]
    
    if critical_errors:
        # Only block for truly critical errors
        error_messages = [issue['message'] for issue in critical_errors]
        raise HTTPException(status_code=400, detail={
            "message": "Workflow has critical errors that prevent creation",
            "errors": error_messages,
            "structured_errors": critical_errors,
            "validation_details": validation_result['validation_details']
        })
    
    # Save workflow
    workflow_data = {
        "id": workflow_id,
        "name": workflow.name,
        "description": workflow.description,
        "nodes": workflow.nodes,
        "edges": workflow.edges,
        "variables": workflow.variables,
        "config": workflow.config,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    
    # ENHANCED: Trigger Smart Agent discovery for new workflows
    await _update_smart_agent_discovery(workflow_data)
    
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    with open(workflow_file, 'w') as f:
        json.dump(workflow_data, f, indent=2)
    
    return {
        "id": workflow_id,
        "message": "Workflow created successfully",
        "workflow": workflow_data
    }

@app.get("/api/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    """Get a specific workflow"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    with open(workflow_file) as f:
        workflow_data = json.load(f)
    
    return workflow_data

@app.put("/api/workflows/{workflow_id}")
async def update_workflow(workflow_id: str, update: WorkflowUpdate):
    """Update a workflow"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Load existing workflow
    with open(workflow_file) as f:
        workflow_data = json.load(f)
    
    # Update fields
    if update.name is not None:
        workflow_data["name"] = update.name
    if update.description is not None:
        workflow_data["description"] = update.description
    if update.nodes is not None:
        workflow_data["nodes"] = update.nodes
    if update.edges is not None:
        workflow_data["edges"] = update.edges
    if update.variables is not None:
        workflow_data["variables"] = update.variables
    if update.config is not None:
        workflow_data["config"] = update.config
    
    workflow_data["updated_at"] = datetime.now().isoformat()
    
    # Validate updated workflow
    workflow_def = WorkflowDefinition(
        id=workflow_id,
        name=workflow_data["name"],
        description=workflow_data["description"],
        nodes=workflow_data["nodes"],
        edges=workflow_data["edges"],
        variables=workflow_data.get("variables", {}),
        config=workflow_data.get("config", {})
    )
    
    # Validate workflow using unified validator
    validation_context = {
        'validation_trigger': 'update',
        'workflow_stage': 'existing',
        'has_execution_history': True  # Assume existing workflows have been tested
    }
    validation_result = validate_workflow_unified(workflow_data["nodes"], workflow_data["edges"], validation_context)
    
    # Only block saves for critical structural errors, allow saves with warnings/suggestions
    critical_errors = [issue for issue in validation_result['structured_errors'] 
                      if issue['severity'] == 'error' and 
                      issue.get('type') in ['config', 'workflow', 'structure']]
    
    if critical_errors:
        # Only block for truly critical errors
        error_messages = [issue['message'] for issue in critical_errors]
        raise HTTPException(status_code=400, detail={
            "message": "Workflow has critical errors that prevent saving",
            "errors": error_messages,
            "structured_errors": critical_errors,
            "validation_details": validation_result['validation_details']
        })
    
    # ENHANCED: Trigger Smart Agent discovery after workflow changes
    await _update_smart_agent_discovery(workflow_data)
    
    # Save updated workflow
    with open(workflow_file, 'w') as f:
        json.dump(workflow_data, f, indent=2)
    
    return {
        "message": "Workflow updated successfully",
        "workflow": workflow_data
    }

@app.delete("/api/workflows/{workflow_id}")
async def delete_workflow(workflow_id: str):
    """Delete a workflow"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    workflow_file.unlink()
    
    # Also delete any generated agents
    agent_dir = AGENTS_DIR / workflow_id
    if agent_dir.exists():
        shutil.rmtree(agent_dir)
    
    return {"message": "Workflow deleted successfully"}

@app.post("/api/workflows/{workflow_id}/validate")
async def validate_workflow(workflow_id: str):
    """Validate a workflow"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    with open(workflow_file) as f:
        workflow_data = json.load(f)
    
    workflow_def = WorkflowDefinition(
        id=workflow_id,
        name=workflow_data["name"],
        description=workflow_data["description"],
        nodes=workflow_data["nodes"],
        edges=workflow_data["edges"],
        variables=workflow_data.get("variables", {}),
        config=workflow_data.get("config", {})
    )
    
    # Use unified validator for comprehensive validation with context
    validation_context = {
        'validation_trigger': 'manual',
        'workflow_stage': 'review',
        'has_execution_history': True,  # Assume saved workflows have been tested
        'show_all_details': True  # Manual validation shows everything
    }
    validation_result = validate_workflow_unified(workflow_data["nodes"], workflow_data["edges"], validation_context)
    
    return {
        "valid": validation_result['is_valid'],
        "errors": validation_result['errors'],
        "structured_errors": validation_result['structured_errors'],
        "validation_details": validation_result['validation_details'],
        "confidence_summary": validation_result.get('confidence_summary', {})
    }

@app.post("/api/workflows/validate-direct")
async def validate_workflow_direct(request: Dict[str, Any]):
    """Validate workflow nodes and edges directly without requiring saved workflow"""
    try:
        nodes = request.get('nodes', [])
        edges = request.get('edges', [])
        context = request.get('context', {})
        
        # Use unified validator instead of multiple systems
        from core.unified_validator import validate_workflow_unified
        validation_result = validate_workflow_unified(nodes, edges, context)
        
        return {
            "valid": validation_result['is_valid'],
            "errors": validation_result['errors'],
            "structured_errors": validation_result['structured_errors'],
            "validation_details": validation_result['validation_details'],
            "confidence_summary": validation_result['confidence_summary'],
            "workflow_health": validation_result.get('workflow_health', {})
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Direct validation failed",
            "error": str(e)
        })

@app.post("/api/connections/check-compatibility")
async def check_connection_compatibility(request: Dict[str, Any]):
    """Check compatibility between two nodes for real-time feedback"""
    try:
        source_node_type = request.get('source_type')
        target_node_type = request.get('target_type')
        source_handle = request.get('source_handle', 'default')
        target_handle = request.get('target_handle', 'default')
        source_node_name = request.get('source_name', '')
        target_node_name = request.get('target_name', '')
        source_config = request.get('source_config', {})
        target_config = request.get('target_config', {})
        
        if not source_node_type or not target_node_type:
            return {"error": "Missing source or target node type"}
        
        # Use unified validator for connection compatibility
        from core.unified_validator import unified_validator
        return unified_validator.validate_connection_compatibility(
            source_node_type, target_node_type, source_handle, target_handle,
            source_config, target_config
        )
            
    except Exception as e:
        return {
            "compatible": False,
            "score": 0.0,
            "message": "Connection check failed",
            "suggestion": str(e),
            "feedback_type": "error"
        }

@app.post("/api/nodes/validate-config")
async def validate_node_config(request: Dict[str, Any]):
    """Validate a single node's configuration in real-time"""
    try:
        node_id = request.get('node_id')
        node_type = request.get('node_type') 
        config = request.get('config', {})
        
        if not node_type:
            raise HTTPException(status_code=400, detail="Node type is required")
        
        # Use unified validator for node config validation
        from core.unified_validator import validate_node_config_unified
        return validate_node_config_unified(node_id, node_type, config)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Node config validation failed",
            "error": str(e)
        })

@app.post("/api/workflows/{workflow_id}/execute")
async def execute_workflow(workflow_id: str, request: WorkflowExecuteRequest):
    """Execute a workflow (test mode)"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    with open(workflow_file) as f:
        workflow_data = json.load(f)
    
    workflow_def = WorkflowDefinition(
        id=workflow_id,
        name=workflow_data["name"],
        description=workflow_data["description"],
        nodes=workflow_data["nodes"],
        edges=workflow_data["edges"],
        variables=workflow_data.get("variables", {}),
        config=workflow_data.get("config", {})
    )
    
    # Execute workflow
    runtime = WorkflowRuntime()
    
    try:
        state = await runtime.execute_workflow(
            workflow=workflow_def,
            trigger_data=request.trigger_data
        )
        
        return {
            "success": True,
            "execution_id": state.execution_id,
            "duration": (state.end_time - state.start_time).total_seconds() if state.end_time else None,
            "nodes_executed": len(state.nodes),
            "final_output": state.variables.get('_final_response'),
            "state": {
                "nodes": {
                    node_id: {
                        "status": node_exec.status.value,
                        "output": node_exec.output,
                        "error": node_exec.error
                    }
                    for node_id, node_exec in state.nodes.items()
                }
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Workflow execution failed",
            "error": str(e)
        })

# Agent generation endpoints

@app.post("/api/agents/generate")
async def generate_agent(request: AgentGenerateRequest):
    """Generate an agent from a workflow"""
    workflow_file = WORKFLOWS_DIR / f"{request.workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    with open(workflow_file) as f:
        workflow_data = json.load(f)
    
    workflow_def = WorkflowDefinition(
        id=request.workflow_id,
        name=workflow_data["name"],
        description=workflow_data["description"],
        nodes=workflow_data["nodes"],
        edges=workflow_data["edges"],
        variables=workflow_data.get("variables", {}),
        config=workflow_data.get("config", {})
    )
    
    # Generate agent using universal generator
    generator = UniversalAgentGenerator()
    output_dir = AGENTS_DIR / request.workflow_id
    
    try:
        files = generator.generate_agent(
            workflow=workflow_def,
            output_dir=output_dir,
            agent_config=request.agent_config
        )
        
        # Create zip file
        import zipfile
        zip_path = AGENTS_DIR / f"{request.workflow_id}.zip"
        
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file_path in output_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(output_dir)
                    zipf.write(file_path, arcname)
        
        return {
            "success": True,
            "message": "Agent generated successfully",
            "agent_id": request.agent_config.get('agent_id', workflow_def.id),
            "files": list(files.keys()),
            "download_url": f"/api/agents/{request.workflow_id}/download"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Agent generation failed",
            "error": str(e)
        })

@app.get("/api/agents/{workflow_id}/download")
async def download_agent(workflow_id: str):
    """Download generated agent as zip"""
    zip_path = AGENTS_DIR / f"{workflow_id}.zip"
    
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return FileResponse(
        path=zip_path,
        filename=f"agent_{workflow_id}.zip",
        media_type="application/zip"
    )

# Template endpoints

@app.get("/api/templates")
async def list_templates(category: Optional[str] = None):
    """List workflow templates"""
    templates = template_library.list_templates(category)
    
    return {
        "total": len(templates),
        "categories": template_library.get_categories(),
        "templates": [t.to_dict() for t in templates]
    }

@app.get("/api/templates/{template_id}")
async def get_template(template_id: str):
    """Get a specific template"""
    template = template_library.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    template_dict = template.to_dict()
    
    # Include workflow details if available
    if template.workflow:
        template_dict['workflow'] = {
            'name': template.workflow.name,
            'description': template.workflow.description,
            'nodes': template.workflow.nodes,
            'edges': template.workflow.edges,
            'variables': template.workflow.variables,
            'config': template.workflow.config
        }
    
    return template_dict

@app.post("/api/templates/{template_id}/instantiate")
async def instantiate_template(template_id: str, customizations: Optional[Dict[str, Any]] = None):
    """Create a new workflow from a template"""
    try:
        # Create workflow from template
        workflow = template_library.instantiate_template(template_id, customizations)
        
        # Save the workflow
        workflow_data = {
            "id": workflow.id,
            "name": workflow.name,
            "description": workflow.description,
            "nodes": workflow.nodes,
            "edges": workflow.edges,
            "variables": workflow.variables,
            "config": workflow.config,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "template_id": template_id
        }
        
        workflow_file = WORKFLOWS_DIR / f"{workflow.id}.json"
        with open(workflow_file, 'w') as f:
            json.dump(workflow_data, f, indent=2)
        
        return {
            "success": True,
            "workflow_id": workflow.id,
            "message": f"Workflow created from template {template_id}",
            "workflow": workflow_data
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Failed to instantiate template",
            "error": str(e)
        })

@app.post("/api/workflows/import")
async def import_workflow(file: UploadFile = File(...)):
    """Import a workflow from JSON file"""
    try:
        content = await file.read()
        workflow_data = json.loads(content)
        
        # Create new workflow from imported data
        workflow = WorkflowCreate(
            name=workflow_data.get("name", "Imported Workflow"),
            description=workflow_data.get("description", ""),
            nodes=workflow_data.get("nodes", []),
            edges=workflow_data.get("edges", []),
            variables=workflow_data.get("variables", {}),
            config=workflow_data.get("config", {})
        )
        
        return await create_workflow(workflow)
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON file")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/workflows/{workflow_id}/export")
async def export_workflow(workflow_id: str):
    """Export a workflow as JSON file"""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.json"
    
    if not workflow_file.exists():
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    return FileResponse(
        path=workflow_file,
        filename=f"workflow_{workflow_id}.json",
        media_type="application/json"
    )

# Testing endpoints

@app.post("/api/testing/sessions")
async def create_test_session(request: TestSessionCreate):
    """Create a new agent testing session"""
    try:
        session_id = await agent_tester.create_test_session(
            workflow_id=request.workflow_id,
            agent_config=request.agent_config
        )
        
        return {
            "success": True,
            "session_id": session_id,
            "message": "Test session created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Failed to create test session",
            "error": str(e)
        })

@app.get("/api/testing/sessions")
async def list_test_sessions():
    """List all active test sessions"""
    sessions = await agent_tester.list_sessions()
    return {
        "sessions": sessions,
        "total": len(sessions)
    }

@app.get("/api/testing/sessions/{session_id}")
async def get_test_session(session_id: str):
    """Get detailed information about a test session"""
    try:
        session_info = await agent_tester.get_session_info(session_id)
        return session_info
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/testing/sessions/{session_id}/message")
async def send_test_message(session_id: str, request: TestMessage):
    """Send a message to the agent in a test session"""
    try:
        response = await agent_tester.send_message(
            session_id=session_id,
            message=request.message,
            test_mode=request.test_mode
        )
        
        return {
            "success": True,
            "response": {
                "id": response.id,
                "role": response.role,
                "content": response.content,
                "timestamp": response.timestamp.isoformat(),
                "metadata": response.metadata
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "message": "Failed to process message",
            "error": str(e)
        })

@app.get("/api/testing/sessions/{session_id}/messages")
async def get_test_messages(session_id: str):
    """Get all messages from a test session"""
    try:
        messages = await agent_tester.get_session_messages(session_id)
        return {
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "metadata": msg.metadata
                }
                for msg in messages
            ],
            "total": len(messages)
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.delete("/api/testing/sessions/{session_id}/messages")
async def clear_test_messages(session_id: str):
    """Clear all messages from a test session"""
    try:
        await agent_tester.clear_session(session_id)
        return {"message": "Messages cleared successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.delete("/api/testing/sessions/{session_id}")
async def delete_test_session(session_id: str):
    """Delete a test session"""
    await agent_tester.delete_session(session_id)
    return {"message": "Test session deleted successfully"}

@app.get("/api/testing/sessions/{session_id}/capabilities")
async def test_agent_capabilities(session_id: str):
    """Test and analyze agent capabilities"""
    try:
        capabilities = await agent_tester.test_agent_capabilities(session_id)
        return capabilities
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# LLM Provider endpoints

@app.get("/api/llm/models")
async def list_llm_models(provider: Optional[LLMProvider] = None):
    """List available LLM models"""
    models = llm_registry.list_models(provider)
    return {
        "models": [
            {
                "id": model.id,
                "name": model.name,
                "provider": model.provider,
                "capabilities": model.capabilities,
                "context_window": model.context_window,
                "max_tokens": model.max_tokens,
                "cost_per_1k_input": model.cost_per_1k_input,
                "cost_per_1k_output": model.cost_per_1k_output,
                "description": model.description,
                "deprecated": model.deprecated
            }
            for model in models
        ],
        "total": len(models)
    }

@app.get("/api/llm/providers")
async def list_llm_providers():
    """List configured LLM providers"""
    providers = llm_registry.list_providers()
    return {
        "providers": [p.dict() for p in providers],
        "total": len(providers)
    }

@app.post("/api/llm/providers")
async def configure_llm_providers(request: Dict[str, List[Dict[str, Any]]]):
    """Configure LLM providers"""
    try:
        providers = request.get("providers", [])
        
        # FIXED: Clear entire registry before registering new set to prevent duplicates
        print(f"[LLM_API] Clearing registry and registering {len(providers)} configurations")
        llm_registry.named_providers.clear()
        llm_registry.providers.clear()
        
        for provider_data in providers:
            provider_type = LLMProvider(provider_data["provider"])
            config_name = provider_data.get("config_name", f"{provider_type.value} Default")
            print(f"[LLM_API] Registering: {config_name} ({provider_type.value})")
            
            # Create appropriate config based on provider type
            if provider_type == LLMProvider.OPENAI:
                config = OpenAIConfig(**provider_data)
            elif provider_type == LLMProvider.ANTHROPIC:
                config = AnthropicConfig(**provider_data)
            elif provider_type == LLMProvider.AZURE_OPENAI:
                config = AzureOpenAIConfig(**provider_data)
            elif provider_type == LLMProvider.GOOGLE:
                config = GoogleConfig(**provider_data)
            elif provider_type == LLMProvider.LOCAL:
                config = LocalModelConfig(**provider_data)
            elif provider_type == LLMProvider.CUSTOM:
                config = CustomProviderConfig(**provider_data)
            else:
                continue
            
            llm_registry.register_provider(config)
            print(f"[LLM_API] Registered: {config.config_name}")
        
        # Save to persistent storage
        llm_config_file = Path("storage/llm_config.json")
        llm_config_file.parent.mkdir(exist_ok=True)
        
        with open(llm_config_file, 'w') as f:
            providers_data = []
            # Use named providers for better multiple config support
            for p in llm_registry.list_named_providers():
                try:
                    provider_dict = p.dict(exclude_unset=True, exclude_none=True)
                    providers_data.append(provider_dict)
                except Exception as e:
                    print(f"Error serializing provider {p.config_name}: {str(e)}")
                    # Fallback to manual serialization
                    provider_dict = {
                        "provider": p.provider.value if hasattr(p.provider, 'value') else str(p.provider),
                        "config_name": p.config_name,
                        "enabled": p.enabled,
                        "api_key": p.api_key,
                        "base_url": p.base_url,
                        "organization": p.organization,
                        "default_model": p.default_model,
                        "timeout": p.timeout,
                        "max_retries": p.max_retries,
                        "custom_headers": p.custom_headers
                    }
                    providers_data.append(provider_dict)
            
            json.dump({
                "providers": providers_data
            }, f, indent=2)
        
        return {"message": "LLM providers configured successfully"}
    except Exception as e:
        import traceback
        print(f"Error in configure_llm_providers: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/llm/test")
async def test_llm_provider(request: Dict[str, Any]):
    """Test LLM provider connection with actual API calls"""
    try:
        provider_type = request.get("provider")
        config_data = request.get("config", {})
        
        # Basic validation
        if not provider_type:
            return {"success": False, "message": "Provider type is required"}
        
        if not config_data.get("enabled", False):
            return {"success": False, "message": "Provider is not enabled"}
        
        # Use unified provider testing
        return await test_provider_connection(provider_type, config_data)
        
    except Exception as e:
        return {"success": False, "message": f"Test failed: {str(e)}"}


# Unified provider test configuration
PROVIDER_TEST_CONFIGS = {
    "openai": {
        "api_key_field": "api_key",
        "api_key_required_message": "API key is required for OpenAI",
        "base_url_default": "https://api.openai.com/v1",
        "test_endpoint": "/models",
        "method": "GET",
        "headers_builder": lambda config, api_key: {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            **({"OpenAI-Organization": config["organization"]} if config.get("organization") else {})
        },
        "success_handler": lambda data: f"Connected successfully. {len(data.get('data', []))} models available.",
        "response_data_field": "data"
    },
    "anthropic": {
        "api_key_field": "api_key",
        "api_key_required_message": "API key is required for Anthropic",
        "base_url_default": "https://api.anthropic.com/v1",
        "test_endpoint": "/messages",
        "method": "POST",
        "headers_builder": lambda config, api_key: {
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        },
        "test_payload": {
            "model": "claude-3-haiku-20240307",
            "max_tokens": 1,
            "messages": [{"role": "user", "content": "Hi"}]
        },
        "success_handler": lambda data: "Connected successfully to Anthropic API"
    },
    "google": {
        "api_key_field": "api_key",
        "api_key_required_message": "API key is required for Google AI",
        "base_url_default": "https://generativelanguage.googleapis.com/v1",
        "test_endpoint": "/models",
        "method": "GET",
        "api_key_in_url": True,
        "success_handler": lambda data: f"Connected successfully. {len(data.get('models', []))} models available.",
        "response_data_field": "models",
        "error_403_message": "Invalid API key or insufficient permissions"
    }
}

async def test_provider_connection(provider_type: str, config: Dict[str, Any]):
    """Unified provider connection testing function"""
    import aiohttp
    
    # Get provider-specific configuration
    provider_config = PROVIDER_TEST_CONFIGS.get(provider_type)
    if not provider_config:
        # Handle special cases (azure, local, custom)
        if provider_type == "azure_openai":
            return await test_azure_openai_connection(config)
        elif provider_type == "local":
            return await test_local_connection(config)
        elif provider_type == "custom":
            return await test_custom_connection(config)
        else:
            return {"success": False, "message": f"Unknown provider type: {provider_type}"}
    
    # Validate API key if required
    api_key = config.get(provider_config["api_key_field"])
    if not api_key and provider_config.get("api_key_field"):
        return {"success": False, "message": provider_config["api_key_required_message"]}
    
    try:
        base_url = config.get("base_url", provider_config["base_url_default"])
        
        # Build headers
        headers = {}
        if provider_config.get("headers_builder"):
            headers = provider_config["headers_builder"](config, api_key)
        else:
            headers = {"Content-Type": "application/json"}
        
        # Build URL
        url = f"{base_url}{provider_config['test_endpoint']}"
        if provider_config.get("api_key_in_url"):
            url = f"{url}?key={api_key}"
        
        async with aiohttp.ClientSession() as session:
            # Make request based on method
            if provider_config["method"] == "GET":
                request_func = session.get
                request_kwargs = {"headers": headers}
            else:  # POST
                request_func = session.post
                request_kwargs = {
                    "headers": headers,
                    "json": provider_config.get("test_payload", {})
                }
            
            async with request_func(
                url,
                **request_kwargs,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    message = provider_config["success_handler"](data)
                    return {"success": True, "message": message}
                elif response.status == 401:
                    return {"success": False, "message": "Invalid API key"}
                elif response.status == 403:
                    message = provider_config.get("error_403_message", 
                                                 "API access forbidden. Check your account status.")
                    return {"success": False, "message": message}
                else:
                    error_text = await response.text()
                    return {"success": False, "message": f"Connection failed (HTTP {response.status}): {error_text[:100]}"}
    except Exception as e:
        return {"success": False, "message": f"Connection error: {str(e)}"}

async def test_openai_connection(config: Dict[str, Any]):
    """Test OpenAI API connection"""
    return await test_provider_connection("openai", config)


async def test_anthropic_connection(config: Dict[str, Any]):
    """Test Anthropic API connection"""
    return await test_provider_connection("anthropic", config)


async def test_azure_openai_connection(config: Dict[str, Any]):
    """Test Azure OpenAI connection"""
    api_key = config.get("api_key")
    azure_endpoint = config.get("azure_endpoint")
    
    if not api_key:
        return {"success": False, "message": "API key is required for Azure OpenAI"}
    if not azure_endpoint:
        return {"success": False, "message": "Azure endpoint is required"}
    
    try:
        import aiohttp
        api_version = config.get("api_version", "2023-12-01-preview")
        headers = {
            "api-key": api_key,
            "Content-Type": "application/json"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{azure_endpoint}/openai/deployments?api-version={api_version}", 
                headers=headers, 
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    deployment_count = len(data.get("data", []))
                    return {"success": True, "message": f"Connected successfully. {deployment_count} deployments available."}
                elif response.status == 401:
                    return {"success": False, "message": "Invalid API key"}
                elif response.status == 403:
                    return {"success": False, "message": "Access forbidden. Check resource permissions."}
                else:
                    error_text = await response.text()
                    return {"success": False, "message": f"Connection failed (HTTP {response.status}): {error_text[:100]}"}
    except Exception as e:
        return {"success": False, "message": f"Connection error: {str(e)}"}


async def test_google_connection(config: Dict[str, Any]):
    """Test Google AI connection"""
    return await test_provider_connection("google", config)


async def test_local_connection(config: Dict[str, Any]):
    """Test local model server connection"""
    base_url = config.get("base_url", "http://localhost:11434")
    model_type = config.get("model_type", "ollama")
    
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            if model_type == "ollama":
                endpoint = f"{base_url}/api/tags"
            else:
                endpoint = f"{base_url}/health"
                
            async with session.get(endpoint, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    if model_type == "ollama":
                        data = await response.json()
                        model_count = len(data.get("models", []))
                        return {"success": True, "message": f"Connected to Ollama. {model_count} models available."}
                    else:
                        return {"success": True, "message": f"Connected to {model_type} server"}
                else:
                    return {"success": False, "message": f"Server returned status {response.status}"}
    except Exception as e:
        return {"success": False, "message": f"Failed to connect to {model_type} server: {str(e)}"}


async def test_custom_connection(config: Dict[str, Any]):
    """Test custom provider connection"""
    base_url = config.get("base_url")
    if not base_url:
        return {"success": False, "message": "Base URL is required for custom provider"}
    
    try:
        import aiohttp
        headers = config.get("custom_headers", {})
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{base_url}/health", 
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    return {"success": True, "message": "Custom provider is accessible"}
                else:
                    return {"success": False, "message": f"Server returned status {response.status}"}
    except Exception as e:
        return {"success": False, "message": f"Connection error: {str(e)}"}

async def _update_smart_agent_discovery(workflow_data: Dict[str, Any]) -> None:
    """Update Smart Agent discovery data when workflow is saved"""
    try:
        nodes = workflow_data.get("nodes", [])
        edges = workflow_data.get("edges", [])
        
        # Find all Smart Agent and DSPy Smart Agent nodes
        smart_agent_nodes = [node for node in nodes if node.get("type") == "smart_agent"]
        dspy_smart_agent_nodes = [node for node in nodes if node.get("type") == "dspy_smart_agent"]

        # Update Smart Agent nodes
        for smart_agent_node in smart_agent_nodes:
            node_id = smart_agent_node.get("id")
            print(f"[WORKFLOW_SAVE] Updating discovery for Smart Agent: {node_id}")
            
            # Create temporary Smart Agent instance for discovery
            from nodes.agent_core.smart_agent import SmartAgentNode
            temp_smart_agent = SmartAgentNode(node_id, smart_agent_node.get("data", {}).get("config", {}))
            
            # Create mock context with workflow definition
            mock_context = {
                'workflow_definition': {
                    'nodes': nodes,
                    'edges': edges
                }
            }
            
            # Perform discovery
            await temp_smart_agent._perform_discovery(mock_context)
            
            # Update the node config with discovered data
            discovered_integrations_list = [
                {
                    "node_id": info["node_id"],
                    "integration_type": info["integration_type"], 
                    "available_operations": list(info["operations"].keys()),
                    "description": info["description"]
                }
                for info in temp_smart_agent.discovered_integrations.values()
            ]
            
            # ENHANCED: Load real operations data from JSON files
            available_tools_list = []
            for tool_name, tool_info in temp_smart_agent.available_tools.items():
                available_tools_list.append({
                    "name": tool_name,
                    "original_operation": tool_info.get("original_operation", ""),
                    "description": tool_info.get("description", ""), 
                    "action": tool_info.get("action", ""),
                    "parameters": tool_info.get("parameters", {}),
                    "expected_output": tool_info.get("expected_output", ""),
                    "integration": tool_info.get("integration_type", ""),
                    "integration_node_id": tool_info.get("integration_node_id", "")
                })
            
            # Update the Smart Agent node config in workflow data
            smart_agent_node["data"]["config"]["discovered_integrations"] = discovered_integrations_list
            smart_agent_node["data"]["config"]["available_tools"] = available_tools_list
            
            print(f"[WORKFLOW_SAVE] Updated Smart Agent {node_id} with {len(discovered_integrations_list)} integrations, {len(available_tools_list)} tools")

        # Update DSPy Smart Agent nodes
        for dspy_smart_agent_node in dspy_smart_agent_nodes:
            node_id = dspy_smart_agent_node.get("id")
            print(f"[WORKFLOW_SAVE] Updating discovery for DSPy Smart Agent: {node_id}")

            try:
                # Create temporary DSPy Smart Agent instance for discovery (use actual node_id for edge matching)
                from nodes.agent_core.dspy_smart_agent import DSPySmartAgentNode
                temp_dspy_agent = DSPySmartAgentNode(node_id, {})  # Use actual node_id for edge matching

                # Create mock context with workflow definition
                mock_context = {
                    'workflow_definition': {
                        'nodes': nodes,
                        'edges': edges
                    }
                }

                # Perform discovery
                await temp_dspy_agent._perform_discovery(mock_context)

                # Extract discovered data (same format as Smart Agent)
                discovered_integrations_list = [
                    {
                        "node_id": info["node_id"],
                        "integration_type": info["integration_type"],
                        "available_operations": list(info["operations"].keys()),
                        "description": f"{info['integration_type'].replace('_', ' ').title()} integration with {len(info['operations'])} operations"
                    }
                    for info in temp_dspy_agent.discovered_integrations.values()
                ]

                available_tools_list = []
                for tool_name, tool_info in temp_dspy_agent.available_tools.items():
                    available_tools_list.append({
                        "name": tool_name,
                        "original_operation": tool_info.get("original_operation", ""),
                        "description": tool_info.get("description", ""),
                        "action": tool_info.get("action", ""),
                        "parameters": tool_info.get("parameters", {}),
                        "expected_output": tool_info.get("expected_output", ""),
                        "integration": tool_info.get("integration_type", ""),
                        "integration_node_id": tool_info.get("integration_node_id", "")
                    })

                # Update the DSPy Smart Agent node config in workflow data
                dspy_smart_agent_node["data"]["config"]["discovered_integrations"] = discovered_integrations_list
                dspy_smart_agent_node["data"]["config"]["available_tools"] = available_tools_list

                print(f"[WORKFLOW_SAVE] Updated DSPy Smart Agent {node_id} with {len(discovered_integrations_list)} integrations, {len(available_tools_list)} tools")

            except Exception as dspy_e:
                print(f"[WORKFLOW_SAVE] Error updating DSPy Smart Agent {node_id} discovery: {dspy_e}")

    except Exception as e:
        print(f"[WORKFLOW_SAVE] Error updating Agent discovery: {e}")

# Health check
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AgentBuilder API",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)