#!/usr/bin/env python3
"""
Fix Workflow Edge Connections
=============================
This script fixes the edge connections in the autonomous-notion-agent-complete.json workflow
by mapping incorrect handle IDs to the correct ones based on actual node definitions.
"""

import json
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from nodes.base import get_all_node_definitions

def get_node_handles():
    """Get all node input/output handles from definitions"""
    handles = {}
    definitions = get_all_node_definitions()
    
    for node_def in definitions:
        handles[node_def.id] = {
            'inputs': {port.id for port in node_def.inputs},
            'outputs': {port.id for port in node_def.outputs}
        }
    
    return handles

def fix_workflow_edges(workflow_path):
    """Fix edge connections in the workflow"""
    
    # Load workflow
    with open(workflow_path, 'r') as f:
        workflow = json.load(f)
    
    # Get correct handles
    node_handles = get_node_handles()
    
    # Map node IDs to their types
    node_types = {}
    for node in workflow['nodes']:
        node_types[node['id']] = node['type']
    
    # Define edge corrections based on the workflow logic
    edge_corrections = [
        # Entry point connections
        {'id': 'e1', 'source': 'main_process_endpoint', 'target': 'orggpt_adapter',
         'sourceHandle': 'request', 'targetHandle': 'request'},
        
        # Webhook and scheduler to context manager (removed - no matching inputs)
        # These edges should be removed as context_manager doesn't have these inputs
        
        # OrgGPT adapter outputs
        {'id': 'e4', 'source': 'orggpt_adapter', 'target': 'conversation_context',
         'sourceHandle': 'message', 'targetHandle': 'user_input'},
        {'id': 'e5', 'source': 'main_process_endpoint', 'target': 'conversation_context',
         'sourceHandle': 'request', 'targetHandle': 'session_data'},
        
        # Conversation context to other nodes
        {'id': 'e6', 'source': 'conversation_context', 'target': 'context_manager',
         'sourceHandle': 'context', 'targetHandle': 'context'},
        
        # Context manager outputs (simplified)
        {'id': 'e7', 'source': 'context_manager', 'target': 'memory_manager',
         'sourceHandle': 'updated_context', 'targetHandle': 'content'},
        
        # Memory manager connections
        {'id': 'e8', 'source': 'memory_manager', 'target': 'short_term_memory',
         'sourceHandle': 'result', 'targetHandle': 'data'},
        {'id': 'e9', 'source': 'memory_manager', 'target': 'long_term_memory',
         'sourceHandle': 'consolidated_memories', 'targetHandle': 'content'},
        
        # RAG retriever
        {'id': 'e10', 'source': 'context_manager', 'target': 'rag_retriever',
         'sourceHandle': 'extracted_data', 'targetHandle': 'query'},
        
        # Chain of thought inputs
        {'id': 'e11', 'source': 'conversation_context', 'target': 'chain_of_thought',
         'sourceHandle': 'user_input_passthrough', 'targetHandle': 'query'},
        {'id': 'e12', 'source': 'short_term_memory', 'target': 'chain_of_thought',
         'sourceHandle': 'context', 'targetHandle': 'context'},
        {'id': 'e13', 'source': 'rag_retriever', 'target': 'chain_of_thought',
         'sourceHandle': 'context', 'targetHandle': 'constraints'},
        
        # Task decomposer
        {'id': 'e14', 'source': 'chain_of_thought', 'target': 'task_decomposer',
         'sourceHandle': 'final_answer', 'targetHandle': 'task'},
        {'id': 'e15', 'source': 'task_decomposer', 'target': 'intent_extractor',
         'sourceHandle': 'subtasks', 'targetHandle': 'user_input'},
        
        # Intent extraction and routing
        {'id': 'e16', 'source': 'intent_extractor', 'target': 'plan_executor',
         'sourceHandle': 'intent', 'targetHandle': 'execution_plan'},
        {'id': 'e17', 'source': 'intent_extractor', 'target': 'intent_router',
         'sourceHandle': 'intent', 'targetHandle': 'intent'},
        {'id': 'e18', 'source': 'plan_executor', 'target': 'intent_router',
         'sourceHandle': 'execution_result', 'targetHandle': 'intent'},
        
        # Field mapper
        {'id': 'e19', 'source': 'intent_router', 'target': 'field_mapper',
         'sourceHandle': 'routed_actions', 'targetHandle': 'input_data'},
        
        # Notion handlers
        {'id': 'e20', 'source': 'field_mapper', 'target': 'create_content_handler',
         'sourceHandle': 'mapped_data', 'targetHandle': 'trigger'},
        {'id': 'e21', 'source': 'field_mapper', 'target': 'search_content_handler',
         'sourceHandle': 'mapped_data', 'targetHandle': 'trigger'},
        {'id': 'e22', 'source': 'field_mapper', 'target': 'update_content_handler',
         'sourceHandle': 'mapped_data', 'targetHandle': 'trigger'},
        {'id': 'e23', 'source': 'field_mapper', 'target': 'query_database_handler',
         'sourceHandle': 'mapped_data', 'targetHandle': 'trigger'},
        {'id': 'e24', 'source': 'field_mapper', 'target': 'generic_api_fallback',
         'sourceHandle': 'mapped_data', 'targetHandle': 'trigger'},
        
        # Conversation LLM
        {'id': 'e25', 'source': 'intent_router', 'target': 'conversation_llm',
         'sourceHandle': 'routed_actions', 'targetHandle': 'user_input'},
        
        # Result processor inputs
        {'id': 'e26', 'source': 'create_content_handler', 'target': 'result_processor',
         'sourceHandle': 'result', 'targetHandle': 'original_input'},
        {'id': 'e27', 'source': 'search_content_handler', 'target': 'result_processor',
         'sourceHandle': 'result', 'targetHandle': 'original_input'},
        {'id': 'e28', 'source': 'update_content_handler', 'target': 'result_processor',
         'sourceHandle': 'result', 'targetHandle': 'original_input'},
        {'id': 'e29', 'source': 'query_database_handler', 'target': 'result_processor',
         'sourceHandle': 'result', 'targetHandle': 'original_input'},
        {'id': 'e30', 'source': 'generic_api_fallback', 'target': 'result_processor',
         'sourceHandle': 'response', 'targetHandle': 'original_input'},
        
        # Knowledge synthesizer
        {'id': 'e31', 'source': 'result_processor', 'target': 'knowledge_synthesizer',
         'sourceHandle': 'enriched_error', 'targetHandle': 'user_input'},
        {'id': 'e32', 'source': 'rag_retriever', 'target': 'knowledge_synthesizer',
         'sourceHandle': 'results', 'targetHandle': 'context'},
        
        # Conversational formatter
        {'id': 'e33', 'source': 'knowledge_synthesizer', 'target': 'conversational_formatter',
         'sourceHandle': 'response', 'targetHandle': 'user_input'},
        {'id': 'e34', 'source': 'conversation_context', 'target': 'conversational_formatter',
         'sourceHandle': 'context', 'targetHandle': 'context'},
        {'id': 'e35', 'source': 'chain_of_thought', 'target': 'conversational_formatter',
         'sourceHandle': 'reasoning_chain', 'targetHandle': 'context'},
        
        # Response formatter
        {'id': 'e36', 'source': 'conversational_formatter', 'target': 'response_formatter',
         'sourceHandle': 'response', 'targetHandle': 'tool_result'},
        {'id': 'e37', 'source': 'conversation_llm', 'target': 'response_formatter',
         'sourceHandle': 'response', 'targetHandle': 'tool_result'},
        
        # Final outputs
        {'id': 'e38', 'source': 'response_formatter', 'target': 'notification_system',
         'sourceHandle': 'formatted_response', 'targetHandle': 'trigger'},
        {'id': 'e39', 'source': 'response_formatter', 'target': 'analytics_tracker',
         'sourceHandle': 'formatted_response', 'targetHandle': 'trigger'},
        {'id': 'e40', 'source': 'response_formatter', 'target': 'memory_updater',
         'sourceHandle': 'formatted_response', 'targetHandle': 'content'},
        {'id': 'e41', 'source': 'memory_updater', 'target': 'long_term_memory',
         'sourceHandle': 'result', 'targetHandle': 'content'},
        
        # Error handling connections
        {'id': 'e42', 'source': 'create_content_handler', 'target': 'result_processor',
         'sourceHandle': 'error', 'targetHandle': 'error'},
        {'id': 'e43', 'source': 'search_content_handler', 'target': 'result_processor',
         'sourceHandle': 'error', 'targetHandle': 'error'},
        {'id': 'e44', 'source': 'update_content_handler', 'target': 'result_processor',
         'sourceHandle': 'error', 'targetHandle': 'error'},
        {'id': 'e45', 'source': 'query_database_handler', 'target': 'result_processor',
         'sourceHandle': 'error', 'targetHandle': 'error'},
    ]
    
    # Remove edges that can't be connected (e2, e3)
    valid_edges = []
    removed_edges = []
    
    for edge in edge_corrections:
        source_type = node_types.get(edge['source'])
        target_type = node_types.get(edge['target'])
        
        if source_type and target_type:
            source_handles = node_handles.get(source_type, {})
            target_handles = node_handles.get(target_type, {})
            
            # Check if handles exist
            source_valid = edge['sourceHandle'] in source_handles.get('outputs', set())
            target_valid = edge['targetHandle'] in target_handles.get('inputs', set())
            
            if source_valid and target_valid:
                valid_edges.append(edge)
            else:
                removed_edges.append({
                    'edge': edge,
                    'reason': f"Invalid handles - Source '{edge['sourceHandle']}' valid: {source_valid}, Target '{edge['targetHandle']}' valid: {target_valid}"
                })
        else:
            removed_edges.append({
                'edge': edge,
                'reason': f"Node types not found - Source: {source_type}, Target: {target_type}"
            })
    
    # Update workflow edges
    workflow['edges'] = valid_edges
    
    # Save corrected workflow
    output_path = workflow_path.replace('.json', '-fixed.json')
    with open(output_path, 'w') as f:
        json.dump(workflow, f, indent=2)
    
    print(f"Fixed workflow saved to: {output_path}")
    print(f"Total edges: {len(valid_edges)}")
    print(f"Removed edges: {len(removed_edges)}")
    
    if removed_edges:
        print("\nRemoved edges:")
        for item in removed_edges:
            edge = item['edge']
            print(f"  - {edge['id']}: {edge['source']} -> {edge['target']} | Reason: {item['reason']}")
    
    return output_path

if __name__ == "__main__":
    workflow_path = "storage/workflows/autonomous-notion-agent-complete.json"
    fixed_path = fix_workflow_edges(workflow_path)
    print(f"\nWorkflow fixed successfully!")