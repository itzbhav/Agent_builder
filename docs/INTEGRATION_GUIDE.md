# Agent Builder - Integration Guide

## 🔗 OrgGPT Integration Guide

This guide explains how agents created with Agent Builder integrate with the OrgGPT ecosystem.

## Overview

```mermaid
graph LR
    User[User] --> OrgGPT[OrgGPT Orchestrator]
    OrgGPT --> Discovery[Service Discovery]
    Discovery --> Agent1[Jira Agent]
    Discovery --> Agent2[Custom Agent]
    Discovery --> Agent3[Your Agent]
    
    Builder[Agent Builder] -.->|Creates| Agent3
```

## Integration Flow

### 1. Agent Creation in Agent Builder

When you create an agent in Agent Builder, it generates:

```python
# main.py - Entry point with OrgGPT-compatible endpoints
from flask import Flask, request, jsonify
from agent_core import YourAgent

app = Flask(__name__)
agent = YourAgent()

@app.route('/process', methods=['POST'])
def process():
    """Main processing endpoint for OrgGPT requests"""
    data = request.json
    result = agent.process_request(
        message=data.get('message'),
        context=data.get('context', {}),
        intent=data.get('intent'),
        entities=data.get('entities', {})
    )
    return jsonify(result)

@app.route('/discover', methods=['GET'])
def discover():
    """Discovery endpoint for OrgGPT registration"""
    return jsonify({
        "agent_id": agent.agent_id,
        "name": agent.name,
        "agent_type": agent.agent_type,
        "description": agent.description,
        "capabilities": agent.get_capabilities(),
        "version": agent.version,
        "endpoint_url": f"http://{HOST}:{PORT}"
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "uptime": agent.get_uptime(),
        "version": agent.version
    })
```

### 2. Agent Registration with OrgGPT

#### Option A: Auto-Discovery (Recommended)
```bash
# From OrgGPT, discover and register your agent
curl -X POST http://orggpt-host/remote-agents/discover-and-register \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://your-agent-host:5001",
    "name": "Your Agent Name",
    "agent_type": "custom"
  }'
```

#### Option B: Manual Registration
```bash
curl -X POST http://orggpt-host/admin/agents \
  -H "Content-Type: application/json" \
  -H "X-API-Key: admin-key" \
  -d '{
    "name": "Your Agent Name",
    "agent_type": "custom",
    "endpoint_url": "http://your-agent-host:5001",
    "api_key": "optional-agent-key",
    "is_active": true
  }'
```

### 3. How OrgGPT Routes to Your Agent

1. **User sends message** to OrgGPT
2. **OrgGPT analyzes intent** using its LLM
3. **Queries agent registry** for matching capabilities
4. **Scores agents** based on:
   - Capability match
   - Agent availability
   - Recent performance
5. **Routes request** to best matching agent
6. **Your agent processes** the request
7. **Returns response** to OrgGPT
8. **OrgGPT delivers** to user

## Message Flow Example

### User Message → OrgGPT
```json
{
  "message": "Create a high priority bug ticket for login issue",
  "user_id": "user123",
  "session_id": "session456"
}
```

### OrgGPT → Your Agent
```json
{
  "message": "Create a high priority bug ticket for login issue",
  "session_id": "session456",
  "context": {
    "user_id": 1,
    "organization_id": 1,
    "conversation_history": []
  },
  "intent": "create_ticket",
  "entities": {
    "priority": "high",
    "type": "bug",
    "description": "login issue"
  }
}
```

### Your Agent → OrgGPT
```json
{
  "response": "I've created a high priority bug ticket for the login issue. Ticket ID: BUG-1234",
  "success": true,
  "agent_id": "your_agent_001",
  "metadata": {
    "ticket_id": "BUG-1234",
    "ticket_url": "https://...",
    "timestamp": "2024-01-23T10:30:00Z"
  }
}
```

## Capability Declaration

Your agent must declare its capabilities for OrgGPT to route appropriately:

```python
def get_capabilities(self):
    return [
        {
            "name": "create_ticket",
            "description": "Create tickets in the ticketing system",
            "priority": 100,
            "parameters": {
                "title": "string",
                "description": "string",
                "priority": "string",
                "type": "string"
            }
        },
        {
            "name": "update_ticket",
            "description": "Update existing tickets",
            "priority": 90,
            "parameters": {
                "ticket_id": "string",
                "updates": "object"
            }
        }
    ]
```

## Best Practices

### 1. Implement Robust Error Handling
```python
@app.route('/process', methods=['POST'])
def process():
    try:
        # Process request
        result = agent.process_request(...)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "response": f"I encountered an error: {str(e)}",
            "success": False,
            "agent_id": agent.agent_id,
            "error": str(e)
        }), 500
```

### 2. Support Intent Aliases
```python
# In your agent_core.py
INTENT_ALIASES = {
    "create_ticket": ["new ticket", "open ticket", "file ticket", "raise ticket"],
    "update_ticket": ["modify ticket", "change ticket", "edit ticket"],
    "close_ticket": ["resolve ticket", "complete ticket", "finish ticket"]
}
```

### 3. Maintain State Between Requests
```python
# Use session_id for context continuity
def process_request(self, message, context, session_id):
    # Retrieve previous context
    session_context = self.get_session_context(session_id)
    
    # Process with context
    result = self.execute_action(message, {**context, **session_context})
    
    # Save updated context
    self.save_session_context(session_id, result.get('context', {}))
    
    return result
```

### 4. Implement Health Monitoring
```python
@app.route('/health', methods=['GET'])
def health():
    checks = {
        "database": check_database_connection(),
        "external_api": check_external_api(),
        "memory": check_memory_usage()
    }
    
    status = "healthy" if all(checks.values()) else "degraded"
    
    return jsonify({
        "status": status,
        "checks": checks,
        "uptime": agent.get_uptime(),
        "version": agent.version
    })
```

## Testing Integration

### 1. Test Discovery Endpoint
```bash
curl http://your-agent:5001/discover
```

### 2. Test Processing
```bash
curl -X POST http://your-agent:5001/process \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test message",
    "session_id": "test123",
    "context": {}
  }'
```

### 3. Test with OrgGPT
```bash
# After registration, send message through OrgGPT
curl -X POST http://orggpt-host/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "your test message",
    "user_id": 1
  }'
```

## Deployment Options

### 1. Docker Deployment
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5001
CMD ["python", "main.py"]
```

### 2. Docker Compose with OrgGPT
```yaml
version: '3.8'
services:
  your-agent:
    build: ./your-agent
    ports:
      - "5001:5001"
    environment:
      - AGENT_NAME=YourAgent
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    networks:
      - orggpt-network

networks:
  orggpt-network:
    external: true
```

### 3. Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: your-agent
spec:
  replicas: 2
  selector:
    matchLabels:
      app: your-agent
  template:
    metadata:
      labels:
        app: your-agent
    spec:
      containers:
      - name: agent
        image: your-agent:latest
        ports:
        - containerPort: 5001
        env:
        - name: AGENT_NAME
          value: "YourAgent"
```

## Monitoring and Debugging

### 1. Enable Logging
```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/process', methods=['POST'])
def process():
    data = request.json
    logger.info(f"Received request: {data.get('message')}")
    # ... process ...
    logger.info(f"Sending response: {result}")
    return jsonify(result)
```

### 2. Track Metrics
```python
from prometheus_client import Counter, Histogram

request_count = Counter('agent_requests_total', 'Total requests')
request_duration = Histogram('agent_request_duration_seconds', 'Request duration')

@request_duration.time()
@request_count.count_exceptions()
def process_request(self, message, context):
    # Your processing logic
    pass
```

## Troubleshooting

### Agent Not Discovered by OrgGPT
1. Check agent is running and accessible
2. Verify `/discover` endpoint returns valid JSON
3. Ensure network connectivity between OrgGPT and agent
4. Check OrgGPT logs for discovery errors

### Requests Not Routed to Agent
1. Verify agent capabilities match user intents
2. Check agent health status
3. Review OrgGPT routing logs
4. Ensure agent is active in registry

### Response Errors
1. Validate response format matches expected structure
2. Check for proper error handling
3. Verify all required fields in response
4. Monitor agent logs for exceptions

## Next Steps

1. **Build your agent** using Agent Builder's visual interface
2. **Generate the code** and review the implementation
3. **Deploy your agent** using preferred method
4. **Register with OrgGPT** using auto-discovery
5. **Test integration** through OrgGPT chat interface
6. **Monitor performance** and iterate as needed

---

For more details, see:
- [AGENT_BUILDER_OVERVIEW.md](./AGENT_BUILDER_OVERVIEW.md) - System overview
- [Agent Templates](./backend/templates/) - Code generation templates
- [OrgGPT Documentation](../../../OrgGPT/README.md) - OrgGPT system docs