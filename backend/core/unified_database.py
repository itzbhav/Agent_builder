"""
Unified Database Operations
===========================
Consolidated database functionality to eliminate redundancy across SQLite connections,
table creation patterns, and provider configuration loading.

This module provides:
- Unified SQLite connection management with context managers
- Centralized table creation with schema templates
- Provider configuration loading with caching
- Database connection testing utilities
"""

import sqlite3
import json
import logging
from typing import Dict, Any, List, Optional, Union, ContextManager
from pathlib import Path
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime
from dataclasses import dataclass
from enum import Enum


class DatabaseProvider(Enum):
    """Supported database providers"""
    SQLITE = "sqlite"
    POSTGRESQL = "postgresql" 
    MYSQL = "mysql"


class SchemaType(Enum):
    """Available schema types"""
    MINIMAL = "minimal"
    STANDARD = "standard"
    ADVANCED = "advanced"


@dataclass
class DatabaseConfig:
    """Database configuration with provider-specific settings"""
    provider: DatabaseProvider
    enabled: bool = True
    file_path: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schema_type: SchemaType = SchemaType.STANDARD
    auto_create_schema: bool = True
    timeout: int = 30
    max_connections: int = 10
    ssl: bool = False
    custom_options: Optional[Dict[str, Any]] = None


class UnifiedDatabaseManager:
    """
    Unified database operations manager that eliminates redundancy
    across SQLite connections, schema creation, and configuration loading.
    """
    
    def __init__(self, config_file: str = "storage/database_configs.json"):
        self.config_file = Path(config_file)
        self.logger = logging.getLogger(f"database.unified")
        self._config_cache: Dict[str, DatabaseConfig] = {}
        self._schema_cache: Dict[str, Dict[str, str]] = {}
        
        # Load schema templates once
        self._load_schema_templates()
    
    def _load_schema_templates(self):
        """Load all schema templates into memory to avoid duplication"""
        self.SCHEMA_TEMPLATES = {
            SchemaType.MINIMAL: {
                "conversations": """
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        user_message TEXT,
                        assistant_response TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """,
                "analytics": """
                    CREATE TABLE IF NOT EXISTS analytics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        action TEXT,
                        success BOOLEAN,
                        execution_time REAL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """,
                "indices": [
                    "CREATE INDEX IF NOT EXISTS idx_session_id ON conversations(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_session ON analytics(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_timestamp ON analytics(timestamp)"
                ]
            },
            SchemaType.STANDARD: {
                "conversations": """
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        user_message TEXT,
                        assistant_response TEXT,
                        metadata TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        embedding_id TEXT,
                        importance REAL DEFAULT 0.5
                    )
                """,
                "analytics": """
                    CREATE TABLE IF NOT EXISTS analytics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        tool_used TEXT,
                        execution_time REAL,
                        tokens_used INTEGER,
                        cost REAL,
                        success BOOLEAN,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        action TEXT,
                        user_id TEXT,
                        metadata TEXT
                    )
                """,
                "sessions": """
                    CREATE TABLE IF NOT EXISTS sessions (
                        id TEXT PRIMARY KEY,
                        user_id TEXT,
                        agent_id TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                        metadata TEXT
                    )
                """,
                "indices": [
                    "CREATE INDEX IF NOT EXISTS idx_session_id ON conversations(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_importance ON conversations(importance)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_session ON analytics(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_timestamp ON analytics(timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)"
                ]
            },
            SchemaType.ADVANCED: {
                "conversations": """
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        user_message TEXT,
                        assistant_response TEXT,
                        metadata TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        embedding_id TEXT,
                        importance REAL DEFAULT 0.5,
                        tool_confidence REAL,
                        response_quality REAL,
                        user_feedback INTEGER,
                        context_length INTEGER,
                        model_used TEXT
                    )
                """,
                "analytics": """
                    CREATE TABLE IF NOT EXISTS analytics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        tool_used TEXT,
                        execution_time REAL,
                        tokens_used INTEGER,
                        cost REAL,
                        success BOOLEAN,
                        error_message TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        action TEXT,
                        user_id TEXT,
                        metadata TEXT,
                        model_performance REAL,
                        resource_usage TEXT
                    )
                """,
                "sessions": """
                    CREATE TABLE IF NOT EXISTS sessions (
                        id TEXT PRIMARY KEY,
                        user_id TEXT,
                        agent_id TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                        metadata TEXT,
                        total_interactions INTEGER DEFAULT 0,
                        total_cost REAL DEFAULT 0.0,
                        status TEXT DEFAULT 'active'
                    )
                """,
                "indices": [
                    "CREATE INDEX IF NOT EXISTS idx_session_id ON conversations(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp)", 
                    "CREATE INDEX IF NOT EXISTS idx_importance ON conversations(importance)",
                    "CREATE INDEX IF NOT EXISTS idx_quality ON conversations(response_quality)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_session ON analytics(session_id)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_timestamp ON analytics(timestamp)",
                    "CREATE INDEX IF NOT EXISTS idx_analytics_tool ON analytics(tool_used)",
                    "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)",
                    "CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status)"
                ]
            }
        }

    @contextmanager
    def get_sqlite_connection(self, db_path: str = None, 
                             config: Optional[DatabaseConfig] = None) -> sqlite3.Connection:
        """
        Unified SQLite connection context manager.
        Eliminates the repeated sqlite3.connect() patterns across the codebase.
        
        Args:
            db_path: Path to SQLite database file
            config: Database configuration (optional, will use file_path if provided)
        
        Returns:
            sqlite3.Connection: Database connection with proper setup
        """
        if config and config.file_path:
            db_path = config.file_path
        elif not db_path:
            db_path = "storage/conversations.db"
            
        # Ensure directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        conn = None
        try:
            conn = sqlite3.connect(
                db_path,
                timeout=config.timeout if config else 30,
                isolation_level=None  # Autocommit mode
            )
            conn.row_factory = sqlite3.Row  # Enable dict-like row access
            
            self.logger.debug(f"SQLite connection established to: {db_path}")
            yield conn
            
        except Exception as e:
            self.logger.error(f"SQLite connection failed: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
                self.logger.debug(f"SQLite connection closed: {db_path}")

    async def test_connection(self, config: DatabaseConfig) -> Dict[str, Any]:
        """
        Unified database connection testing.
        Eliminates duplicate connection test logic across files.
        
        Args:
            config: Database configuration to test
            
        Returns:
            Dict with test results: success, message, schema_valid, etc.
        """
        try:
            if config.provider == DatabaseProvider.SQLITE:
                return await self._test_sqlite_connection(config)
            elif config.provider == DatabaseProvider.POSTGRESQL:
                return await self._test_postgresql_connection(config)
            elif config.provider == DatabaseProvider.MYSQL:
                return await self._test_mysql_connection(config)
            else:
                return {
                    "success": False,
                    "message": f"Provider {config.provider.value} not supported"
                }
        except Exception as e:
            self.logger.error(f"Database test failed: {e}")
            return {
                "success": False,
                "message": f"Connection test failed: {str(e)}"
            }

    async def _test_sqlite_connection(self, config: DatabaseConfig) -> Dict[str, Any]:
        """Test SQLite connection with unified logic"""
        try:
            with self.get_sqlite_connection(config=config) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT sqlite_version()")
                version = cursor.fetchone()[0]
                
                # Check schema validity
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='conversations'")
                schema_valid = cursor.fetchone() is not None
                
                return {
                    "success": True,
                    "message": f"SQLite connection successful (version {version})",
                    "schema_valid": schema_valid,
                    "database_path": str(Path(config.file_path or "storage/conversations.db").absolute())
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"SQLite connection failed: {str(e)}"
            }

    async def _test_postgresql_connection(self, config: DatabaseConfig) -> Dict[str, Any]:
        """Test PostgreSQL connection (placeholder for future implementation)"""
        return {
            "success": False,
            "message": "PostgreSQL testing not yet implemented in unified manager"
        }

    async def _test_mysql_connection(self, config: DatabaseConfig) -> Dict[str, Any]:
        """Test MySQL connection (placeholder for future implementation)"""
        return {
            "success": False,
            "message": "MySQL testing not yet implemented in unified manager"
        }

    def ensure_table_schema(self, cursor: sqlite3.Cursor, table_name: str, 
                           schema_type: SchemaType = SchemaType.STANDARD) -> None:
        """
        Unified table creation with schema templates.
        Eliminates duplicate table creation patterns across the codebase.
        
        Args:
            cursor: Database cursor
            table_name: Name of table to create ('conversations', 'analytics', 'sessions')
            schema_type: Schema complexity level
        """
        schema_templates = self.SCHEMA_TEMPLATES.get(schema_type)
        if not schema_templates:
            raise ValueError(f"Unknown schema type: {schema_type}")
            
        # Create the requested table
        if table_name in schema_templates:
            create_sql = schema_templates[table_name]
            cursor.execute(create_sql)
            self.logger.debug(f"Created/ensured {table_name} table with {schema_type.value} schema")
        else:
            raise ValueError(f"Unknown table: {table_name} for schema {schema_type.value}")
            
        # Create relevant indices
        table_indices = [
            idx for idx in schema_templates.get("indices", [])
            if table_name in idx.lower()
        ]
        
        for index_sql in table_indices:
            cursor.execute(index_sql)
            
        self.logger.debug(f"Created {len(table_indices)} indices for {table_name}")

    def ensure_full_schema(self, cursor: sqlite3.Cursor, 
                          schema_type: SchemaType = SchemaType.STANDARD) -> List[str]:
        """
        Create full database schema with all tables and indices.
        
        Args:
            cursor: Database cursor
            schema_type: Schema complexity level
            
        Returns:
            List of created table names
        """
        schema_templates = self.SCHEMA_TEMPLATES.get(schema_type)
        if not schema_templates:
            raise ValueError(f"Unknown schema type: {schema_type}")
            
        created_tables = []
        
        # Create all tables
        for table_name, create_sql in schema_templates.items():
            if table_name != "indices":
                cursor.execute(create_sql)
                created_tables.append(table_name)
                
        # Create all indices
        for index_sql in schema_templates.get("indices", []):
            cursor.execute(index_sql)
            
        self.logger.info(f"Created full {schema_type.value} schema with tables: {created_tables}")
        return created_tables

    async def load_provider_config(self, provider_name: str) -> Optional[DatabaseConfig]:
        """
        Unified provider configuration loading with caching.
        Eliminates duplicate configuration loading logic across files.
        
        Args:
            provider_name: Name of provider configuration to load
            
        Returns:
            DatabaseConfig or None if not found/disabled
        """
        # Check cache first
        if provider_name in self._config_cache:
            return self._config_cache[provider_name]
            
        try:
            # Handle default SQLite case
            if provider_name == 'sqlite_default' and not self.config_file.exists():
                config = DatabaseConfig(
                    provider=DatabaseProvider.SQLITE,
                    enabled=True,
                    file_path='storage/conversations.db',
                    schema_type=SchemaType.STANDARD
                )
                self._config_cache[provider_name] = config
                return config
            
            # Load from configuration file
            if not self.config_file.exists():
                self.logger.warning(f"Database config file not found: {self.config_file}")
                return None
                
            with open(self.config_file, 'r') as f:
                configs = json.load(f)
                raw_config = configs.get(provider_name)
                
                if not raw_config or not raw_config.get('enabled', False):
                    return None
                    
                # Convert to DatabaseConfig
                config = DatabaseConfig(
                    provider=DatabaseProvider(raw_config['provider']),
                    enabled=raw_config.get('enabled', True),
                    file_path=raw_config.get('file_path'),
                    host=raw_config.get('host'),
                    port=raw_config.get('port'),
                    database=raw_config.get('database'),
                    username=raw_config.get('username'),
                    password=raw_config.get('password'),
                    schema_type=SchemaType(raw_config.get('schema_type', 'standard')),
                    auto_create_schema=raw_config.get('auto_create_schema', True),
                    timeout=raw_config.get('timeout', 30),
                    max_connections=raw_config.get('max_connections', 10),
                    ssl=raw_config.get('ssl', False),
                    custom_options=raw_config.get('custom_options')
                )
                
                # Cache and return
                self._config_cache[provider_name] = config
                return config
                
        except Exception as e:
            self.logger.error(f"Failed to load provider config '{provider_name}': {e}")
            return None

    def get_available_providers(self) -> List[Dict[str, str]]:
        """
        Get list of available database providers for UI selection.
        Unified logic for provider enumeration.
        
        Returns:
            List of provider options: [{"value": name, "label": display_name}, ...]
        """
        providers = []
        
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    configs = json.load(f)
                    for name, config in configs.items():
                        if config.get('enabled', False):
                            provider_type = config.get('provider', '').title()
                            providers.append({
                                "value": name,
                                "label": f"{provider_type} - {name}"
                            })
                            
        except Exception as e:
            self.logger.warning(f"Failed to load provider list: {e}")
            
        # Always include default SQLite option
        if not any(p["value"] == "sqlite_default" for p in providers):
            providers.append({"value": "sqlite_default", "label": "SQLite - Default"})
            
        return providers

    def clear_cache(self):
        """Clear configuration cache to force reload"""
        self._config_cache.clear()
        self.logger.debug("Database configuration cache cleared")

    async def execute_query(self, provider_config: DatabaseConfig, query: str, 
                           params: Optional[Union[tuple, dict]] = None) -> Dict[str, Any]:
        """
        Unified query execution with proper error handling and result formatting.
        
        Args:
            provider_config: Database configuration
            query: SQL query to execute
            params: Query parameters (optional)
            
        Returns:
            Dict with query results: {"success": bool, "data": [...], "affected_rows": int, ...}
        """
        if provider_config.provider != DatabaseProvider.SQLITE:
            return {
                "success": False,
                "error": f"Provider {provider_config.provider.value} not yet supported in unified manager"
            }
            
        try:
            with self.get_sqlite_connection(config=provider_config) as conn:
                cursor = conn.cursor()
                
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                # Determine query type and format response
                query_type = query.strip().upper().split()[0]
                
                if query_type in ['SELECT', 'SHOW', 'DESCRIBE', 'EXPLAIN']:
                    # Read operation
                    results = [dict(row) for row in cursor.fetchall()]
                    return {
                        "success": True,
                        "data": results,
                        "row_count": len(results),
                        "query_type": query_type
                    }
                else:
                    # Write operation
                    affected_rows = cursor.rowcount
                    last_insert_id = cursor.lastrowid if cursor.lastrowid else None
                    
                    conn.commit()
                    
                    return {
                        "success": True,
                        "affected_rows": affected_rows,
                        "last_insert_id": last_insert_id,
                        "query_type": query_type
                    }
                    
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query[:100] + "..." if len(query) > 100 else query
            }


# Global instance for use across the application
unified_db = UnifiedDatabaseManager()


# Utility functions for backwards compatibility
def get_sqlite_connection(db_path: str = None) -> ContextManager[sqlite3.Connection]:
    """Get SQLite connection using unified manager"""
    return unified_db.get_sqlite_connection(db_path)


async def test_database_connection(config: Dict[str, Any]) -> Dict[str, Any]:
    """Test database connection using unified manager"""
    # Convert dict config to DatabaseConfig
    db_config = DatabaseConfig(
        provider=DatabaseProvider(config.get('provider', 'sqlite')),
        enabled=config.get('enabled', True),
        file_path=config.get('file_path'),
        host=config.get('host'),
        port=config.get('port'),
        database=config.get('database'),
        username=config.get('username'),
        password=config.get('password'),
        schema_type=SchemaType(config.get('schema_type', 'standard'))
    )
    
    return await unified_db.test_connection(db_config)


def ensure_conversations_table(cursor: sqlite3.Cursor, schema_type: str = 'standard') -> None:
    """Ensure conversations table exists using unified schema management"""
    schema_enum = SchemaType(schema_type)
    unified_db.ensure_table_schema(cursor, 'conversations', schema_enum)


def ensure_analytics_table(cursor: sqlite3.Cursor) -> None:
    """Ensure analytics table exists using unified schema management"""
    unified_db.ensure_table_schema(cursor, 'analytics', SchemaType.STANDARD)