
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
