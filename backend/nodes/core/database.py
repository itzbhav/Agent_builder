"""
Core Database Node
==================
Enhanced database integration node with provider management and automatic configuration loading.
Integrates with DatabaseConfiguration system for seamless database operations.
"""

from typing import Dict, Any, List, Optional
import json
import logging
import sqlite3
import os
import asyncio
from pathlib import Path
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig

# Import unified database operations to eliminate redundancy
from core.unified_database import unified_db, DatabaseConfig, DatabaseProvider, SchemaType


class DatabaseNode(BaseNode):
    """Enhanced database query node with provider management"""
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        # Use unified database manager for provider loading
        self._available_providers = unified_db.get_available_providers()
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="database",
            name="Database",
            category=NodeCategory.ACTION,
            description="Execute database queries with automatic provider management",
            icon="🗄️",
            inputs=[
                NodePort(
                    id="data",
                    name="Data",
                    type="object",
                    required=True,
                    description="Data to store or query parameters"
                ),
                NodePort(
                    id="session_context",
                    name="Session Context",
                    type="object",
                    required=False,
                    description="Session information for conversation storage"
                )
            ],
            outputs=[
                NodePort(
                    id="result",
                    name="Result",
                    type="object",
                    description="Query result with metadata"
                ),
                NodePort(
                    id="success",
                    name="Success",
                    type="boolean",
                    description="Operation success status"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error details if operation fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "provider": {
                            "type": "string",
                            "title": "Database Provider",
                            "enum": [p["value"] for p in self._available_providers],
                            "enumNames": [p["label"] for p in self._available_providers],
                            "description": "Select configured database provider",
                            "default": self._available_providers[0]["value"] if self._available_providers else "sqlite_default"
                        },
                        "operation": {
                            "type": "string",
                            "title": "Operation Type",
                            "enum": ["store_conversation", "store_analytics", "custom_query", "insert", "update", "select", "delete"],
                            "enumNames": ["Store Conversation", "Store Analytics", "Custom Query", "Insert", "Update", "Select", "Delete"],
                            "default": "store_conversation",
                            "description": "Type of database operation to perform"
                        },
                        "query": {
                            "type": "string",
                            "title": "SQL Query",
                            "format": "textarea",
                            "description": "SQL query (for custom operations). Use {{variable}} for parameter substitution.",
                            "default": ""
                        },
                        "table_name": {
                            "type": "string",
                            "title": "Table Name",
                            "description": "Target table (auto-selected for conversation/analytics operations)",
                            "default": "conversations"
                        },
                        "auto_create_table": {
                            "type": "boolean",
                            "title": "Auto Create Table",
                            "description": "Automatically create table if it doesn't exist",
                            "default": True
                        },
                        "data_mapping": {
                            "type": "object",
                            "title": "Data Mapping",
                            "description": "Map input data to database columns",
                            "properties": {
                                "session_id": {"type": "string", "default": "{{session_id}}"},
                                "user_message": {"type": "string", "default": "{{user_message}}"},
                                "assistant_response": {"type": "string", "default": "{{assistant_response}}"},
                                "metadata": {"type": "string", "default": "{{metadata}}"},
                                "importance": {"type": "number", "default": 0.5}
                            }
                        },
                        "connection_test": {
                            "type": "boolean",
                            "title": "Test Connection on Start",
                            "description": "Test database connection when workflow starts",
                            "default": True
                        }
                    },
                    "required": ["provider", "operation"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute enhanced database operations with provider integration"""
        self.logger.info(f"Database Node {self.node_id} starting execution")
        
        # Store context for use in other methods
        self.execution_context = context
        
        try:
            # Get inputs
            inputs = context.get('inputs', {})
            data = inputs.get('data', {})
            session_context = inputs.get('session_context', {})
            
            # Also check workflow state and trigger data for additional context
            workflow_state = context.get('workflow_state')
            trigger_data = context.get('trigger_data', {})
            
            # Merge additional context sources if available
            if not session_context and trigger_data:
                session_context = trigger_data
            
            # Extract session info from workflow state if available
            if workflow_state and hasattr(workflow_state, 'variables'):
                variables = workflow_state.variables
                if not session_context.get('session_id') and '_session_id' in variables:
                    session_context['session_id'] = variables['_session_id']
            
            # Get configuration
            provider_name = self.config.get('provider', 'sqlite_default')
            operation = self.config.get('operation', 'store_conversation')
            custom_query = self.config.get('query', '')
            table_name = self.config.get('table_name', 'conversations')
            auto_create = self.config.get('auto_create_table', True)
            # Get data mapping with intelligent defaults
            data_mapping = self.config.get('data_mapping', {})
            
            # If no data mapping is configured, provide smart defaults for conversation storage
            if not data_mapping and operation == 'store_conversation':
                data_mapping = {
                    'session_id': '{{session_id}}',
                    'user_message': '{{user_message}}',
                    'assistant_response': '{{assistant_response}}',
                    'metadata': '{{metadata}}',
                    'importance': 0.5
                }
            
            self.logger.info(f"Database operation: {operation} using provider {provider_name}")
            
            # Load provider configuration
            provider_config = await self.load_provider_config(provider_name)
            if not provider_config:
                return await self.return_error(f"Database provider '{provider_name}' not found or not enabled")
            
            # Test connection if enabled
            if self.config.get('connection_test', True):
                if not await self.test_provider_connection(provider_config):
                    return await self.return_error(f"Database connection test failed for provider '{provider_name}'")
            
            # Execute operation based on type
            if operation == 'store_conversation':
                return await self.store_conversation_data(provider_config, data, session_context, data_mapping, auto_create, trigger_data, context)
            elif operation == 'store_analytics':
                # Pass the full context for analytics to access workflow state
                return await self.store_analytics_data(provider_config, data, session_context, auto_create, context)
            elif operation == 'custom_query':
                return await self.execute_custom_query(provider_config, custom_query, data, table_name)
            elif operation in ['insert', 'update', 'select', 'delete']:
                return await self.execute_standard_operation(provider_config, operation, data, table_name, custom_query)
            else:
                return await self.return_error(f"Unsupported operation: {operation}")
                
        except Exception as e:
            self.logger.error(f"Database execution failed: {e}", exc_info=True)
            return await self.return_error(f"Database execution failed: {str(e)}")
    
    async def load_provider_config(self, provider_name: str) -> Optional[DatabaseConfig]:
        """Load database provider configuration using unified manager"""
        return await unified_db.load_provider_config(provider_name)
    
    async def test_provider_connection(self, provider_config: DatabaseConfig) -> bool:
        """Test database provider connection using unified manager"""
        try:
            result = await unified_db.test_connection(provider_config)
            return result.get('success', False)
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False
    
    async def store_conversation_data(self, provider_config: Dict[str, Any], data: Dict[str, Any], 
                                   session_context: Dict[str, Any], data_mapping: Dict[str, Any], 
                                   auto_create: bool, trigger_data: Dict[str, Any] = None,
                                   context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Store conversation data using configured provider"""
        try:
            # Merge data sources - handle string inputs properly
            combined_data = {}
            
            # Add session_context if it's a dict
            if isinstance(session_context, dict):
                combined_data.update(session_context)
            
            # Handle data input - could be string or dict
            if isinstance(data, dict):
                combined_data.update(data)
                # Extract response from common fields
                if 'response' in data and 'assistant_response' not in combined_data:
                    combined_data['assistant_response'] = data['response']
            elif isinstance(data, str):
                # If data is a string, treat it as the response message
                combined_data['assistant_response'] = data
            else:
                # Convert other types to string
                combined_data['assistant_response'] = str(data)
            
            # Try to extract user message from various sources
            if 'user_message' not in combined_data:
                # Check for user message in various field names
                for field in ['user_message', 'message', 'user_input', 'query', 'input']:
                    if field in combined_data:
                        combined_data['user_message'] = combined_data[field]
                        break
                    # Also check in trigger_data if available
                    if trigger_data and field in trigger_data:
                        combined_data['user_message'] = trigger_data[field]
                        break
            
            # Apply data mapping
            mapped_data = {}
            for db_field, source_field in data_mapping.items():
                if isinstance(source_field, str) and source_field.startswith('{{') and source_field.endswith('}}'):
                    field_name = source_field[2:-2]  # Remove {{ }}
                    value = combined_data.get(field_name)
                    
                    # Special handling for metadata field
                    if field_name == 'metadata' and not value:
                        # Generate useful metadata from available data
                        metadata = {}
                        if 'intent' in combined_data:
                            metadata['intent'] = combined_data['intent']
                        if 'confidence' in combined_data:
                            metadata['confidence'] = combined_data['confidence']
                        if 'tool_name' in combined_data:
                            metadata['tool_name'] = combined_data['tool_name']
                        if 'route' in combined_data:
                            metadata['route'] = combined_data['route']
                        
                        # Add workflow context if available
                        if context:
                            workflow_state = context.get('workflow_state')
                            if workflow_state and hasattr(workflow_state, 'variables'):
                                if workflow_state.variables.get('_current_route'):
                                    metadata['current_route'] = workflow_state.variables.get('_current_route')
                                if workflow_state.variables.get('_current_intent'):
                                    metadata['current_intent'] = workflow_state.variables.get('_current_intent')
                        
                        import json
                        value = json.dumps(metadata) if metadata else '{}'
                        
                        self.logger.info(f"Generated metadata: {value}")
                    
                    mapped_data[db_field] = value or ''
                else:
                    mapped_data[db_field] = source_field
            
            # Ensure required fields are present
            if 'session_id' not in mapped_data:
                mapped_data['session_id'] = combined_data.get('session_id', '')
            if 'user_message' not in mapped_data:
                mapped_data['user_message'] = combined_data.get('user_message', combined_data.get('message', ''))
            if 'assistant_response' not in mapped_data:
                mapped_data['assistant_response'] = combined_data.get('assistant_response', combined_data.get('response', ''))
            
            # Default values
            if 'importance' not in mapped_data:
                mapped_data['importance'] = 0.5
            if 'timestamp' not in mapped_data:
                import datetime
                mapped_data['timestamp'] = datetime.datetime.now().isoformat()
            
            self.logger.info(f"Conversation storage - Combined data keys: {list(combined_data.keys())}")
            self.logger.info(f"Conversation storage - Data mapping: {data_mapping}")
            self.logger.info(f"Conversation storage - Mapped data: {mapped_data}")
            self.logger.debug(f"Mapped conversation data: {list(mapped_data.keys())}")
            
            if provider_config.provider == DatabaseProvider.SQLITE:
                return await self._store_sqlite_data(provider_config, mapped_data, 'conversations', auto_create)
            else:
                return await self.return_error(f"Provider {provider_config.provider.value} not yet supported for conversation storage")
                
        except Exception as e:
            return await self.return_error(f"Failed to store conversation data: {str(e)}")
    
    async def _store_sqlite_data(self, provider_config: DatabaseConfig, 
                               data: Dict[str, Any], table_name: str, auto_create: bool) -> Dict[str, Any]:
        """Generic SQLite data storage method using unified database operations"""
        try:
            with unified_db.get_sqlite_connection(config=provider_config) as conn:
                cursor = conn.cursor()
                
                # Auto-create table if needed using unified schema management
                if auto_create:
                    if table_name == 'conversations':
                        unified_db.ensure_table_schema(cursor, 'conversations', provider_config.schema_type)
                    elif table_name == 'analytics':
                        unified_db.ensure_table_schema(cursor, 'analytics', SchemaType.STANDARD)
                
                # Prepare and execute insert query
                columns = list(data.keys())
                placeholders = ', '.join('?' * len(columns))
                query = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
                
                cursor.execute(query, list(data.values()))
                conn.commit()
                
                row_id = cursor.lastrowid
                self.logger.info(f"Stored {table_name} data with ID {row_id}")
                
                return {
                    'success': True,
                    'result': {
                        'id': row_id,
                        'rows_affected': 1,
                        'operation': f'store_{table_name}',
                        'table': table_name
                    },
                    'error': None
                }
                
        except Exception as e:
            return await self.return_error(f"SQLite {table_name} storage failed: {str(e)}")
    
    # _ensure_conversations_table method removed - now handled by unified_db.ensure_table_schema()
    
    async def store_analytics_data(self, provider_config: DatabaseConfig, data: Dict[str, Any], 
                                 session_context: Dict[str, Any], auto_create: bool, 
                                 context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Store analytics data"""
        try:
            # Combine data sources
            combined_data = {}
            if isinstance(data, dict):
                combined_data.update(data)
            elif isinstance(data, str):
                # If data is just a string (formatted_response), wrap it
                combined_data['response'] = data
            
            if isinstance(session_context, dict):
                combined_data.update(session_context)
            
            # Get workflow state from context
            if not context:
                context = self.execution_context if hasattr(self, 'execution_context') else {}
            workflow_state = context.get('workflow_state') if context else None
            trigger_data = context.get('trigger_data', {})
            
            # Add analytics-specific fields
            import datetime
            
            # Enhanced action detection from multiple sources
            detected_action = combined_data.get('action')
            if not detected_action:
                # Check workflow state variables first
                if workflow_state and hasattr(workflow_state, 'variables'):
                    variables = workflow_state.variables
                    detected_action = (
                        variables.get('_current_route') or 
                        variables.get('_current_intent') or
                        variables.get('current_action')
                    )
                    print(f"[Database] Analytics - Detected action from workflow state: {detected_action}")
                
                # If still not found, try from combined data
                if not detected_action:
                    # Try to detect action from various sources
                    if 'intent' in combined_data:
                        detected_action = combined_data['intent']
                    elif 'tool_name' in combined_data:
                        detected_action = combined_data['tool_name']
                    elif 'route' in combined_data:
                        detected_action = combined_data['route']
                    elif 'type' in combined_data:
                        # From response formatter rich_response
                        detected_action = combined_data['type']
                    elif 'response' in combined_data or 'formatted_response' in combined_data:
                        detected_action = 'conversation'
                    else:
                        detected_action = 'unknown'
                    
                    print(f"[Database] Analytics - Detected action from data: {detected_action}")
            
            # Get session_id from various sources
            session_id = (
                combined_data.get('session_id') or 
                trigger_data.get('session_id') or
                (workflow_state.variables.get('session_id') if workflow_state and hasattr(workflow_state, 'variables') else None) or
                ''
            )
            
            analytics_data = {
                'timestamp': datetime.datetime.now().isoformat(),
                'session_id': session_id,
                'action': detected_action,
                'success': combined_data.get('success', True),
                'execution_time': combined_data.get('execution_time', 0),
                'user_id': combined_data.get('user_id', ''),
                'metadata': json.dumps(combined_data) if combined_data else '{}'
            }
            
            self.logger.info(f"Analytics data - action: {detected_action}, session_id: {session_id}")
            
            if provider_config.provider == DatabaseProvider.SQLITE:
                return await self._store_sqlite_data(provider_config, analytics_data, 'analytics', auto_create)
            else:
                return await self.return_error(f"Provider {provider_config.provider.value} not yet supported for analytics storage")
                
        except Exception as e:
            return await self.return_error(f"Failed to store analytics data: {str(e)}")
    
    # _ensure_analytics_table method removed - now handled by unified_db.ensure_table_schema()
    
    async def execute_custom_query(self, provider_config: DatabaseConfig, query: str, 
                                 data: Dict[str, Any], table_name: str) -> Dict[str, Any]:
        """Execute custom SQL query with parameter substitution"""
        if not query.strip():
            return await self.return_error("Custom query is required")
            
        try:
            # Substitute variables in query
            substituted_query = query
            for key, value in data.items():
                placeholder = f"{{{{{key}}}}}"
                if isinstance(value, str):
                    # Escape single quotes for SQL safety
                    escaped_value = value.replace("'", "''")
                    substituted_query = substituted_query.replace(placeholder, f"'{escaped_value}'")
                else:
                    substituted_query = substituted_query.replace(placeholder, str(value))
            
            self.logger.debug(f"Executing custom query: {substituted_query[:100]}...")
            
            if provider_config.provider == DatabaseProvider.SQLITE:
                return await self._execute_sqlite_query(provider_config, substituted_query)
            else:
                return await self.return_error(f"Provider {provider_config.provider.value} not yet supported for custom queries")
                
        except Exception as e:
            return await self.return_error(f"Custom query execution failed: {str(e)}")
    
    async def execute_standard_operation(self, provider_config: DatabaseConfig, operation: str,
                                       data: Dict[str, Any], table_name: str, 
                                       custom_query: str) -> Dict[str, Any]:
        """Execute standard database operations"""
        return await self.return_error(f"Standard operation '{operation}' not yet implemented")
    
    async def _execute_sqlite_query(self, provider_config: DatabaseConfig, query: str) -> Dict[str, Any]:
        """Execute SQLite query"""
        try:
            with unified_db.get_sqlite_connection(config=provider_config) as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                
                # Determine if it's a read or write operation
                query_type = query.strip().upper().split()[0]
                
                if query_type in ['SELECT', 'SHOW', 'DESCRIBE', 'EXPLAIN']:
                    results = [dict(row) for row in cursor.fetchall()]
                    return {
                        'success': True,
                        'result': {
                            'data': results,
                            'rows_returned': len(results),
                            'operation': query_type
                        },
                        'error': None
                    }
                else:
                    conn.commit()
                    return {
                        'success': True,
                        'result': {
                            'rows_affected': cursor.rowcount,
                            'operation': query_type,
                            'last_row_id': cursor.lastrowid if hasattr(cursor, 'lastrowid') else None
                        },
                        'error': None
                    }
                    
        except Exception as e:
            return await self.return_error(f"SQLite query failed: {str(e)}")
    
    async def return_error(self, error_message: str) -> Dict[str, Any]:
        """Return standardized error response"""
        self.logger.error(error_message)
        return {
            'success': False,
            'result': None,
            'error': {
                'message': error_message,
                'node_id': self.node_id
            }
        }
    
    def get_provider_status(self) -> Dict[str, Any]:
        """Get current provider configuration status for UI display"""
        try:
            config_file = Path("storage/database_configs.json")
            if not config_file.exists():
                return {
                    'available_providers': ['sqlite_default'],
                    'configured_providers': [],
                    'active_provider': 'sqlite_default'
                }
                
            with open(config_file, 'r') as f:
                configs = json.load(f)
                
            available = []
            configured = []
            
            for name, config in configs.items():
                provider_info = f"{config.get('provider', '').title()} - {name}"
                available.append({'value': name, 'label': provider_info})
                
                if config.get('enabled', False):
                    configured.append(name)
            
            if not available:
                available = [{'value': 'sqlite_default', 'label': 'SQLite - Default'}]
                
            return {
                'available_providers': available,
                'configured_providers': configured,
                'active_provider': self.config.get('provider', available[0]['value'])
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get provider status: {e}")
            return {
                'available_providers': [{'value': 'sqlite_default', 'label': 'SQLite - Default'}],
                'configured_providers': [],
                'active_provider': 'sqlite_default'
            }
    
    def generate_code(self, language: str = "python") -> str:
        provider = self.config.get('provider', 'sqlite_default')
        operation = self.config.get('operation', 'store_conversation')
        table_name = self.config.get('table_name', 'conversations')
        
        return f'''
async def {self.node_id.replace('-', '_')}(input_data, context):
    """Execute enhanced database operation with provider integration"""
    import json
    from pathlib import Path
    
    # Load provider configuration
    try:
        config_file = Path("storage/database_configs.json")
        if config_file.exists():
            with open(config_file, 'r') as f:
                configs = json.load(f)
                provider_config = configs.get('{provider}')
        else:
            # Default SQLite config
            provider_config = {{
                'provider': 'sqlite',
                'enabled': True,
                'file_path': 'storage/conversations.db',
                'schema_type': 'standard'
            }}
    except Exception as e:
        return {{'success': False, 'error': f'Failed to load provider config: {{e}}'}}
    
    if not provider_config or not provider_config.get('enabled'):
        return {{'success': False, 'error': 'Database provider not found or not enabled'}}
    
    try:
        # Execute {operation} operation
        if provider_config['provider'] == 'sqlite':
            import sqlite3
            
            db_path = provider_config.get('file_path', 'storage/conversations.db')
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                
                # Auto-create table if needed
                if '{operation}' == 'store_conversation':
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS conversations (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            session_id TEXT NOT NULL,
                            user_message TEXT,
                            assistant_response TEXT,
                            metadata TEXT,
                            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                            importance REAL DEFAULT 0.5
                        )
                    """)
                
                # Store conversation data
                data_mapping = {json.dumps(self.config.get('data_mapping', {}))}
                mapped_data = {{}}
                
                for db_field, source_field in data_mapping.items():
                    if source_field.startswith('{{{{') and source_field.endswith('}}}}'):
                        field_name = source_field[2:-2]
                        mapped_data[db_field] = input_data.get(field_name, '')
                    else:
                        mapped_data[db_field] = source_field
                
                # Insert data
                columns = list(mapped_data.keys())
                placeholders = ', '.join('?' * len(columns))
                query = f"INSERT INTO {table_name} ({{', '.join(columns)}}) VALUES ({{placeholders}})"
                
                cursor.execute(query, list(mapped_data.values()))
                conn.commit()
                
                return {{
                    'success': True,
                    'result': {{
                        'id': cursor.lastrowid,
                        'rows_affected': 1,
                        'operation': '{operation}'
                    }}
                }}
        else:
            return {{'success': False, 'error': f'Provider {{provider_config["provider"]}} not supported in generated code'}}
            
    except Exception as e:
        return {{'success': False, 'error': f'Database operation failed: {{str(e)}}'}}
'''