CREATE TABLE IF NOT EXISTS conversations (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(65535),
    user_message VARCHAR(65535),
    assistant_response VARCHAR(65535),
    metadata VARCHAR(65535),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    embedding_id VARCHAR(65535) DEFAULT CURRENT_TIMESTAMP,
    importance FLOAT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_session_id ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_importance ON conversations(importance);
