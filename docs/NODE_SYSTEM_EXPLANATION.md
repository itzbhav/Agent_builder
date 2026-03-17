# How Nodes Work in AgentBuilder

## Overview
Nodes are the fundamental building blocks of the AgentBuilder system. They represent actions, logic, integrations, and data transformations that can be visually connected to create workflows. Here's a detailed explanation using the Notion Integration node as an example.

## Node Architecture Flow

### 1. Backend Node Definition

Each node is a Python class that inherits from `BaseNode` and implements three key methods:

```python
class NotionIntegrationNode(BaseNode):
    def get_definition(self) -> NodeDefinition:
        # Returns metadata about the node
        
    async def execute(self, context: Dict[str, Any]) -> Any:
        # Executes the node's logic during workflow runtime
        
    def generate_code(self, language: str = "python") -> str:
        # Generates code for agent deployment
```

#### Node Definition Structure:
- **ID**: Unique identifier (`notion_integration`)
- **Name**: Display name ("Notion Integration")
- **Category**: Node type (INTEGRATION, ACTION, LOGIC, etc.)
- **Icon**: Visual emoji/icon ("📝")
- **Inputs/Outputs**: Connection ports with types
- **Config Schema**: JSON Schema defining configuration fields

### 2. Node Registration

Nodes are registered in `backend/nodes/base.py` in the `NODE_REGISTRY`:

```python
NODE_REGISTRY = {
    'notion_integration': lambda: import_node('nodes.integrations.notion', 'NotionIntegrationNode'),
    # ... other nodes
}
```

This registry allows dynamic loading of node classes when needed.

### 3. API Exposure

The backend exposes node definitions through FastAPI endpoints:

```python
@app.get("/api/nodes")
async def get_nodes():
    # Returns all node definitions grouped by category
    
@app.get("/api/nodes/{node_type}")
async def get_node(node_type: str):
    # Returns specific node definition
```

### 4. Frontend Data Flow

#### a) Loading Node Definitions
The frontend loads all available nodes on startup:

```typescript
// frontend/src/store/workflowStore.ts
loadNodeDefinitions: async () => {
    const response = await nodeApi.getAllNodes();
    // Stores definitions for use in UI
}
```

#### b) Node Rendering
Nodes are rendered using React Flow with custom components:

```typescript
// frontend/src/components/nodes/CustomNode.tsx
const CustomNode: React.FC = ({ id, data, selected }) => {
    const definition = nodeDefinitions[node.type];
    // Renders node with inputs, outputs, and visual styling
}
```

### 5. Node Configuration

Each node has a configuration schema that defines its settings:

```json
{
  "api_token": {
    "type": "string",
    "title": "Notion API Token",
    "format": "password"
  },
  "operation": {
    "type": "string",
    "enum": ["query_database", "create_page", ...],
    "title": "Operation"
  }
}
```

The Property Inspector component renders these fields dynamically based on the schema.

## Example: Notion Node Flow

### 1. Backend Definition (notion.py)
```python
class NotionIntegrationNode(BaseNode):
    def get_definition(self):
        return NodeDefinition(
            id="notion_integration",
            name="Notion Integration",
            category=NodeCategory.INTEGRATION,
            inputs=[
                NodePort(id="trigger", name="Trigger", type="any"),
                NodePort(id="query_data", name="Query Data", type="object")
            ],
            outputs=[
                NodePort(id="result", name="Result", type="object"),
                NodePort(id="error", name="Error", type="object")
            ],
            config=NodeConfig(schema={...})
        )
```

### 2. Frontend Display
- Shows in the Integration category of the node palette
- Displays with red color scheme (integration nodes)
- Shows 📝 icon
- Has 2 input ports on the left, 2 output ports on the right

### 3. Workflow Execution
When a workflow runs:
1. The `execute()` method is called with input data
2. Makes API calls to Notion based on configuration
3. Returns results through output ports
4. Errors route through the error output

### 4. Code Generation
For agent deployment, the `generate_code()` method creates standalone Python code:
```python
async def notion_integration_node_abc123(input_data, context):
    # Generated code that performs Notion operations
    # without requiring the node framework
```

## Node Categories

1. **Triggers** (Green): Entry points (webhooks, schedules)
2. **Actions** (Blue): Operations (HTTP requests, database queries)
3. **Logic** (Purple): Control flow (conditionals, loops)
4. **Transform** (Amber): Data manipulation
5. **Integration** (Red): External services (Notion, Slack, Jira)
6. **Agent Core** (Violet): AI capabilities (LLM, memory, routing)

## Key Features

1. **Visual Connections**: Nodes connect via typed ports ensuring data compatibility
2. **Dynamic Configuration**: JSON Schema drives automatic UI generation
3. **Async Execution**: Nodes run asynchronously for performance
4. **Code Generation**: Workflows compile to standalone Python agents
5. **Error Handling**: Built-in error outputs for robust workflows

## Adding New Nodes

To add a new node:
1. Create a Python class inheriting from `BaseNode`
2. Implement the three required methods
3. Add to `NODE_REGISTRY`
4. The frontend automatically discovers and displays it

This architecture enables a fully visual programming experience while generating production-ready code.