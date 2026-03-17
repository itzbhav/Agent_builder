#!/usr/bin/env python3
"""
Fix Conversation Storage in Workflow
=====================================
This script updates the workflow to properly store user messages and agent responses.
"""

import json
from pathlib import Path


def fix_conversation_storage():
    """Fix the conversation storage configuration in the workflow"""
    
    # Load the enhanced workflow
    workflow_path = Path('storage/workflows/autonomous-notion-agent-complete-enhanced.json')
    
    with open(workflow_path, 'r') as f:
        workflow = json.load(f)
    
    print("Fixing conversation storage configuration...")
    
    # Find the analytics_tracker node (database node)
    analytics_node = None
    for node in workflow['nodes']:
        if node['id'] == 'analytics_tracker':
            analytics_node = node
            break
    
    if not analytics_node:
        print("❌ Analytics tracker node not found!")
        return False
    
    print(f"Found analytics_tracker node at position {analytics_node['position']}")
    
    # Update the database configuration for proper conversation storage
    analytics_node['data']['config'] = {
        'db_type': 'sqlite',
        'connection_string': 'storage/conversations.db',
        'operation': 'insert',
        'query': """
        INSERT INTO conversations (
            session_id,
            user_message,
            assistant_response,
            metadata,
            timestamp,
            importance
        ) VALUES (
            '{{session_id}}',
            '{{user_message}}',
            '{{assistant_response}}',
            '{{metadata}}',
            CURRENT_TIMESTAMP,
            {{importance}}
        )
        """.strip(),
        'description': 'Store complete conversations with user messages and agent responses'
    }
    
    # Update the data mapping to include all conversation data
    analytics_node['data']['config']['data_mapping'] = {
        'session_id': '{{session_id}}',
        'user_message': '{{user_message}}',
        'assistant_response': '{{assistant_response}}',
        'metadata': json.dumps({
            'agent_id': 'autonomous_notion_agent',
            'tool_used': '{{tool_name}}',
            'success': '{{success}}',
            'confidence': '{{confidence}}',
            'reasoning_steps': '{{reasoning_steps}}',
            'memory_references': '{{memory_refs}}',
            'execution_time': '{{execution_time}}'
        }),
        'importance': '{{importance}}'
    }
    
    print("✅ Updated analytics_tracker configuration for conversation storage")
    
    # Add a new conversation storage node if needed
    conversation_storage_node = {
        "id": "conversation_storage",
        "type": "database",
        "position": {
            "x": 2320,
            "y": 400
        },
        "data": {
            "label": "Conversation Storage",
            "config": {
                "db_type": "sqlite",
                "connection_string": "storage/conversations.db",
                "operation": "insert",
                "query": """
                INSERT INTO conversations (
                    session_id,
                    user_message,
                    assistant_response,
                    metadata,
                    timestamp,
                    importance
                ) VALUES (
                    '{{session_id}}',
                    '{{user_message}}',
                    '{{assistant_response}}',
                    '{{metadata}}',
                    CURRENT_TIMESTAMP,
                    {{importance}}
                )
                """.strip()
            }
        }
    }
    
    # Check if conversation_storage node already exists
    existing_conv_storage = any(n['id'] == 'conversation_storage' for n in workflow['nodes'])
    
    if not existing_conv_storage:
        workflow['nodes'].append(conversation_storage_node)
        print("✅ Added dedicated conversation_storage node")
        
        # Add edge from response_formatter to conversation_storage
        new_edge = {
            "id": "e46",
            "source": "response_formatter",
            "target": "conversation_storage",
            "sourceHandle": "formatted_response",
            "targetHandle": "trigger"
        }
        workflow['edges'].append(new_edge)
        print("✅ Added edge from response_formatter to conversation_storage")
    
    # Update the response_formatter to extract and pass conversation data
    for node in workflow['nodes']:
        if node['id'] == 'response_formatter':
            if 'config' not in node['data']:
                node['data']['config'] = {}
            
            node['data']['config']['extract_conversation'] = True
            node['data']['config']['output_format'] = {
                'session_id': 'Extract from context',
                'user_message': 'Extract from original input',
                'assistant_response': 'Extract from formatted response',
                'metadata': 'Combine all context data',
                'importance': 'Calculate based on confidence and complexity'
            }
            print("✅ Updated response_formatter to extract conversation data")
            break
    
    # Save the updated workflow
    output_path = workflow_path.parent / 'autonomous-notion-agent-complete-storage-fixed.json'
    with open(output_path, 'w') as f:
        json.dump(workflow, f, indent=2)
    
    print(f"\n✅ Workflow saved to: {output_path}")
    
    # Create the conversations table if it doesn't exist
    create_table_script = """
-- Create conversations table for storing user-agent interactions
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    user_message TEXT,
    assistant_response TEXT,
    metadata TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    embedding_id TEXT,
    importance REAL DEFAULT 0.5,
    
    -- Indices for efficient retrieval
    INDEX idx_session_id (session_id),
    INDEX idx_timestamp (timestamp),
    INDEX idx_importance (importance)
);

-- Create a view for easy conversation retrieval
CREATE VIEW IF NOT EXISTS conversation_history AS
SELECT 
    id,
    session_id,
    user_message,
    assistant_response,
    json_extract(metadata, '$.tool_used') as tool_used,
    json_extract(metadata, '$.confidence') as confidence,
    timestamp,
    importance
FROM conversations
ORDER BY timestamp DESC;
"""
    
    # Save the SQL script
    sql_path = Path('storage/create_conversations_table.sql')
    sql_path.write_text(create_table_script)
    print(f"✅ SQL script saved to: {sql_path}")
    
    return True


def analyze_current_flow():
    """Analyze how data currently flows in the workflow"""
    
    workflow_path = Path('storage/workflows/autonomous-notion-agent-complete-enhanced.json')
    
    with open(workflow_path, 'r') as f:
        workflow = json.load(f)
    
    print("\n" + "=" * 60)
    print("Current Data Flow Analysis")
    print("=" * 60)
    
    # Track the flow from input to storage
    print("\n1. Entry Points:")
    entry_nodes = ['main_process_endpoint', 'webhook_reactive_endpoint', 'scheduled_tasks']
    for node_id in entry_nodes:
        node = next((n for n in workflow['nodes'] if n['id'] == node_id), None)
        if node:
            print(f"   - {node_id}: {node['data'].get('label', 'Unknown')}")
    
    print("\n2. User Message Flow:")
    flow = [
        ('main_process_endpoint', 'orggpt_adapter', 'Receives HTTP request'),
        ('orggpt_adapter', 'conversation_context', 'Extracts user message'),
        ('conversation_context', 'Various processors', 'Distributes to processing nodes')
    ]
    for source, target, description in flow:
        print(f"   {source} → {target}: {description}")
    
    print("\n3. Response Generation:")
    response_flow = [
        ('Various handlers', 'result_processor', 'Process results'),
        ('result_processor', 'knowledge_synthesizer', 'Synthesize knowledge'),
        ('knowledge_synthesizer', 'conversational_formatter', 'Format response'),
        ('conversational_formatter', 'response_formatter', 'Final formatting')
    ]
    for source, target, description in response_flow:
        print(f"   {source} → {target}: {description}")
    
    print("\n4. Storage Points:")
    storage_edges = [e for e in workflow['edges'] if e['target'] in ['analytics_tracker', 'memory_updater']]
    for edge in storage_edges:
        source_node = next((n for n in workflow['nodes'] if n['id'] == edge['source']), None)
        target_node = next((n for n in workflow['nodes'] if n['id'] == edge['target']), None)
        if source_node and target_node:
            print(f"   {edge['source']} → {edge['target']}")
            print(f"      Source: {source_node['data'].get('label', 'Unknown')}")
            print(f"      Target: {target_node['data'].get('label', 'Unknown')}")
    
    print("\n5. Current Issues:")
    print("   ❌ User message not explicitly passed to storage")
    print("   ❌ Assistant response not stored in database")
    print("   ❌ Session tracking not implemented")
    print("   ❌ Conversation context lost after response")
    
    print("\n6. Proposed Solution:")
    print("   ✅ Add conversation extraction in response_formatter")
    print("   ✅ Pass both user_message and assistant_response to database")
    print("   ✅ Implement session_id tracking")
    print("   ✅ Store complete conversation with metadata")


if __name__ == "__main__":
    print("=" * 60)
    print("Fixing Conversation Storage in Workflow")
    print("=" * 60)
    
    # Analyze current flow
    analyze_current_flow()
    
    # Fix the configuration
    print("\n" + "=" * 60)
    print("Applying Fixes")
    print("=" * 60)
    
    if fix_conversation_storage():
        print("\n✅ Successfully fixed conversation storage configuration!")
        print("\nNext steps:")
        print("1. Run the SQL script to create the conversations table:")
        print("   sqlite3 storage/conversations.db < storage/create_conversations_table.sql")
        print("\n2. Test the workflow with the new configuration")
        print("\n3. The workflow will now store:")
        print("   - User messages")
        print("   - Assistant responses")
        print("   - Session IDs for conversation tracking")
        print("   - Metadata including tool usage and confidence")
        print("   - Importance scores for memory prioritization")
    else:
        print("\n❌ Failed to fix conversation storage configuration")