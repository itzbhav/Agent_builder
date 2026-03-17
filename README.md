# AgentBuilder - Generic Visual Agent Builder

## Overview

AgentBuilder is a visual programming platform that enables users to create any type of agent through a drag-and-drop interface. Unlike traditional ITSM-focused tools, AgentBuilder is completely generic and can be used to build agents for any purpose.

## Architecture

### Core Concepts

1. **Nodes**: Visual building blocks that represent actions, integrations, logic, or data transformations
2. **Workflows**: Collections of connected nodes that define agent behavior
3. **Agents**: Generated Python applications that execute the workflow logic
4. **Tools**: Registered functions within an agent that perform specific actions
5. **Integrations**: Connections to external services (APIs, databases, etc.)

### Technology Stack

- **Backend**: Python (FastAPI) for API and agent generation
- **Frontend**: React + TypeScript for visual workflow designer
- **Agent Runtime**: Python (Flask) for generated agents
- **Storage**: PostgreSQL for workflows, SQLite for development

## Project Structure

```
Builder/
├── backend/                 # Backend API and agent generation
│   ├── core/               # Core classes and utilities
│   ├── nodes/              # Node type definitions
│   ├── templates/          # Agent generation templates
│   ├── api/                # REST API endpoints
│   ├── services/           # Business logic services
│   └── schemas/            # JSON schemas for nodes
├── frontend/               # React visual workflow designer
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Application pages
│   │   ├── services/       # API client services
│   │   ├── store/          # State management
│   │   └── types/          # TypeScript types
│   └── public/             # Static assets
├── shared/                 # Shared code between frontend/backend
│   ├── types/              # Common type definitions
│   ├── schemas/            # Shared JSON schemas
│   └── utils/              # Utility functions
├── examples/               # Example workflows and agents
│   ├── workflows/          # Sample workflow JSON files
│   └── agents/             # Generated agent examples
└── docs/                   # Documentation

```

## Key Features

### 1. Comprehensive Node System (35+ nodes)
- **API Nodes**: Configure any REST/GraphQL API with authentication
- **Database Nodes**: Connect to PostgreSQL, MongoDB, Redis
- **AI/Agent Nodes**: LLM processing, memory management, reasoning
- **Integration Nodes**: Pre-built connectors (Slack, Jira, GitHub, etc.)
- **Logic Nodes**: Conditionals, loops, error handling
- **Transform Nodes**: Data manipulation and formatting

### 2. Visual Workflow Designer
- React-based drag-and-drop interface
- Real-time node configuration with JSON Schema validation
- Workflow import/export (JSON format)
- Keyboard shortcuts and accessibility features
- Dark/light theme support
- Visual debugging and testing

### 3. Advanced Agent Generation
- Universal agent generator for any domain
- Self-contained Python applications (Flask-based)
- ADK (Agent Development Kit) compatible
- Jinja2 template system for customization
- Built-in error handling and retry logic
- Docker-ready deployments with Dockerfile generation

### 4. AI-Powered Features
- **Memory Systems**: Short-term and long-term memory
- **Intent Processing**: Natural language understanding with fuzzy matching
- **Task Planning**: Automatic task decomposition
- **RAG Support**: Document retrieval and context injection
- **Chain of Thought**: Step-by-step reasoning
- **Multi-LLM Support**: OpenAI, Anthropic, Google, Azure, local models

### 5. Enterprise Ready
- RESTful API with FastAPI
- Async/await support throughout
- Comprehensive error handling
- Environment-based configuration
- Health check endpoints
- CORS support for web integration

## Getting Started

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL (optional, SQLite for development)

### Installation

1. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

2. **Frontend Setup**
```bash
cd frontend
npm install
npm run dev
```

### Creating Your First Agent

1. Open the visual designer at http://localhost:3000
2. Drag nodes from the palette to the canvas
3. Connect nodes to define data flow
4. Configure each node's properties
5. Test your workflow
6. Generate and deploy your agent

## Node Types

### 1. Trigger Nodes (1)
- **HTTP Endpoint**: Creates REST API endpoints with configurable auth
- **Webhook Trigger**: Listens for incoming webhooks

### 2. Action Nodes (8)
- **HTTP Request**: Makes API calls with variable substitution
- **Database Query**: Executes SQL/NoSQL queries
- **Code Execution**: Runs custom Python/JavaScript code
- **Generic API**: Configure any REST/GraphQL API
- **Response**: Format and return responses
- **Response Formatter**: Advanced response formatting
- **Notification**: Send notifications
- **Schedule**: Execute on cron schedules

### 3. Logic Nodes (3)
- **Conditional**: If/else branching with multiple conditions
- **Loop**: Iterate over arrays/objects
- **Try/Catch**: Error handling and retry logic

### 4. Transform Nodes (3)
- **Map Data**: Transform data structures
- **Filter**: Filter arrays with conditions
- **Aggregate**: Combine and reduce data

### 5. Integration Nodes (6)
- **Slack Integration**: Send messages, manage channels
- **Jira Integration**: Create/update issues, search
- **GitHub Integration**: Manage repos, issues, PRs
- **Salesforce Integration**: CRM operations
- **Notion Integration**: Database and page management
- **Email Integration**: Send emails with templates

### 6. AI/Agent Nodes (9)
- **LLM Intent Processor**: Process natural language intents
- **Intent Router**: Route requests with fuzzy matching
- **Tool Router**: Dynamic tool selection
- **RAG Retriever**: Retrieve relevant documents
- **Task Decomposer**: Break down complex tasks
- **Short Term Memory**: Session-based memory
- **Long Term Memory**: Persistent memory storage
- **Memory Manager**: Coordinate memory systems
- **Chain of Thought**: Step-by-step reasoning
- **Self Reflection**: Evaluate and improve responses
- **Plan Executor**: Execute multi-step plans

### 7. Utility Nodes (2)
- **Context Manager**: Manage execution context
- **Field Mapper**: Map and transform field names

## Examples

### Simple API Agent
```json
{
  "nodes": [
    {
      "id": "trigger-1",
      "type": "http_endpoint",
      "config": {
        "path": "/process",
        "method": "POST"
      }
    },
    {
      "id": "api-1",
      "type": "http_request",
      "config": {
        "url": "https://api.example.com/data",
        "method": "GET",
        "headers": {
          "Authorization": "Bearer {{env.API_KEY}}"
        }
      }
    },
    {
      "id": "transform-1",
      "type": "map_data",
      "config": {
        "mapping": {
          "result": "{{api-1.output.data}}"
        }
      }
    }
  ],
  "edges": [
    {"source": "trigger-1", "target": "api-1"},
    {"source": "api-1", "target": "transform-1"}
  ]
}
```

## Contributing

See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for development guidelines.

## License

MIT License - see [LICENSE](LICENSE) for details.