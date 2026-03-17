#!/usr/bin/env python3
"""
Database Configuration API
==========================
FastAPI endpoints for database configuration and management in AgentBuilder.
Provides connection testing, schema validation, and provider management.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Any, Optional, Union
import json
import asyncio
import logging
from pathlib import Path
import sqlite3
import traceback
from datetime import datetime

# Database connection imports
try:
    import psycopg2
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False

try:
    import pymysql
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

router = APIRouter(prefix="/api/database", tags=["database"])
logger = logging.getLogger(__name__)

# Pydantic models
class DatabaseProviderConfig(BaseModel):
    provider: str
    enabled: bool
    connection_string: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schema_type: Optional[str] = "standard"
    auto_create_schema: Optional[bool] = True
    timeout: Optional[int] = 30
    max_connections: Optional[int] = 10
    ssl: Optional[bool] = False
    file_path: Optional[str] = None
    custom_options: Optional[Dict[str, Any]] = None

class DatabaseTestRequest(BaseModel):
    provider: str
    config: DatabaseProviderConfig

class DatabaseProvidersRequest(BaseModel):
    providers: List[DatabaseProviderConfig]

class SchemaSetupRequest(BaseModel):
    provider: str
    config: DatabaseProviderConfig
    schema_type: str = "standard"

# Schema templates
SCHEMA_TEMPLATES = {
    "minimal": {
        "conversations": """
            CREATE TABLE conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_message TEXT,
                assistant_response TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """,
        "indices": [
            "CREATE INDEX idx_session_id ON conversations(session_id)",
            "CREATE INDEX idx_timestamp ON conversations(timestamp)"
        ]
    },
    "standard": {
        "conversations": """
            CREATE TABLE conversations (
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
        "sessions": """
            CREATE TABLE sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                agent_id TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """,
        "analytics": """
            CREATE TABLE analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                tool_used TEXT,
                execution_time REAL,
                tokens_used INTEGER,
                cost REAL,
                success BOOLEAN,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """,
        "indices": [
            "CREATE INDEX idx_conversations_session_id ON conversations(session_id)",
            "CREATE INDEX idx_conversations_timestamp ON conversations(timestamp)",
            "CREATE INDEX idx_conversations_importance ON conversations(importance)",
            "CREATE INDEX idx_sessions_user_id ON sessions(user_id)",
            "CREATE INDEX idx_analytics_session_id ON analytics(session_id)",
            "CREATE INDEX idx_analytics_timestamp ON analytics(timestamp)"
        ]
    },
    "advanced": {
        "conversations": """
            CREATE TABLE conversations (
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
                user_feedback INTEGER
            )
        """,
        "sessions": """
            CREATE TABLE sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                agent_id TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,
                total_messages INTEGER DEFAULT 0,
                avg_response_time REAL,
                satisfaction_score REAL
            )
        """,
        "analytics": """
            CREATE TABLE analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                tool_used TEXT,
                execution_time REAL,
                tokens_used INTEGER,
                cost REAL,
                success BOOLEAN,
                error_message TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """,
        "embeddings": """
            CREATE TABLE embeddings (
                id TEXT PRIMARY KEY,
                content_hash TEXT,
                embedding_vector BLOB,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """,
        "performance_metrics": """
            CREATE TABLE performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT NOT NULL,
                metric_value REAL,
                tags TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """,
        "indices": [
            "CREATE INDEX idx_conversations_session_id ON conversations(session_id)",
            "CREATE INDEX idx_conversations_timestamp ON conversations(timestamp)",
            "CREATE INDEX idx_conversations_importance ON conversations(importance)",
            "CREATE INDEX idx_conversations_quality ON conversations(response_quality)",
            "CREATE INDEX idx_sessions_user_id ON sessions(user_id)",
            "CREATE INDEX idx_sessions_updated ON sessions(updated_at)",
            "CREATE INDEX idx_analytics_session_id ON analytics(session_id)",
            "CREATE INDEX idx_analytics_timestamp ON analytics(timestamp)",
            "CREATE INDEX idx_embeddings_hash ON embeddings(content_hash)",
            "CREATE INDEX idx_performance_timestamp ON performance_metrics(timestamp)"
        ]
    }
}

class DatabaseManager:
    """Handles database operations and testing"""
    
    @staticmethod
    def build_connection_string(config: DatabaseProviderConfig) -> str:
        """Build connection string from config"""
        if config.connection_string:
            return config.connection_string
            
        if config.provider == "sqlite":
            return f"sqlite:///{config.file_path}"
        elif config.provider == "postgresql":
            return f"postgresql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
        elif config.provider == "mysql":
            return f"mysql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
        else:
            raise ValueError(f"Unknown provider: {config.provider}")

    @staticmethod
    async def test_connection(config: DatabaseProviderConfig) -> Dict[str, Any]:
        """Test database connection and return status"""
        try:
            if config.provider == "sqlite":
                return await DatabaseManager._test_sqlite(config)
            elif config.provider == "postgresql":
                return await DatabaseManager._test_postgresql(config)
            elif config.provider == "mysql":
                return await DatabaseManager._test_mysql(config)
            else:
                return {
                    "success": False,
                    "message": f"Provider {config.provider} not supported"
                }
        except Exception as e:
            logger.error(f"Database test failed: {e}")
            return {
                "success": False,
                "message": f"Connection test failed: {str(e)}"
            }

    @staticmethod
    async def _test_sqlite(config: DatabaseProviderConfig) -> Dict[str, Any]:
        """Test SQLite connection"""
        try:
            db_path = config.file_path or "test.db"
            
            # Ensure directory exists
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Test connection
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT sqlite_version()")
            version = cursor.fetchone()[0]
            
            # Check if schema exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='conversations'")
            schema_valid = cursor.fetchone() is not None
            
            conn.close()
            
            return {
                "success": True,
                "message": f"SQLite connection successful (version {version})",
                "schema_valid": schema_valid,
                "database_path": str(Path(db_path).absolute())
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"SQLite connection failed: {str(e)}"
            }

    @staticmethod
    async def _test_postgresql(config: DatabaseProviderConfig) -> Dict[str, Any]:
        """Test PostgreSQL connection"""
        if not POSTGRESQL_AVAILABLE:
            return {
                "success": False,
                "message": "PostgreSQL driver not available. Install psycopg2-binary."
            }
        
        try:
            import psycopg2
            conn = psycopg2.connect(
                host=config.host,
                port=config.port,
                database=config.database,
                user=config.username,
                password=config.password,
                connect_timeout=config.timeout or 30
            )
            cursor = conn.cursor()
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
            
            # Check schema
            cursor.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_name = 'conversations' AND table_schema = 'public'
            """)
            schema_valid = cursor.fetchone() is not None
            
            conn.close()
            
            return {
                "success": True,
                "message": f"PostgreSQL connection successful",
                "schema_valid": schema_valid,
                "version": version[:50]  # Truncate long version strings
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"PostgreSQL connection failed: {str(e)}"
            }

    @staticmethod
    async def _test_mysql(config: DatabaseProviderConfig) -> Dict[str, Any]:
        """Test MySQL connection"""
        if not MYSQL_AVAILABLE:
            return {
                "success": False,
                "message": "MySQL driver not available. Install PyMySQL."
            }
        
        try:
            import pymysql
            conn = pymysql.connect(
                host=config.host,
                port=config.port,
                database=config.database,
                user=config.username,
                password=config.password,
                connect_timeout=config.timeout or 30
            )
            cursor = conn.cursor()
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            
            # Check schema
            cursor.execute("SHOW TABLES LIKE 'conversations'")
            schema_valid = cursor.fetchone() is not None
            
            conn.close()
            
            return {
                "success": True,
                "message": f"MySQL connection successful",
                "schema_valid": schema_valid,
                "version": version
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"MySQL connection failed: {str(e)}"
            }

    @staticmethod
    async def setup_schema(config: DatabaseProviderConfig, schema_type: str = "standard") -> Dict[str, Any]:
        """Create database schema"""
        try:
            if config.provider == "sqlite":
                return await DatabaseManager._setup_sqlite_schema(config, schema_type)
            elif config.provider == "postgresql":
                return await DatabaseManager._setup_postgresql_schema(config, schema_type)
            elif config.provider == "mysql":
                return await DatabaseManager._setup_mysql_schema(config, schema_type)
            else:
                return {
                    "success": False,
                    "message": f"Schema setup not supported for {config.provider}"
                }
        except Exception as e:
            logger.error(f"Schema setup failed: {e}")
            return {
                "success": False,
                "message": f"Schema setup failed: {str(e)}"
            }

    @staticmethod
    async def _setup_sqlite_schema(config: DatabaseProviderConfig, schema_type: str) -> Dict[str, Any]:
        """Setup SQLite schema"""
        try:
            db_path = config.file_path or "conversations.db"
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            
            schema = SCHEMA_TEMPLATES.get(schema_type, SCHEMA_TEMPLATES["standard"])
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            tables_created = []
            indices_created = []
            
            # Create tables
            for table_name, create_sql in schema.items():
                if table_name != "indices":
                    cursor.execute(create_sql)
                    tables_created.append(table_name)
            
            # Create indices
            for index_sql in schema.get("indices", []):
                cursor.execute(index_sql)
                indices_created.append(index_sql.split()[-1])  # Extract index name
            
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "message": f"SQLite schema created successfully",
                "tables_created": tables_created,
                "indices_created": indices_created,
                "schema_type": schema_type
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"SQLite schema setup failed: {str(e)}"
            }

    @staticmethod
    async def _setup_postgresql_schema(config: DatabaseProviderConfig, schema_type: str) -> Dict[str, Any]:
        """Setup PostgreSQL schema"""
        # Similar implementation for PostgreSQL
        # Would convert SQLite schema to PostgreSQL syntax
        return {
            "success": False,
            "message": "PostgreSQL schema setup not yet implemented"
        }

    @staticmethod
    async def _setup_mysql_schema(config: DatabaseProviderConfig, schema_type: str) -> Dict[str, Any]:
        """Setup MySQL schema"""
        # Similar implementation for MySQL
        # Would convert SQLite schema to MySQL syntax
        return {
            "success": False,
            "message": "MySQL schema setup not yet implemented"
        }

# Configuration storage
CONFIG_FILE = Path("storage/database_configs.json")

def load_database_configs() -> Dict[str, DatabaseProviderConfig]:
    """Load database configurations from file"""
    try:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                return {
                    name: DatabaseProviderConfig(**config) 
                    for name, config in data.items()
                }
    except Exception as e:
        logger.error(f"Failed to load database configs: {e}")
    
    return {}

def save_database_configs(configs: Dict[str, DatabaseProviderConfig]):
    """Save database configurations to file"""
    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, 'w') as f:
            json.dump({
                name: config.dict() 
                for name, config in configs.items()
            }, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save database configs: {e}")
        raise HTTPException(status_code=500, detail="Failed to save configuration")

# API Endpoints

@router.get("/providers")
async def get_database_providers():
    """Get all configured database providers"""
    try:
        configs = load_database_configs()
        return {
            "providers": list(configs.values()),
            "available_drivers": {
                "postgresql": POSTGRESQL_AVAILABLE,
                "mysql": MYSQL_AVAILABLE,
                "sqlite": True
            }
        }
    except Exception as e:
        logger.error(f"Failed to get providers: {e}")
        raise HTTPException(status_code=500, detail="Failed to load providers")

@router.post("/providers")
async def save_database_providers(request: DatabaseProvidersRequest):
    """Save database provider configurations"""
    try:
        configs = {
            config.provider: config 
            for config in request.providers
        }
        save_database_configs(configs)
        return {"message": "Database configurations saved successfully"}
    except Exception as e:
        logger.error(f"Failed to save providers: {e}")
        raise HTTPException(status_code=500, detail="Failed to save providers")

@router.post("/test")
async def test_database_connection(request: DatabaseTestRequest):
    """Test database connection"""
    try:
        result = await DatabaseManager.test_connection(request.config)
        return result
    except Exception as e:
        logger.error(f"Database test failed: {e}")
        return {
            "success": False,
            "message": f"Test failed: {str(e)}"
        }

@router.post("/setup-schema")
async def setup_database_schema(request: SchemaSetupRequest):
    """Setup database schema"""
    try:
        result = await DatabaseManager.setup_schema(request.config, request.schema_type)
        return result
    except Exception as e:
        logger.error(f"Schema setup failed: {e}")
        return {
            "success": False,
            "message": f"Schema setup failed: {str(e)}"
        }

@router.get("/health")
async def get_database_health():
    """Get database health and statistics"""
    try:
        configs = load_database_configs()
        health_data = {}
        
        for name, config in configs.items():
            if config.enabled:
                test_result = await DatabaseManager.test_connection(config)
                health_data[name] = {
                    "connection_status": "connected" if test_result["success"] else "error",
                    "message": test_result.get("message", ""),
                    "last_checked": datetime.now().isoformat()
                }
        
        return {
            "health": health_data,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")

@router.get("/stats")
async def get_database_stats():
    """Get database usage statistics"""
    try:
        # This would query actual databases for statistics
        # For now, return mock data
        return {
            "stats": {
                "sqlite": {
                    "total_connections": 42,
                    "total_queries": 1337,
                    "avg_response_time": 12.5
                },
                "postgresql": {
                    "total_connections": 156,
                    "total_queries": 5432,
                    "avg_response_time": 8.3
                }
            }
        }
    except Exception as e:
        logger.error(f"Stats retrieval failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")

@router.get("/presets")
async def get_database_presets():
    """Get pre-configured database node templates"""
    try:
        # Load presets from the frontend integration files we created
        presets_file = Path("frontend_integration/database_node_presets.json")
        if presets_file.exists():
            with open(presets_file, 'r') as f:
                presets = json.load(f)
            return {"presets": presets}
        
        # Return default presets if file doesn't exist
        return {
            "presets": {
                "conversation_storage_sqlite": {
                    "name": "Conversation Storage (SQLite)",
                    "description": "Store user-agent conversations locally",
                    "icon": "💬",
                    "config": {
                        "db_type": "sqlite",
                        "connection_string": "storage/conversations.db",
                        "schema_type": "standard"
                    }
                }
            }
        }
    except Exception as e:
        logger.error(f"Failed to get presets: {e}")
        raise HTTPException(status_code=500, detail="Failed to load presets")

@router.get("/schemas")
async def get_available_schemas():
    """Get available database schema templates"""
    return {
        "schemas": {
            name: {
                "name": name.title(),
                "description": f"{name.title()} schema template",
                "tables": list(schema.keys()),
                "complexity": name
            }
            for name, schema in SCHEMA_TEMPLATES.items()
        }
    }