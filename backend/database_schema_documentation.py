#!/usr/bin/env python3
"""
Database Schema Documentation and Setup Helper
===============================================
This script provides database schema documentation and helps users
set up their database for conversation storage in AgentBuilder.
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional
import sys


class DatabaseSchemaManager:
    """Manages database schema for AgentBuilder conversation storage"""
    
    # Core schema definition
    CONVERSATION_SCHEMA = {
        "table_name": "conversations",
        "columns": [
            {
                "name": "id",
                "type": "INTEGER",
                "constraints": "PRIMARY KEY AUTOINCREMENT",
                "description": "Unique identifier for each conversation entry",
                "required": True
            },
            {
                "name": "session_id",
                "type": "TEXT",
                "constraints": "NOT NULL",
                "description": "Session identifier to group related conversations",
                "required": True
            },
            {
                "name": "user_message",
                "type": "TEXT",
                "constraints": "",
                "description": "The user's input message",
                "required": False
            },
            {
                "name": "assistant_response",
                "type": "TEXT",
                "constraints": "",
                "description": "The AI assistant's response",
                "required": False
            },
            {
                "name": "metadata",
                "type": "TEXT",
                "constraints": "",
                "description": "JSON string containing additional context (tool_used, confidence, etc.)",
                "required": False,
                "json_structure": {
                    "agent_id": "string",
                    "tool_used": "string",
                    "confidence": "float",
                    "reasoning_steps": "array",
                    "memory_references": "array",
                    "execution_time": "float"
                }
            },
            {
                "name": "timestamp",
                "type": "DATETIME",
                "constraints": "DEFAULT CURRENT_TIMESTAMP",
                "description": "When the conversation occurred",
                "required": False
            },
            {
                "name": "embedding_id",
                "type": "TEXT",
                "constraints": "",
                "description": "Reference to vector embedding if stored separately",
                "required": False
            },
            {
                "name": "importance",
                "type": "REAL",
                "constraints": "DEFAULT 0.5",
                "description": "Importance score (0.0-1.0) for memory prioritization",
                "required": False
            }
        ],
        "indices": [
            {
                "name": "idx_session_id",
                "column": "session_id",
                "description": "Index for fast session-based queries"
            },
            {
                "name": "idx_timestamp",
                "column": "timestamp",
                "description": "Index for chronological queries"
            },
            {
                "name": "idx_importance",
                "column": "importance",
                "description": "Index for priority-based retrieval"
            }
        ]
    }
    
    # Alternative schemas for different use cases
    ALTERNATIVE_SCHEMAS = {
        "minimal": {
            "description": "Minimal schema for basic conversation storage",
            "columns": ["id", "session_id", "user_message", "assistant_response", "timestamp"]
        },
        "extended": {
            "description": "Extended schema with additional analytics fields",
            "additional_columns": [
                {
                    "name": "user_id",
                    "type": "TEXT",
                    "description": "User identifier for multi-user systems"
                },
                {
                    "name": "workflow_id",
                    "type": "TEXT",
                    "description": "Which workflow was used"
                },
                {
                    "name": "tokens_used",
                    "type": "INTEGER",
                    "description": "Number of tokens consumed"
                },
                {
                    "name": "cost",
                    "type": "REAL",
                    "description": "Cost of the interaction"
                },
                {
                    "name": "error_message",
                    "type": "TEXT",
                    "description": "Error details if any"
                }
            ]
        }
    }
    
    @classmethod
    def generate_sql_schema(cls, dialect: str = "sqlite", schema_type: str = "standard") -> str:
        """Generate SQL CREATE TABLE statement for different SQL dialects"""
        
        if schema_type == "minimal":
            columns = [col for col in cls.CONVERSATION_SCHEMA["columns"] 
                      if col["name"] in cls.ALTERNATIVE_SCHEMAS["minimal"]["columns"]]
        else:
            columns = cls.CONVERSATION_SCHEMA["columns"]
        
        if dialect == "sqlite":
            return cls._generate_sqlite_schema(columns)
        elif dialect == "postgresql":
            return cls._generate_postgresql_schema(columns)
        elif dialect == "mysql":
            return cls._generate_mysql_schema(columns)
        else:
            raise ValueError(f"Unsupported dialect: {dialect}")
    
    @classmethod
    def _generate_sqlite_schema(cls, columns: List[Dict]) -> str:
        """Generate SQLite schema"""
        sql = "CREATE TABLE IF NOT EXISTS conversations (\n"
        
        column_defs = []
        for col in columns:
            col_def = f"    {col['name']} {col['type']}"
            if col.get('constraints'):
                col_def += f" {col['constraints']}"
            column_defs.append(col_def)
        
        sql += ",\n".join(column_defs)
        sql += "\n);\n\n"
        
        # Add indices
        for idx in cls.CONVERSATION_SCHEMA["indices"]:
            sql += f"CREATE INDEX IF NOT EXISTS {idx['name']} ON conversations({idx['column']});\n"
        
        return sql
    
    @classmethod
    def _generate_postgresql_schema(cls, columns: List[Dict]) -> str:
        """Generate PostgreSQL schema"""
        sql = "CREATE TABLE IF NOT EXISTS conversations (\n"
        
        column_defs = []
        for col in columns:
            # Map SQLite types to PostgreSQL
            pg_type = col['type']
            if pg_type == "INTEGER" and "PRIMARY KEY" in col.get('constraints', ''):
                pg_type = "SERIAL PRIMARY KEY"
                constraints = col['constraints'].replace("PRIMARY KEY AUTOINCREMENT", "")
            elif pg_type == "TEXT":
                pg_type = "VARCHAR(65535)"
            elif pg_type == "REAL":
                pg_type = "FLOAT"
            elif pg_type == "DATETIME":
                pg_type = "TIMESTAMP"
                constraints = col.get('constraints', '').replace('CURRENT_TIMESTAMP', 'CURRENT_TIMESTAMP')
            else:
                constraints = col.get('constraints', '')
            
            col_def = f"    {col['name']} {pg_type}"
            if constraints and "PRIMARY KEY" not in pg_type:
                col_def += f" {constraints}"
            column_defs.append(col_def)
        
        sql += ",\n".join(column_defs)
        sql += "\n);\n\n"
        
        # Add indices
        for idx in cls.CONVERSATION_SCHEMA["indices"]:
            sql += f"CREATE INDEX IF NOT EXISTS {idx['name']} ON conversations({idx['column']});\n"
        
        return sql
    
    @classmethod
    def _generate_mysql_schema(cls, columns: List[Dict]) -> str:
        """Generate MySQL schema"""
        sql = "CREATE TABLE IF NOT EXISTS conversations (\n"
        
        column_defs = []
        for col in columns:
            # Map SQLite types to MySQL
            mysql_type = col['type']
            if mysql_type == "INTEGER" and "PRIMARY KEY" in col.get('constraints', ''):
                mysql_type = "INT AUTO_INCREMENT PRIMARY KEY"
                constraints = ""
            elif mysql_type == "TEXT":
                mysql_type = "TEXT"
            elif mysql_type == "REAL":
                mysql_type = "FLOAT"
            elif mysql_type == "DATETIME":
                mysql_type = "DATETIME"
                constraints = col.get('constraints', '').replace('CURRENT_TIMESTAMP', 'CURRENT_TIMESTAMP')
            else:
                constraints = col.get('constraints', '')
            
            col_def = f"    {col['name']} {mysql_type}"
            if constraints and "PRIMARY KEY" not in mysql_type:
                col_def += f" {constraints}"
            column_defs.append(col_def)
        
        sql += ",\n".join(column_defs)
        sql += "\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n\n"
        
        # Add indices
        for idx in cls.CONVERSATION_SCHEMA["indices"]:
            sql += f"CREATE INDEX {idx['name']} ON conversations({idx['column']});\n"
        
        return sql
    
    @classmethod
    def generate_documentation(cls) -> str:
        """Generate human-readable documentation"""
        doc = """
# AgentBuilder Database Schema Documentation
=============================================

## Overview
The AgentBuilder system stores conversation history and metadata in a database
to enable memory persistence, analytics, and conversation tracking.

## Core Table: conversations

### Purpose
Stores all user-agent interactions with full context and metadata.

### Schema Details
"""
        
        # Add column documentation
        doc += "\n#### Columns:\n\n"
        for col in cls.CONVERSATION_SCHEMA["columns"]:
            doc += f"**{col['name']}** ({col['type']})\n"
            doc += f"- Description: {col['description']}\n"
            doc += f"- Required: {'Yes' if col['required'] else 'No'}\n"
            if col.get('constraints'):
                doc += f"- Constraints: {col['constraints']}\n"
            if col.get('json_structure'):
                doc += f"- JSON Structure:\n```json\n{json.dumps(col['json_structure'], indent=2)}\n```\n"
            doc += "\n"
        
        # Add index documentation
        doc += "#### Indices:\n\n"
        for idx in cls.CONVERSATION_SCHEMA["indices"]:
            doc += f"- **{idx['name']}**: {idx['description']}\n"
        
        # Add usage examples
        doc += """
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
"""
        
        return doc
    
    @classmethod
    def validate_existing_database(cls, connection_string: str, db_type: str = "sqlite") -> Dict:
        """Validate if an existing database has the required schema"""
        result = {
            "valid": False,
            "missing_columns": [],
            "extra_columns": [],
            "suggestions": []
        }
        
        try:
            if db_type == "sqlite":
                conn = sqlite3.connect(connection_string)
                cursor = conn.cursor()
                
                # Check if table exists
                cursor.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name='conversations'
                """)
                
                if not cursor.fetchone():
                    result["suggestions"].append("Table 'conversations' does not exist. Run the CREATE TABLE statement.")
                    return result
                
                # Get existing columns
                cursor.execute("PRAGMA table_info(conversations)")
                existing_columns = {row[1]: row[2] for row in cursor.fetchall()}
                
                # Check required columns
                required_columns = {col["name"]: col["type"] 
                                  for col in cls.CONVERSATION_SCHEMA["columns"] 
                                  if col.get("required", False)}
                
                for col_name, col_type in required_columns.items():
                    if col_name not in existing_columns:
                        result["missing_columns"].append(col_name)
                
                # Check for extra columns (informational)
                schema_columns = {col["name"] for col in cls.CONVERSATION_SCHEMA["columns"]}
                for col_name in existing_columns:
                    if col_name not in schema_columns:
                        result["extra_columns"].append(col_name)
                
                if not result["missing_columns"]:
                    result["valid"] = True
                    result["suggestions"].append("Database schema is compatible!")
                else:
                    result["suggestions"].append(f"Add missing columns: {', '.join(result['missing_columns'])}")
                
                conn.close()
                
            else:
                result["suggestions"].append(f"Validation for {db_type} not yet implemented")
                
        except Exception as e:
            result["error"] = str(e)
            result["suggestions"].append(f"Error connecting to database: {e}")
        
        return result


def main():
    """Main function to generate schema documentation and SQL"""
    
    print("=" * 60)
    print("AgentBuilder Database Schema Documentation")
    print("=" * 60)
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1]
    else:
        command = "help"
    
    if command == "help":
        print("""
Usage: python database_schema_documentation.py [command] [options]

Commands:
  generate-sql [dialect] [type]  - Generate SQL schema
                                   dialect: sqlite, postgresql, mysql (default: sqlite)
                                   type: standard, minimal, extended (default: standard)
  
  validate [db_path]             - Validate existing database
  
  documentation                  - Generate full documentation
  
  save-all                      - Save all schemas and documentation

Examples:
  python database_schema_documentation.py generate-sql sqlite standard
  python database_schema_documentation.py validate storage/conversations.db
  python database_schema_documentation.py documentation
""")
    
    elif command == "generate-sql":
        dialect = sys.argv[2] if len(sys.argv) > 2 else "sqlite"
        schema_type = sys.argv[3] if len(sys.argv) > 3 else "standard"
        
        sql = DatabaseSchemaManager.generate_sql_schema(dialect, schema_type)
        print(f"\n{dialect.upper()} Schema ({schema_type}):\n")
        print(sql)
        
        # Save to file
        filename = f"schema_{dialect}_{schema_type}.sql"
        Path(filename).write_text(sql)
        print(f"\n✅ Schema saved to: {filename}")
    
    elif command == "validate":
        if len(sys.argv) < 3:
            print("❌ Please provide database path")
            return
        
        db_path = sys.argv[2]
        result = DatabaseSchemaManager.validate_existing_database(db_path)
        
        print(f"\nValidation Results for: {db_path}")
        print("-" * 40)
        print(f"Valid: {'✅' if result['valid'] else '❌'}")
        
        if result.get('missing_columns'):
            print(f"Missing columns: {', '.join(result['missing_columns'])}")
        
        if result.get('extra_columns'):
            print(f"Extra columns: {', '.join(result['extra_columns'])}")
        
        for suggestion in result.get('suggestions', []):
            print(f"  → {suggestion}")
    
    elif command == "documentation":
        doc = DatabaseSchemaManager.generate_documentation()
        print(doc)
        
        # Save to file
        Path("DATABASE_SCHEMA.md").write_text(doc)
        print("\n✅ Documentation saved to: DATABASE_SCHEMA.md")
    
    elif command == "save-all":
        print("\nGenerating all schemas and documentation...")
        
        # Create schemas directory
        Path("schemas").mkdir(exist_ok=True)
        
        # Generate SQL for all dialects
        for dialect in ["sqlite", "postgresql", "mysql"]:
            for schema_type in ["standard", "minimal"]:
                sql = DatabaseSchemaManager.generate_sql_schema(dialect, schema_type)
                filename = f"schemas/schema_{dialect}_{schema_type}.sql"
                Path(filename).write_text(sql)
                print(f"✅ {filename}")
        
        # Generate documentation
        doc = DatabaseSchemaManager.generate_documentation()
        Path("schemas/DATABASE_SCHEMA.md").write_text(doc)
        print("✅ schemas/DATABASE_SCHEMA.md")
        
        # Generate JSON schema for APIs
        json_schema = {
            "conversation_schema": DatabaseSchemaManager.CONVERSATION_SCHEMA,
            "alternative_schemas": DatabaseSchemaManager.ALTERNATIVE_SCHEMAS
        }
        Path("schemas/schema.json").write_text(json.dumps(json_schema, indent=2))
        print("✅ schemas/schema.json")
        
        print("\n✅ All schemas and documentation generated in 'schemas/' directory")


if __name__ == "__main__":
    main()