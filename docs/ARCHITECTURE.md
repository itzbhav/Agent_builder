# Agent Builder - Technical Architecture

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Agent Builder Platform                       │
├─────────────────────────┬────────────────────┬─────────────────────┤
│       Frontend          │      Backend       │    Generated        │
│    (Visual Editor)      │   (API & Engine)   │      Agents         │
├─────────────────────────┼────────────────────┼─────────────────────┤
│ • React + TypeScript    │ • Python Flask     │ • Flask/FastAPI     │
│ • React Flow           │ • Code Generation  │ • ADK Pattern       │
│ • Tailwind CSS         │ • Node Registry    │ • OrgGPT Compatible │
│ • Zustand Store        │ • Workflow Engine  │ • Containerized     │
└─────────────────────────┴────────────────────┴─────────────────────┘
```

### Component Architecture

```
Agent Builder/
├── Frontend (React SPA)
│   ├── Workflow Canvas       # Visual node editor
│   ├── Node Palette         # Available nodes
│   ├── Property Inspector   # Node configuration
│   ├── Toolbar             # Actions & controls
│   └── Agent Tester        # Test interface
│
├── Backend (Python API)
│   ├── Node Registry        # Node definitions
│   ├── Workflow Manager     # Save/load workflows
│   ├── Code Generator      # Jinja2 templates
│   ├── Validation Engine   # Workflow validation
│   └── Agent Generator     # Package creation
│
└── Generated Agents
    ├── Agent Core          # Base functionality
    ├── Action Modules      # Node implementations
    ├── API Endpoints       # OrgGPT integration
    └── Configuration       # Runtime settings
```

## Data Flow

### 1. Design Phase
```
User → Frontend → Workflow Canvas → Node Graph → Backend API
                                                      ↓
                                              Workflow Storage
```

### 2. Generation Phase
```
Workflow Definition → Code Generator → Template Engine → Python Code
                                                            ↓
                                                     Agent Package
```

### 3. Runtime Phase
```
OrgGPT → Agent Discovery → Agent Registration → Message Routing
            ↓                                         ↓
     Generated Agent ← Request Processing ← User Message
```

## Node System Architecture

### Node Categories

1. **Triggers** - Entry points for agent execution
   - Webhook Trigger
   - Schedule Trigger
   - Event Trigger

2. **Actions** - Operations the agent can perform
   - HTTP Request
   - Database Query
   - File Operations

3. **Logic** - Control flow and decision making
   - Conditional
   - Loop
   - Switch/Case

4. **Transform** - Data manipulation
   - JSON Transform
   - Text Processing
   - Data Mapping

5. **Integration** - External service connections
   - API Integration
   - Database Connection
   - Message Queue

6. **Agent Core** - AI/ML capabilities
   - LLM Integration
   - Intent Router
   - Memory Management
   - Task Decomposer

### Node Definition Structure

```typescript
interface NodeDefinition {
  id: string;
  name: string;
  category: string;
  description: string;
  icon: string;
  inputs: NodePort[];
  outputs: NodePort[];
  config: {
    schema: JSONSchema;    // Configuration fields
    defaults?: object;     // Default values
    examples?: object[];   // Example configs
  };
}

interface NodePort {
  id: string;
  name: string;
  type: string;
  required?: boolean;
  multiple?: boolean;
  description?: string;
}
```

## Code Generation Architecture

### Template System

The backend uses Jinja2 templates to generate agent code:

```
templates/
├── agent/
│   ├── main_app.py.jinja2         # Flask application
│   ├── agent_core.py.jinja2       # Base agent class
│   ├── base_agent.py.jinja2       # ADK implementation
│   ├── domain_agent.py.jinja2     # Specific agent logic
│   └── action_executor.py.jinja2  # Action handlers
│
└── nodes/
    ├── trigger/
    ├── action/
    ├── logic/
    └── transform/
```

### Generation Process

1. **Parse Workflow**: Extract nodes and connections
2. **Validate**: Check connections and requirements
3. **Generate Structure**: Create file hierarchy
4. **Render Templates**: Fill templates with workflow data
5. **Package**: Create deployable artifact

## Frontend Architecture

### State Management

```typescript
// Zustand Store Structure
interface WorkflowStore {
  // Workflow Data
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  
  // UI State
  selectedNode: string | null;
  showInspector: boolean;
  
  // Actions
  addNode: (node: WorkflowNode) => void;
  updateNode: (id: string, data: any) => void;
  deleteNode: (id: string) => void;
  
  // Persistence
  saveWorkflow: () => Promise<void>;
  loadWorkflow: (id: string) => Promise<void>;
}
```

### Component Hierarchy

```
App
├── ThemeProvider
├── KeyboardShortcutsProvider
├── Header
├── Toolbar
├── MainContent
│   ├── NodePalette
│   ├── WorkflowCanvas
│   │   └── CustomNode
│   └── PropertyInspector
└── Modals
    ├── AgentTester
    ├── LLMConfiguration
    └── KeyboardShortcutsHelp
```

## Backend Architecture

### API Endpoints

```python
# Node Management
GET    /api/nodes                 # List all node types
GET    /api/nodes/{category}      # Get nodes by category

# Workflow Management  
POST   /api/workflows             # Create workflow
GET    /api/workflows/{id}        # Get workflow
PUT    /api/workflows/{id}        # Update workflow
DELETE /api/workflows/{id}        # Delete workflow
GET    /api/workflows             # List workflows

# Agent Generation
POST   /api/workflows/{id}/generate    # Generate agent
GET    /api/workflows/{id}/download    # Download agent

# Testing
POST   /api/workflows/{id}/test       # Test workflow
POST   /api/workflows/{id}/validate   # Validate workflow
```

### Core Services

```python
# Node Registry Service
class NodeRegistry:
    def register_node(node_class)
    def get_node(node_type)
    def list_nodes(category=None)
    def get_categories()

# Workflow Service
class WorkflowService:
    def create_workflow(data)
    def update_workflow(id, data)
    def validate_workflow(workflow)
    def execute_workflow(workflow, input)

# Code Generator Service
class AgentGenerator:
    def generate_agent(workflow)
    def render_template(template, context)
    def package_agent(agent_dir)
    def validate_agent(agent_code)
```

## Security Architecture

### Authentication & Authorization
- API key authentication for agent endpoints
- User authentication for Agent Builder (future)
- Role-based access control (future)

### Data Security
- Environment variable management
- Secrets encryption
- Secure configuration storage

### Network Security
- HTTPS enforcement
- CORS configuration
- Rate limiting

## Deployment Architecture

### Development
```
Frontend: Vite dev server (port 5173)
Backend: Flask dev server (port 5000)
Database: SQLite (local file)
```

### Production
```
Frontend: Static files served by CDN/Nginx
Backend: Gunicorn + Flask behind reverse proxy
Database: PostgreSQL
Agents: Docker containers in Kubernetes
```

### Agent Deployment Options

1. **Standalone Docker**
   ```dockerfile
   FROM python:3.9-slim
   COPY . /app
   WORKDIR /app
   RUN pip install -r requirements.txt
   EXPOSE 5001
   CMD ["python", "main.py"]
   ```

2. **Kubernetes Deployment**
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: generated-agent
   spec:
     replicas: 2
     template:
       spec:
         containers:
         - name: agent
           image: agent:latest
           ports:
           - containerPort: 5001
   ```

3. **Serverless Functions** (Future)
   - AWS Lambda
   - Google Cloud Functions
   - Azure Functions

## Performance Considerations

### Frontend Optimization
- React component memoization
- Virtual scrolling for large node lists
- Debounced API calls
- Lazy loading of components

### Backend Optimization
- Connection pooling
- Caching of node definitions
- Async processing for generation
- Background job queue

### Generated Agent Optimization
- Connection reuse
- Response caching
- Batch processing
- Resource limits

## Monitoring & Observability

### Metrics
- Agent response times
- Request success rates
- Resource utilization
- Error rates

### Logging
- Structured logging
- Log aggregation
- Error tracking
- Audit trails

### Health Checks
- Endpoint availability
- Database connectivity
- External service status
- Resource thresholds

## Future Architecture Enhancements

1. **Multi-tenancy Support**
   - Workspace isolation
   - Resource quotas
   - Usage tracking

2. **Collaborative Editing**
   - Real-time synchronization
   - Conflict resolution
   - Version control

3. **Advanced Testing**
   - Unit test generation
   - Integration testing
   - Load testing

4. **Plugin System**
   - Custom node types
   - Third-party integrations
   - Template marketplace

5. **Enhanced Security**
   - OAuth2/OIDC support
   - Fine-grained permissions
   - Audit logging

---

For implementation details, see:
- [Frontend README](./frontend/README.md)
- [Backend README](./backend/README.md)
- [AGENT_BUILDER_OVERVIEW.md](./AGENT_BUILDER_OVERVIEW.md)