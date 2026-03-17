"""
Workflow Debug API
==================
API endpoints for workflow debugging and execution tracing.
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import json
from datetime import datetime

from core.workflow_runtime import WorkflowRuntime, WorkflowDefinition, WorkflowState

router = APIRouter(prefix="/debug", tags=["debug"])

# Store recent workflow executions for debugging
_recent_executions: Dict[str, WorkflowState] = {}
MAX_STORED_EXECUTIONS = 100


class DebugExecutionRequest(BaseModel):
    workflow: Dict[str, Any]
    trigger_data: Optional[Dict[str, Any]] = None
    debug_mode: bool = True


class NodeTraceResponse(BaseModel):
    node_id: str
    node_type: str
    node_name: str
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    duration_ms: float
    timestamp: str
    error: Optional[str] = None
    metadata: Dict[str, Any]


class ExecutionSummaryResponse(BaseModel):
    workflow_id: str
    execution_id: str
    status: str
    duration_seconds: float
    node_count: int
    successful_nodes: int
    failed_nodes: int
    debug_traces: List[NodeTraceResponse]


@router.post("/execute-workflow")
async def execute_workflow_with_debug(request: DebugExecutionRequest) -> ExecutionSummaryResponse:
    """
    Execute a workflow with debug tracing enabled.
    Returns detailed execution information for frontend visualization.
    """
    try:
        # Convert request to workflow definition
        workflow_data = request.workflow
        workflow = WorkflowDefinition(
            id=workflow_data.get('id', 'debug-workflow'),
            name=workflow_data.get('name', 'Debug Workflow'),
            description=workflow_data.get('description', 'Workflow executed in debug mode'),
            nodes=workflow_data.get('nodes', []),
            edges=workflow_data.get('edges', []),
            variables=workflow_data.get('variables', {}),
            config=workflow_data.get('config', {})
        )
        
        # Execute workflow with debug mode enabled
        runtime = WorkflowRuntime()
        state = await runtime.execute_workflow(
            workflow=workflow,
            trigger_data=request.trigger_data,
            debug_mode=request.debug_mode
        )
        
        # Store execution for later retrieval
        _store_execution(state)
        
        # Return execution summary
        summary = state.get_execution_summary()
        
        return ExecutionSummaryResponse(
            workflow_id=summary['workflow_id'],
            execution_id=summary['execution_id'],
            status=summary['status'],
            duration_seconds=summary['duration_seconds'],
            node_count=summary['node_count'],
            successful_nodes=summary['successful_nodes'],
            failed_nodes=summary['failed_nodes'],
            debug_traces=[
                NodeTraceResponse(**trace) for trace in summary['debug_traces']
            ]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@router.get("/execution/{execution_id}")
async def get_execution_details(execution_id: str) -> ExecutionSummaryResponse:
    """
    Get detailed execution information by execution ID.
    """
    if execution_id not in _recent_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    state = _recent_executions[execution_id]
    summary = state.get_execution_summary()
    
    return ExecutionSummaryResponse(
        workflow_id=summary['workflow_id'],
        execution_id=summary['execution_id'],
        status=summary['status'],
        duration_seconds=summary['duration_seconds'],
        node_count=summary['node_count'],
        successful_nodes=summary['successful_nodes'],
        failed_nodes=summary['failed_nodes'],
        debug_traces=[
            NodeTraceResponse(**trace) for trace in summary['debug_traces']
        ]
    )


@router.get("/execution/{execution_id}/node/{node_id}")
async def get_node_debug_info(execution_id: str, node_id: str) -> Dict[str, Any]:
    """
    Get detailed debug information for a specific node in an execution.
    This is called when users click on a node in the testing interface.
    """
    if execution_id not in _recent_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    state = _recent_executions[execution_id]
    
    if node_id not in state.nodes:
        raise HTTPException(status_code=404, detail="Node not found in execution")
    
    node_exec = state.nodes[node_id]
    
    # Find the corresponding trace
    node_trace = None
    for trace in state.execution_traces:
        if trace.node_id == node_id:
            node_trace = trace
            break
    
    # Build comprehensive debug info
    debug_info = {
        'node_id': node_id,
        'execution_status': node_exec.status.value,
        'start_time': node_exec.start_time.isoformat() if node_exec.start_time else None,
        'end_time': node_exec.end_time.isoformat() if node_exec.end_time else None,
        'duration_ms': 0,
        'execution_count': node_exec.execution_count,
        'error': node_exec.error,
        'inputs': {},
        'outputs': {},
        'config': {},
        'metadata': {}
    }
    
    # Add timing information
    if node_exec.start_time and node_exec.end_time:
        duration = (node_exec.end_time - node_exec.start_time).total_seconds() * 1000
        debug_info['duration_ms'] = duration
    
    # Add trace information if available
    if node_trace:
        debug_info.update({
            'node_type': node_trace.node_type,
            'node_name': node_trace.node_name,
            'inputs': node_trace.inputs,
            'outputs': node_trace.outputs,
            'metadata': node_trace.metadata
        })
        if node_trace.duration_ms > 0:
            debug_info['duration_ms'] = node_trace.duration_ms
    
    # Add debug trace if available in node execution
    if node_exec.debug_trace:
        debug_info.update({
            'inputs': node_exec.debug_trace.get('inputs', {}),
            'outputs': node_exec.debug_trace.get('outputs', {}),
            'metadata': node_exec.debug_trace.get('metadata', {})
        })
        if node_exec.debug_trace.get('duration_ms'):
            debug_info['duration_ms'] = node_exec.debug_trace['duration_ms']
    
    # Add raw output from node execution
    if node_exec.output is not None:
        debug_info['raw_output'] = node_exec.output
    
    return debug_info


@router.get("/executions")
async def list_recent_executions() -> List[Dict[str, Any]]:
    """
    List recent workflow executions for debugging.
    """
    executions = []
    for execution_id, state in _recent_executions.items():
        summary = state.get_execution_summary()
        executions.append({
            'execution_id': execution_id,
            'workflow_id': state.workflow_id,
            'status': summary['status'],
            'start_time': state.start_time.isoformat(),
            'end_time': state.end_time.isoformat() if state.end_time else None,
            'duration_seconds': summary['duration_seconds'],
            'node_count': summary['node_count'],
            'successful_nodes': summary['successful_nodes'],
            'failed_nodes': summary['failed_nodes']
        })
    
    # Sort by start time, most recent first
    executions.sort(key=lambda x: x['start_time'], reverse=True)
    return executions


@router.delete("/executions/{execution_id}")
async def delete_execution(execution_id: str) -> Dict[str, str]:
    """
    Delete a stored execution.
    """
    if execution_id not in _recent_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    del _recent_executions[execution_id]
    return {"message": f"Execution {execution_id} deleted successfully"}


@router.delete("/executions")
async def clear_all_executions() -> Dict[str, str]:
    """
    Clear all stored executions.
    """
    _recent_executions.clear()
    return {"message": "All executions cleared successfully"}


def _store_execution(state: WorkflowState) -> None:
    """
    Store an execution state for later retrieval.
    Maintains a maximum number of stored executions.
    """
    _recent_executions[state.execution_id] = state
    
    # Clean up old executions if we have too many
    if len(_recent_executions) > MAX_STORED_EXECUTIONS:
        # Remove oldest executions
        sorted_executions = sorted(
            _recent_executions.items(),
            key=lambda x: x[1].start_time
        )
        
        # Keep only the most recent executions
        executions_to_keep = dict(sorted_executions[-MAX_STORED_EXECUTIONS:])
        _recent_executions.clear()
        _recent_executions.update(executions_to_keep)