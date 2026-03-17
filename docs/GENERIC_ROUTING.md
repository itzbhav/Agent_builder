# Generic Routing System for AgentBuilder

## Overview

The AgentBuilder now supports a flexible, generic routing system that works for any workflow without requiring hardcoded node names or routes. This system uses multiple strategies to determine which nodes should execute based on routing decisions.

## How It Works

The routing system uses a multi-layered approach to determine node execution:

### 1. **Direct SourceHandle Matching**
When a router node has multiple output ports, the `sourceHandle` in the edge connection can directly match the route name.

```json
{
  "source": "intent_router",
  "target": "create_handler",
  "sourceHandle": "create_content",  // Matches route "create_content"
  "targetHandle": "input"
}
```

### 2. **Edge Metadata**
Edges can include metadata to specify which route they handle:

```json
{
  "source": "router",
  "target": "handler",
  "sourceHandle": "output",
  "targetHandle": "input",
  "data": {
    "route": "specific_action"
  }
}
```

### 3. **Workflow Configuration Node**
Use the `workflow_config` node to define routing rules at the workflow level:

```json
{
  "type": "workflow_config",
  "config": {
    "routing_rules": [
      {
        "node_id": "my_handler",
        "handles_routes": ["action1", "action2"],
        "route_patterns": ["custom_.*"]
      }
    ]
  }
}
```

### 4. **Node Configuration**
Individual nodes can specify which routes they handle in their configuration:

```json
{
  "id": "handler_node",
  "type": "custom_handler",
  "config": {
    "expected_route": "my_action"
  }
}
```

### 5. **Intelligent Pattern Matching**
The system automatically matches node IDs to routes using pattern recognition:

- `create_content_handler` matches route `create_content`
- `search_handler` matches route `search`
- `handle_update` matches route `update`

Common suffixes like `_handler`, `_node` are ignored for better matching.

### 6. **Semantic Matching**
The system understands common synonyms:

- Routes with "create", "new", "add", "make" match similar node names
- Routes with "search", "find", "query", "get" match similar node names
- Routes with "update", "edit", "modify", "change" match similar node names

## Best Practices

### 1. **Naming Conventions**
Follow consistent naming patterns for automatic routing:

```
Route: create_content
Node ID: create_content_handler

Route: search
Node ID: search_node

Route: process_data
Node ID: process_data_handler
```

### 2. **Use Workflow Config for Complex Routing**
For workflows with non-standard routing needs, add a workflow_config node:

```json
{
  "id": "config",
  "type": "workflow_config",
  "data": {
    "config": {
      "routing_rules": [
        {
          "node_id": "special_handler",
          "handles_routes": ["route1", "route2"],
          "route_patterns": ["special_.*"]
        }
      ]
    }
  }
}
```

### 3. **Router Output Structure**
Ensure your router nodes output the route in a standard format:

```json
{
  "route": "action_name",
  "intent": "user_intent",
  "parameters": {}
}
```

## Example Workflows

### Simple Workflow with Pattern Matching

```json
{
  "nodes": [
    {
      "id": "router",
      "type": "intent_router"
    },
    {
      "id": "create_handler",  // Automatically matches "create" route
      "type": "custom_node"
    },
    {
      "id": "search_handler",  // Automatically matches "search" route
      "type": "custom_node"
    }
  ]
}
```

### Advanced Workflow with Configuration

```json
{
  "nodes": [
    {
      "id": "config",
      "type": "workflow_config",
      "config": {
        "routing_rules": [
          {
            "node_id": "complex_handler",
            "handles_routes": ["action1", "action2"],
            "route_patterns": ["custom_.*", "special_.*"]
          }
        ]
      }
    },
    {
      "id": "router",
      "type": "intent_router"
    },
    {
      "id": "complex_handler",
      "type": "custom_node"
    }
  ]
}
```

## Migration Guide

To migrate existing workflows to use generic routing:

1. **Update Node IDs**: Rename nodes to follow naming conventions
   - `node_123` → `create_content_handler`
   - `api_call` → `search_api_handler`

2. **Add Workflow Config**: For complex routing, add a workflow_config node

3. **Update Router Output**: Ensure routers output `route` field

4. **Test Routing**: Use debug logs to verify routing decisions

## Debugging

Enable debug logging to see routing decisions:

```python
# The runtime logs routing decisions
[WORKFLOW_RUNTIME] Checking route for search_handler: sourceHandle=routed_actions, current_route=search
[WORKFLOW_RUNTIME] Node search_handler SHOULD execute (pattern match: search ~ search)
```

## Supported Router Nodes

The generic routing system works with any node that outputs routing decisions:

- `intent_router`
- `tool_router`
- `conditional`
- Any custom router that outputs a `route` field

## Future Enhancements

- Visual routing configuration in the UI
- Route testing and validation tools
- Performance optimizations for large workflows
- Machine learning-based route prediction