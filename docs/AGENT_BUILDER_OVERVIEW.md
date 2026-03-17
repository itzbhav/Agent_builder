# Agent Builder - Project Overview

## 🎯 Project Goal

The Agent Builder is a **visual development platform** that enables users to create AI agents through a drag-and-drop interface. These agents can:
- Integrate seamlessly with OrgGPT as remote agents
- Work independently as standalone microservices
- Be built without writing code (no-code/low-code approach)

## 🏗️ System Architecture

### The Ecosystem

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│                 │         │                 │         │                 │
│     OrgGPT      │◄────────┤   Jira Agent    │         │  Other Agents   │
│  (Orchestrator) │         │  (Remote Agent) │         │                 │
│                 │         │                 │         │                 │
└────────┬────────┘         └─────────────────┘         └─────────────────┘
         │                            ▲                            ▲
         │                            │                            │
         │                            └────────────┬───────────────┘
         │                                         │
         │                                   Agents created by
         │                                         │
         │                            ┌────────────▼────────────┐
         │                            │                         │
         └───────────────────────────►│     Agent Builder     │
                                      │   (Visual Platform)    │
                                      │                         │
                                      └─────────────────────────┘
```

### OrgGPT Integration

**OrgGPT** is the central routing system that:
- Receives user requests
- Analyzes intent and required capabilities
- Routes to appropriate specialized agents
- Handles failover and quality assessment
- Provides unified interface for users

### Remote Agent Pattern

Agents created by Agent Builder follow the **Jira Agent pattern**:
- Standalone Flask/FastAPI microservices
- Expose standard endpoints:
  - `/process` - Handle incoming requests
  - `/discover` - Declare capabilities
  - `/health` - Status monitoring
- Support auto-discovery by OrgGPT
- Can work independently or with OrgGPT

## 🚀 Key Features

### 1. Visual Workflow Designer
- **Drag-and-drop interface** for building agent logic
- **Pre-built nodes** for common operations:
  - Triggers (webhooks, schedules, events)
  - Actions (API calls, data processing)
  - Logic (conditions, loops, transformations)
  - Integrations (databases, external services)
  - AI/ML operations (LLM calls, embeddings)

### 2. Agent Core Capabilities
- **Memory Systems**: Short-term memory, document retrieval (RAG)
- **Task Planning**: Automatic task decomposition and execution
- **Intent Routing**: Fuzzy matching and multi-action support
- **Context Management**: State preservation across actions

### 3. Code Generation
The platform generates production-ready agent code:
```
generated_agent/
├── main.py              # Flask/FastAPI app with OrgGPT endpoints
├── agent_core.py        # Base agent class with ADK pattern
├── actions/             # Generated action implementations
│   ├── __init__.py
│   └── [generated_actions].py
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
├── Dockerfile          # Container deployment
└── README.md           # Agent documentation
```

### 4. Standard Agent Features
Every generated agent includes:
- **Natural Language Understanding**: LLM-based intent extraction
- **Parameter Normalization**: Fuzzy matching for user inputs
- **Error Handling**: User-friendly error messages
- **Configuration Management**: Environment-based settings
- **API Authentication**: Support for various auth methods

## 📋 Agent Requirements for OrgGPT Integration

### Required Endpoints

1. **`POST /process`**
   ```json
   Request: {
     "message": "user message",
     "session_id": "session_123",
     "context": {...},
     "intent": "detected_intent",
     "entities": {}
   }
   
   Response: {
     "response": "Agent's response",
     "success": true,
     "agent_id": "agent_001",
     "metadata": {...}
   }
   ```

2. **`GET /discover`**
   ```json
   {
     "agent_id": "unique_id",
     "name": "Agent Name",
     "agent_type": "type",
     "description": "...",
     "capabilities": [
       {
         "name": "capability_name",
         "description": "...",
         "priority": 100,
         "parameters": {...}
       }
     ],
     "version": "1.0.0",
     "endpoint_url": "http://..."
   }
   ```

3. **`GET /health`**
   ```json
   {
     "status": "healthy",
     "uptime": 12345,
     "version": "1.0.0"
   }
   ```

### Registration Process
Agents can register with OrgGPT through:
- Auto-discovery: `POST /remote-agents/discover-and-register`
- Manual registration: `POST /admin/agents`
- Network scanning: `GET /remote-agents/scan-network`

## 🛠️ Development Workflow

1. **Design Phase**
   - User creates workflow visually
   - Configures nodes and connections
   - Sets up agent metadata

2. **Testing Phase**
   - Test individual nodes
   - Validate workflow logic
   - Preview generated code

3. **Generation Phase**
   - Generate agent code
   - Package with dependencies
   - Create deployment artifacts

4. **Deployment Phase**
   - Deploy as standalone service
   - Register with OrgGPT
   - Monitor health and performance

## 🎨 UI/UX Features

### Modern Interface
- **Dark/Light themes** with system preference support
- **Keyboard shortcuts** for productivity
- **Accessibility** with ARIA labels and screen reader support
- **Rich tooltips** for connection and configuration guidance

### Enhanced Node System
- **Connection labels** on hover
- **Port information** with type and requirements
- **Visual indicators** for required connections
- **Configuration validation** with helpful error messages

### Property Inspector
- **Tabbed interface**: Configuration, Connections, Examples, Code
- **Field descriptions** with tooltips
- **Example configurations** with one-click apply
- **Connection details** showing inputs/outputs

## 📦 Technology Stack

### Frontend
- **React** with TypeScript
- **React Flow** for node-based editor
- **Tailwind CSS** for styling
- **Zustand** for state management
- **Vite** for build tooling

### Backend
- **Python** with Flask/FastAPI
- **SQLAlchemy** for database
- **Jinja2** for code generation
- **Docker** for containerization

## 🚦 Current Status

### Completed Features ✅
- Visual workflow designer
- Node palette with 29+ node types
- Enhanced UI/UX with modern design
- Keyboard shortcuts system
- Theme support (dark/light)
- Connection information display
- Property inspector with tabs
- Basic code generation
- Workflow persistence

### Planned Features 🚧
- Advanced testing interface
- Deployment automation
- Version control integration
- Collaborative editing
- Template marketplace
- Performance monitoring
- Advanced debugging tools

## 🎯 Success Metrics

An agent built with Agent Builder is successful when it:
1. **Integrates seamlessly** with OrgGPT
2. **Works independently** when needed
3. **Handles errors gracefully**
4. **Responds quickly** to requests
5. **Maintains high availability**
6. **Provides clear responses** to users

## 📚 Related Documentation

- [TESTING.md](./TESTING.md) - Testing procedures
- [README.md](./README.md) - Quick start guide
- [VALIDATION_REPORT.md](./backend/VALIDATION_REPORT.md) - System validation

## 🤝 Contributing

When adding new features, ensure they:
- Follow the OrgGPT integration standards
- Maintain the no-code/low-code philosophy
- Include proper error handling
- Support both dark and light themes
- Are accessible to all users
- Include comprehensive tooltips/documentation

---

**Remember**: The ultimate goal is to democratize AI agent creation, allowing anyone to build sophisticated agents that can integrate with OrgGPT or work independently, without needing to write code.