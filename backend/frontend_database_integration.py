#!/usr/bin/env python3
"""
Frontend Database Integration Helper
====================================
This script creates frontend-friendly database configuration components
that users can access through the AgentBuilder UI.
"""

import json
from pathlib import Path
from typing import Dict, List, Any


class FrontendDatabaseIntegration:
    """Creates frontend components for database configuration"""
    
    @staticmethod
    def create_database_node_presets() -> Dict[str, Any]:
        """Create pre-configured database node templates for the frontend"""
        
        presets = {
            "conversation_storage_sqlite": {
                "name": "Conversation Storage (SQLite)",
                "description": "Store user-agent conversations locally with SQLite",
                "icon": "💬",
                "category": "Database",
                "tags": ["conversations", "local", "development"],
                "difficulty": "beginner",
                "config": {
                    "db_type": "sqlite",
                    "connection_string": "storage/conversations.db",
                    "operation": "insert",
                    "auto_create_table": True,
                    "query": """INSERT INTO conversations (session_id, user_message, assistant_response, metadata, timestamp, importance) 
                               VALUES ('{{session_id}}', '{{user_message}}', '{{assistant_response}}', '{{metadata}}', CURRENT_TIMESTAMP, {{importance}})""",
                    "table_schema": "conversations_standard"
                },
                "setup_required": {
                    "steps": [
                        "Database file will be created automatically",
                        "Table schema will be initialized on first use",
                        "Connect to response_formatter node output"
                    ],
                    "auto_setup": True
                }
            },
            "conversation_storage_postgres": {
                "name": "Conversation Storage (PostgreSQL)",
                "description": "Store conversations in PostgreSQL for production use",
                "icon": "🐘",
                "category": "Database",
                "tags": ["conversations", "postgresql", "production"],
                "difficulty": "intermediate",
                "config": {
                    "db_type": "postgresql",
                    "connection_string": "postgresql://{{username}}:{{password}}@{{host}}:{{port}}/{{database}}",
                    "operation": "insert",
                    "auto_create_table": True,
                    "query": """INSERT INTO conversations (session_id, user_message, assistant_response, metadata, timestamp, importance) 
                               VALUES ($1, $2, $3, $4, CURRENT_TIMESTAMP, $5)""",
                    "table_schema": "conversations_standard"
                },
                "setup_required": {
                    "steps": [
                        "Provide PostgreSQL connection details",
                        "Ensure database exists and is accessible",
                        "Table will be created automatically",
                        "Connect to response_formatter node output"
                    ],
                    "auto_setup": False,
                    "requires_credentials": True
                }
            },
            "analytics_storage": {
                "name": "Analytics & Metrics Storage",
                "description": "Store detailed analytics and performance metrics",
                "icon": "📊",
                "category": "Analytics",
                "tags": ["analytics", "metrics", "performance"],
                "difficulty": "intermediate",
                "config": {
                    "db_type": "sqlite",
                    "connection_string": "storage/analytics.db",
                    "operation": "insert",
                    "auto_create_table": True,
                    "query": """INSERT INTO analytics (session_id, tool_used, execution_time, tokens_used, cost, success, timestamp) 
                               VALUES ('{{session_id}}', '{{tool_name}}', {{execution_time}}, {{tokens_used}}, {{cost}}, {{success}}, CURRENT_TIMESTAMP)""",
                    "table_schema": "analytics_standard"
                },
                "setup_required": {
                    "steps": [
                        "Analytics database created automatically",
                        "Connect to multiple workflow outputs for comprehensive tracking"
                    ],
                    "auto_setup": True
                }
            }
        }
        
        return presets
    
    @staticmethod
    def create_database_wizard_config() -> Dict[str, Any]:
        """Create configuration wizard for frontend database setup"""
        
        wizard = {
            "title": "Database Setup Wizard",
            "description": "Configure your database for conversation storage and analytics",
            "steps": [
                {
                    "id": "choose_purpose",
                    "title": "What do you want to store?",
                    "type": "radio",
                    "options": [
                        {
                            "value": "conversations",
                            "label": "User Conversations",
                            "description": "Store user messages and AI responses for memory and analytics",
                            "recommended": True
                        },
                        {
                            "value": "analytics",
                            "label": "Performance Analytics", 
                            "description": "Track tool usage, execution times, and costs"
                        },
                        {
                            "value": "both",
                            "label": "Both Conversations & Analytics",
                            "description": "Complete data storage solution"
                        }
                    ]
                },
                {
                    "id": "choose_database",
                    "title": "Choose your database",
                    "type": "radio",
                    "conditional": True,
                    "options": [
                        {
                            "value": "sqlite",
                            "label": "SQLite (Recommended for beginners)",
                            "description": "File-based database, no setup required",
                            "pros": ["No installation", "Zero configuration", "Perfect for development"],
                            "cons": ["Limited concurrent users", "Single file storage"],
                            "difficulty": "beginner"
                        },
                        {
                            "value": "postgresql",
                            "label": "PostgreSQL",
                            "description": "Professional database for production use",
                            "pros": ["Highly scalable", "Advanced features", "Excellent performance"],
                            "cons": ["Requires server setup", "More complex configuration"],
                            "difficulty": "intermediate"
                        },
                        {
                            "value": "mysql",
                            "label": "MySQL",
                            "description": "Popular database for web applications",
                            "pros": ["Widely supported", "Good performance", "Enterprise ready"],
                            "cons": ["Requires server setup", "License considerations"],
                            "difficulty": "intermediate"
                        },
                        {
                            "value": "existing",
                            "label": "Connect to Existing Database",
                            "description": "I already have a database I want to use",
                            "difficulty": "advanced"
                        }
                    ]
                },
                {
                    "id": "sqlite_config",
                    "title": "SQLite Configuration",
                    "type": "form",
                    "conditional": "database == 'sqlite'",
                    "fields": [
                        {
                            "name": "file_path",
                            "label": "Database File Path",
                            "type": "text",
                            "default": "storage/conversations.db",
                            "help": "Where to store your database file"
                        },
                        {
                            "name": "schema_type",
                            "label": "Schema Complexity",
                            "type": "radio",
                            "options": [
                                {
                                    "value": "minimal",
                                    "label": "Minimal - Just conversations",
                                    "description": "Store user messages and responses only"
                                },
                                {
                                    "value": "standard",
                                    "label": "Standard - Full metadata",
                                    "description": "Include tool usage, confidence scores, and analytics",
                                    "recommended": True
                                }
                            ]
                        }
                    ]
                },
                {
                    "id": "postgres_config", 
                    "title": "PostgreSQL Configuration",
                    "type": "form",
                    "conditional": "database == 'postgresql'",
                    "fields": [
                        {
                            "name": "host",
                            "label": "Database Host",
                            "type": "text",
                            "default": "localhost",
                            "required": True
                        },
                        {
                            "name": "port",
                            "label": "Port",
                            "type": "number",
                            "default": 5432,
                            "required": True
                        },
                        {
                            "name": "database",
                            "label": "Database Name",
                            "type": "text",
                            "required": True,
                            "help": "Database must already exist"
                        },
                        {
                            "name": "username",
                            "label": "Username",
                            "type": "text",
                            "required": True
                        },
                        {
                            "name": "password",
                            "label": "Password",
                            "type": "password",
                            "required": True
                        }
                    ]
                },
                {
                    "id": "existing_config",
                    "title": "Connect to Existing Database",
                    "type": "form", 
                    "conditional": "database == 'existing'",
                    "fields": [
                        {
                            "name": "connection_string",
                            "label": "Connection String",
                            "type": "text",
                            "placeholder": "sqlite:///path/to/db.db or postgresql://user:pass@host/db",
                            "required": True,
                            "help": "Your database connection URL"
                        },
                        {
                            "name": "validate_schema",
                            "label": "Validate Schema",
                            "type": "checkbox",
                            "default": True,
                            "help": "Check if your database has the required tables"
                        }
                    ]
                },
                {
                    "id": "workflow_integration",
                    "title": "Workflow Integration",
                    "type": "info",
                    "content": {
                        "title": "How it works in your workflow",
                        "steps": [
                            {
                                "step": 1,
                                "title": "User Input Captured",
                                "description": "conversation_context node extracts user message"
                            },
                            {
                                "step": 2,
                                "title": "AI Processing",
                                "description": "Your workflow processes the request and generates a response"
                            },
                            {
                                "step": 3,
                                "title": "Response Generated",
                                "description": "conversational_formatter creates the AI response"
                            },
                            {
                                "step": 4,
                                "title": "Data Stored",
                                "description": "Database node automatically saves the complete conversation"
                            }
                        ],
                        "connections": [
                            "response_formatter → database_node",
                            "Database node stores both user message and AI response",
                            "Session tracking groups related conversations"
                        ]
                    }
                }
            ],
            "completion": {
                "title": "Database Setup Complete!",
                "actions": [
                    {
                        "type": "add_node",
                        "label": "Add Database Node to Workflow",
                        "description": "Automatically add and configure the database node"
                    },
                    {
                        "type": "connect_nodes",
                        "label": "Connect to Response Formatter",
                        "description": "Create the connection to store conversations"
                    },
                    {
                        "type": "test_connection",
                        "label": "Test Database Connection",
                        "description": "Verify everything is working correctly"
                    }
                ]
            }
        }
        
        return wizard
    
    @staticmethod
    def create_database_validation_ui() -> Dict[str, Any]:
        """Create UI components for database validation"""
        
        validation_ui = {
            "database_health_check": {
                "title": "Database Health Check",
                "description": "Monitor your database connection and performance",
                "components": [
                    {
                        "type": "status_indicator",
                        "label": "Connection Status",
                        "api_endpoint": "/api/database/health",
                        "refresh_interval": 30000
                    },
                    {
                        "type": "metrics_cards",
                        "metrics": [
                            {
                                "label": "Total Conversations",
                                "query": "SELECT COUNT(*) FROM conversations",
                                "icon": "💬"
                            },
                            {
                                "label": "Sessions Today",
                                "query": "SELECT COUNT(DISTINCT session_id) FROM conversations WHERE DATE(timestamp) = DATE('now')",
                                "icon": "👥"
                            },
                            {
                                "label": "Avg Response Time",
                                "query": "SELECT AVG(json_extract(metadata, '$.execution_time')) FROM conversations WHERE timestamp > datetime('now', '-24 hours')",
                                "icon": "⚡",
                                "format": "duration"
                            }
                        ]
                    },
                    {
                        "type": "recent_conversations",
                        "title": "Recent Conversations",
                        "query": "SELECT session_id, user_message, assistant_response, timestamp FROM conversations ORDER BY timestamp DESC LIMIT 10",
                        "columns": ["Session", "User", "Assistant", "Time"]
                    }
                ]
            },
            "schema_validator": {
                "title": "Schema Validation",
                "description": "Ensure your database schema is correct",
                "components": [
                    {
                        "type": "validation_results",
                        "checks": [
                            {
                                "name": "conversations_table_exists",
                                "description": "Conversations table exists",
                                "query": "SELECT name FROM sqlite_master WHERE type='table' AND name='conversations'"
                            },
                            {
                                "name": "required_columns_exist",
                                "description": "All required columns present",
                                "expected_columns": ["id", "session_id", "user_message", "assistant_response", "timestamp"]
                            },
                            {
                                "name": "indices_created",
                                "description": "Performance indices exist",
                                "expected_indices": ["idx_session_id", "idx_timestamp"]
                            }
                        ]
                    },
                    {
                        "type": "schema_migration",
                        "title": "Schema Updates",
                        "description": "Update your database schema if needed",
                        "migration_scripts": {
                            "add_importance_column": "ALTER TABLE conversations ADD COLUMN importance REAL DEFAULT 0.5",
                            "add_embedding_id_column": "ALTER TABLE conversations ADD COLUMN embedding_id TEXT",
                            "create_indices": [
                                "CREATE INDEX IF NOT EXISTS idx_session_id ON conversations(session_id)",
                                "CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp)"
                            ]
                        }
                    }
                ]
            }
        }
        
        return validation_ui
    
    @staticmethod
    def create_api_endpoints() -> Dict[str, Any]:
        """Define API endpoints needed for frontend database features"""
        
        endpoints = {
            "/api/database/presets": {
                "method": "GET",
                "description": "Get available database node presets",
                "response": "List of pre-configured database node templates"
            },
            "/api/database/validate-connection": {
                "method": "POST",
                "description": "Validate database connection parameters",
                "parameters": {
                    "db_type": "string",
                    "connection_string": "string"
                },
                "response": {
                    "valid": "boolean",
                    "error": "string",
                    "schema_valid": "boolean",
                    "suggestions": ["string"]
                }
            },
            "/api/database/setup-schema": {
                "method": "POST",
                "description": "Automatically create database schema",
                "parameters": {
                    "db_type": "string",
                    "connection_string": "string",
                    "schema_type": "string"
                },
                "response": {
                    "success": "boolean",
                    "tables_created": ["string"],
                    "indices_created": ["string"]
                }
            },
            "/api/database/health": {
                "method": "GET",
                "description": "Get database health and statistics",
                "response": {
                    "connection_status": "string",
                    "total_conversations": "number",
                    "recent_activity": "object"
                }
            },
            "/api/database/test-query": {
                "method": "POST",
                "description": "Test a database query safely",
                "parameters": {
                    "connection_string": "string",
                    "query": "string"
                },
                "response": {
                    "success": "boolean",
                    "rows_affected": "number",
                    "sample_data": "array"
                }
            }
        }
        
        return endpoints


def generate_frontend_files():
    """Generate all frontend integration files"""
    
    print("=" * 60)
    print("Generating Frontend Database Integration Files")
    print("=" * 60)
    
    integration = FrontendDatabaseIntegration()
    
    # Create frontend directory structure
    frontend_dir = Path("frontend_integration")
    frontend_dir.mkdir(exist_ok=True)
    
    # Generate database node presets
    presets = integration.create_database_node_presets()
    with open(frontend_dir / "database_node_presets.json", "w") as f:
        json.dump(presets, f, indent=2)
    print("✅ Database node presets created")
    
    # Generate setup wizard configuration
    wizard = integration.create_database_wizard_config()
    with open(frontend_dir / "database_setup_wizard.json", "w") as f:
        json.dump(wizard, f, indent=2)
    print("✅ Database setup wizard created")
    
    # Generate validation UI components
    validation_ui = integration.create_database_validation_ui()
    with open(frontend_dir / "database_validation_ui.json", "w") as f:
        json.dump(validation_ui, f, indent=2)
    print("✅ Database validation UI created")
    
    # Generate API endpoint definitions
    endpoints = integration.create_api_endpoints()
    with open(frontend_dir / "api_endpoints.json", "w") as f:
        json.dump(endpoints, f, indent=2)
    print("✅ API endpoint definitions created")
    
    # Generate React component template
    react_component = """
import React, { useState, useEffect } from 'react';

export const DatabaseSetupWizard = ({ onComplete }) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [config, setConfig] = useState({});
  const [wizardData, setWizardData] = useState(null);

  useEffect(() => {
    // Load wizard configuration
    fetch('/api/database/wizard-config')
      .then(res => res.json())
      .then(data => setWizardData(data));
  }, []);

  const handleNext = async () => {
    if (currentStep === wizardData.steps.length - 1) {
      // Complete setup
      const response = await fetch('/api/database/setup-schema', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        onComplete(config);
      }
    } else {
      setCurrentStep(currentStep + 1);
    }
  };

  return (
    <div className="database-wizard">
      <h2>Database Setup Wizard</h2>
      {wizardData && (
        <WizardStep 
          step={wizardData.steps[currentStep]}
          config={config}
          onChange={setConfig}
          onNext={handleNext}
        />
      )}
    </div>
  );
};

export const DatabaseHealthDashboard = () => {
  const [health, setHealth] = useState(null);
  
  useEffect(() => {
    const checkHealth = () => {
      fetch('/api/database/health')
        .then(res => res.json())
        .then(setHealth);
    };
    
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="database-health">
      <h3>Database Status</h3>
      {health && (
        <div className="health-metrics">
          <div className={`status ${health.connection_status}`}>
            {health.connection_status}
          </div>
          <div className="metric">
            <span>Total Conversations:</span>
            <span>{health.total_conversations}</span>
          </div>
        </div>
      )}
    </div>
  );
};
"""
    
    with open(frontend_dir / "DatabaseComponents.jsx", "w") as f:
        f.write(react_component)
    print("✅ React component templates created")
    
    # Generate documentation for frontend developers
    frontend_docs = """
# Frontend Database Integration Guide

## Overview
This directory contains all the components needed to integrate database configuration
into the AgentBuilder frontend interface.

## Files Generated

### 1. database_node_presets.json
Pre-configured database node templates that appear in the node library:
- Conversation Storage (SQLite) - For beginners
- Conversation Storage (PostgreSQL) - For production
- Analytics Storage - For metrics tracking

### 2. database_setup_wizard.json
Configuration for the database setup wizard that guides users through:
- Choosing what to store (conversations/analytics)
- Selecting database type (SQLite/PostgreSQL/MySQL)
- Configuring connection details
- Automatic schema setup

### 3. database_validation_ui.json
UI components for database monitoring:
- Connection health checks
- Schema validation
- Performance metrics
- Recent conversations view

### 4. api_endpoints.json
API endpoints needed for database features:
- GET /api/database/presets - Get node templates
- POST /api/database/validate-connection - Test connections
- POST /api/database/setup-schema - Auto-create tables
- GET /api/database/health - Monitor status

### 5. DatabaseComponents.jsx
React component templates for:
- DatabaseSetupWizard - Guided setup flow
- DatabaseHealthDashboard - Monitoring interface

## Integration Steps

1. **Add Presets to Node Library**
   - Load database_node_presets.json into your node library
   - Display with appropriate icons and difficulty indicators

2. **Implement Setup Wizard**
   - Create modal/dialog component using database_setup_wizard.json
   - Guide users through configuration steps
   - Auto-generate database node configuration

3. **Add Validation UI**
   - Implement database health dashboard
   - Show connection status and metrics
   - Provide schema migration tools

4. **Backend API Implementation**
   - Implement the API endpoints defined in api_endpoints.json
   - Connect to database validation and setup functions

## User Experience Flow

1. User drags "Database" node from library
2. Setup wizard automatically opens
3. User chooses purpose (conversations/analytics)
4. User selects database type (SQLite recommended)
5. Wizard auto-configures connection and schema
6. Node is added to workflow with proper connections
7. Health dashboard shows real-time status

## Benefits for Users

- **Zero Configuration**: SQLite works out of the box
- **Guided Setup**: Wizard handles complex configuration
- **Visual Feedback**: Health dashboard shows what's happening
- **Auto Schema**: No manual SQL commands needed
- **Pre-built Connections**: Automatically connects to response nodes
- **Real-time Monitoring**: See conversations being stored live

This makes database configuration as simple as drag-and-drop!
"""
    
    with open(frontend_dir / "README.md", "w") as f:
        f.write(frontend_docs)
    print("✅ Frontend integration documentation created")
    
    print(f"\n📁 All files generated in: {frontend_dir}/")
    print("\n🎉 Frontend integration complete!")
    print("\nNext steps for frontend developers:")
    print("1. Integrate database_node_presets.json into node library")
    print("2. Implement setup wizard using database_setup_wizard.json")
    print("3. Add database health dashboard to workflow editor")
    print("4. Implement API endpoints for database operations")
    print("5. Test the complete user experience flow")


if __name__ == "__main__":
    generate_frontend_files()