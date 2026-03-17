# AgentBuilder Quick Start Guide

## 🚀 5-Minute Setup

### Prerequisites
- Python 3.8+ installed
- Node.js 16+ installed
- Git installed

### Step 1: Clone and Setup Backend
```bash
# Clone the repository (if not already done)
cd /home/kots17/AgentBuilder/AgentBuilder/Builder

# Setup Python virtual environment
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the backend server
python main.py
```

The backend API will start on http://localhost:8000

### Step 2: Setup Frontend
```bash
# In a new terminal
cd /home/kots17/AgentBuilder/AgentBuilder/Builder/frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend will start on http://localhost:5173

## 🎯 Creating Your First Agent

### 1. Open the Visual Designer
Navigate to http://localhost:5173 in your browser

### 2. Create a Simple Workflow

1. **Add an HTTP Endpoint node**:
   - Drag "HTTP Endpoint" from the Trigger section
   - Configure: Path = "/hello", Method = "POST"

2. **Add an LLM Intent Processor**:
   - Drag "LLM Intent Processor" from AI/Agent section
   - Connect the HTTP Endpoint to it

3. **Add a Response node**:
   - Drag "Response" from Action section
   - Connect the LLM processor to it
   - Configure: Format = "json"

### 3. Save and Generate Agent

1. Click "Save Workflow" in the toolbar
2. Click "Generate Agent"
3. Download the generated agent package

### 4. Run Your Agent

```bash
# Extract the downloaded agent
unzip agent_[workflow-id].zip
cd agent_[workflow-id]

# Install agent dependencies
pip install -r requirements.txt

# Run the agent
python agent.py
```

Your agent is now running on http://localhost:5001

### 5. Test Your Agent

```bash
curl -X POST http://localhost:5001/hello \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, agent!"}'
```

## 📚 Example Workflows

### 1. Slack Notification Agent
```json
{
  "name": "Slack Notifier",
  "nodes": [
    {"type": "http_endpoint", "config": {"path": "/notify"}},
    {"type": "slack_integration", "config": {"action": "send_message"}},
    {"type": "response", "config": {"format": "json"}}
  ]
}
```

### 2. Data Processing Pipeline
```json
{
  "name": "Data Processor",
  "nodes": [
    {"type": "schedule", "config": {"cron": "0 */6 * * *"}},
    {"type": "database", "config": {"query": "SELECT * FROM events"}},
    {"type": "filter", "config": {"condition": "status == 'pending'"}},
    {"type": "map_data", "config": {"mapping": {"id": "event_id"}}},
    {"type": "http_request", "config": {"url": "https://api.example.com/process"}}
  ]
}
```

### 3. AI Customer Support Agent
```json
{
  "name": "Support Agent",
  "nodes": [
    {"type": "http_endpoint", "config": {"path": "/support"}},
    {"type": "short_term_memory", "config": {"max_items": 10}},
    {"type": "intent_router", "config": {"fuzzy_matching": {"enabled": true}}},
    {"type": "rag_retriever", "config": {"collection": "support_docs"}},
    {"type": "llm_intent_processor", "config": {"model": "gpt-3.5-turbo"}},
    {"type": "response_formatter", "config": {"template": "support_response"}}
  ]
}
```

## 🔧 Configuration

### LLM Provider Setup
1. Click the settings icon in the toolbar
2. Select "LLM Configuration"
3. Add your API keys for:
   - OpenAI
   - Anthropic
   - Google AI
   - Or configure local models (Ollama)

### Environment Variables
Create a `.env` file in the backend directory:
```env
OPENAI_API_KEY=your-key-here
ANTHROPIC_API_KEY=your-key-here
DATABASE_URL=postgresql://user:pass@localhost/agentbuilder
REDIS_URL=redis://localhost:6379
```

## 🎨 Advanced Features

### Using Memory Nodes
Memory nodes allow agents to remember context:
- **Short Term Memory**: Session-based memory
- **Long Term Memory**: Persistent storage using vector databases
- **Memory Manager**: Coordinates multiple memory systems

### Intent Routing with Fuzzy Matching
The Intent Router node supports:
- Fuzzy string matching for flexible intent detection
- Multi-action support for complex requests
- Custom intent aliases

### Task Decomposition
The Task Decomposer node can:
- Break complex requests into subtasks
- Generate execution plans
- Support different decomposition strategies

## 📖 Next Steps

1. **Explore Node Documentation**: Check `/api/nodes` endpoint
2. **Import Example Workflows**: Use the import feature
3. **Join Community**: Report issues on GitHub
4. **Build Custom Nodes**: Extend the platform

## 🆘 Troubleshooting

### Backend won't start
- Check Python version: `python --version` (needs 3.8+)
- Ensure all dependencies installed: `pip install -r requirements.txt`
- Check port 8000 is available

### Frontend build errors
- Clear npm cache: `npm cache clean --force`
- Delete node_modules and reinstall: `rm -rf node_modules && npm install`
- Check Node version: `node --version` (needs 16+)

### Agent generation fails
- Ensure workflow is valid (no disconnected nodes)
- Check backend logs for detailed errors
- Verify write permissions in storage directory

## 🤝 Getting Help

- API Documentation: http://localhost:8000/docs
- GitHub Issues: [Report bugs and request features]
- Community Discord: [Join discussions]

---

Happy Agent Building! 🎉