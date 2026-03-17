
# AgentBuilder Database Schema Documentation
=============================================

## Overview
The AgentBuilder system stores conversation history and metadata in a database
to enable memory persistence, analytics, and conversation tracking.

## Core Table: conversations

### Purpose
Stores all user-agent interactions with full context and metadata.

### Schema Details

#### Columns:

**id** (INTEGER)
- Description: Unique identifier for each conversation entry
- Required: Yes
- Constraints: PRIMARY KEY AUTOINCREMENT

**session_id** (TEXT)
- Description: Session identifier to group related conversations
- Required: Yes
- Constraints: NOT NULL

**user_message** (TEXT)
- Description: The user's input message
- Required: No

**assistant_response** (TEXT)
- Description: The AI assistant's response
- Required: No

**metadata** (TEXT)
- Description: JSON string containing additional context (tool_used, confidence, etc.)
- Required: No
- JSON Structure:
```json
{
  "agent_id": "string",
  "tool_used": "string",
  "confidence": "float",
  "reasoning_steps": "array",
  "memory_references": "array",
  "execution_time": "float"
}
```

**timestamp** (DATETIME)
- Description: When the conversation occurred
- Required: No
- Constraints: DEFAULT CURRENT_TIMESTAMP

**embedding_id** (TEXT)
- Description: Reference to vector embedding if stored separately
- Required: No

**importance** (REAL)
- Description: Importance score (0.0-1.0) for memory prioritization
- Required: No
- Constraints: DEFAULT 0.5

#### Indices:

- **idx_session_id**: Index for fast session-based queries
- **idx_timestamp**: Index for chronological queries
- **idx_importance**: Index for priority-based retrieval

## Usage Examples

### Inserting a conversation:
```sql
INSERT INTO conversations (
    session_id,
    user_message,
    assistant_response,
    metadata,
    importance
) VALUES (
    'session-123',
    'How do I create a new page in Notion?',
    'To create a new page in Notion, you can...',
    '{"tool_used": "create_content", "confidence": 0.95}',
    0.8
);
```

### Retrieving recent conversations:
```sql
SELECT * FROM conversations 
WHERE session_id = 'session-123'
ORDER BY timestamp DESC
LIMIT 10;
```

### Finding important interactions:
```sql
SELECT * FROM conversations
WHERE importance > 0.7
ORDER BY timestamp DESC;
```

## Integration with AgentBuilder

The database node in your workflow should be configured with:
1. **db_type**: Your database type (sqlite, postgresql, mysql)
2. **connection_string**: Path or connection URL to your database
3. **operation**: Usually "insert" for storing conversations
4. **query**: The INSERT statement with placeholders

### Example Database Node Configuration:
```json
{
  "db_type": "sqlite",
  "connection_string": "storage/conversations.db",
  "operation": "insert",
  "query": "INSERT INTO conversations (...) VALUES (...)"
}
```
