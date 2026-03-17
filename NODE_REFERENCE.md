# AgentBuilder Node Quick Reference

A quick reference guide for all 35 nodes in AgentBuilder, organized by category with common usage patterns.

##  Trigger Nodes (3)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  HTTP Endpoint | `http_endpoint` | REST API endpoints | `path`, `method`, `auth` |
|  Schedule Trigger | `schedule` | Cron-based triggers | `cron`, `timezone` |
|  Webhook Trigger | `webhook_trigger` | External webhooks | `path`, `secret`, `validation` |

##  Action Nodes (2)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  HTTP Request | `http_request` | Call external APIs | `url`, `method`, `headers` |
|  Code Execution | `code_execution` | Run custom code | `language`, `code`, `timeout` |

## 🔌 Integration Nodes (8)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  Database | `database` | SQL/NoSQL queries | `db_type`, `query`, `connection` |
|  Slack | `slack_integration` | Slack messaging | `action`, `channel`, `token` |
|  GitHub | `github_integration` | GitHub operations | `action`, `repository` |
|  Jira | `jira_integration` | Issue tracking | `action`, `project`, `issue_type` |
|  Email | `email_integration` | Send emails | `provider`, `to`, `subject` |
|  Salesforce | `salesforce_integration` | CRM operations | `action`, `object`, `fields` |
|  Notion | `notion_integration` | Workspace ops | `action`, `parent_id` |
|  Generic API | `generic_api` | Any REST API | `base_url`, `endpoint`, `auth_type` |

##  Logic Nodes (3)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  Conditional | `conditional` | If/else branching | `condition`, `operator` |
|  Loop | `loop` | Iteration | `type`, `max_iterations` |
|  Try/Catch | `try_catch` | Error handling | `retries`, `fallback_value` |

##  Transform Nodes (3)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  Map Data | `map_data` | Transform structure | `mapping`, `defaults` |
|  Filter | `filter` | Filter arrays | `condition`, `operator` |
|  Aggregate | `aggregate` | Data aggregation | `operations`, `group_by` |

##  Output Nodes (2)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  Response | `response` | Format response | `format`, `status_code` |
|  Notification | `notification` | Send notifications | `channel`, `template` |

##  Agent Core Nodes (14)
| Node | ID | Purpose | Key Config |
|------|-----|---------|------------|
|  LLM Intent | `llm_intent_processor` | Extract intent from NL | `model`, `system_prompt` |
|  Intent Router | `intent_router` | Route by intent | `routes`, `fuzzy_matching` |
|  RAG Retriever | `rag_retriever` | Vector search | `vector_store`, `top_k` |
|  Memory Manager | `memory_manager` | Coordinate memories | `consolidation_threshold` |
|  Short-Term Memory | `short_term_memory` | Session memory | `max_items`, `ttl_seconds` |
|  Long-Term Memory | `long_term_memory` | Persistent memory | `vector_store`, `namespace` |
|  Chain of Thought | `chain_of_thought` | Step reasoning | `max_steps`, `model` |
|  Task Decomposer | `task_decomposer` | Break down tasks | `strategy`, `max_depth` |
|  Plan Executor | `plan_executor` | Execute plans | `parallel_execution` |
|  Self Reflection | `self_reflection` | Improve responses | `criteria`, `iterations` |
|  Context Manager | `context_manager` | Manage context | `preserve_history` |
|  Field Mapper | `field_mapper` | Map data fields | `mappings`, `fuzzy_matching` |
|  Tool Router | `tool_router` | Select tools | `selection_strategy` |
|  Response Formatter | `response_formatter` | Format output | `template`, `format` |

##  Common Workflow Patterns

### 1. Simple API Endpoint
```
HTTP Endpoint → HTTP Request → Response
```

### 2. Scheduled Data Sync
```
Schedule → Database → Transform → HTTP Request
```

### 3. AI Chat Agent
```
HTTP Endpoint → LLM Intent → Intent Router → [Actions] → Response Formatter → Response
```

### 4. Data Pipeline
```
Webhook → Filter → Map Data → Aggregate → Database
```

### 5. Smart Agent with Memory
```
HTTP Endpoint → Context Manager → Short-Term Memory → LLM Intent → Tool Router → Response
```

### 6. Error-Resilient Integration
```
Trigger → Try/Catch → HTTP Request → Conditional → [Success/Error Path]
```

##  Variable Substitution

Use `{{variable}}` syntax in configurations:
- `{{env.API_KEY}}` - Environment variables
- `{{input.field}}` - Input data fields
- `{{context.user_id}}` - Context variables
- `{{now}}` - Current timestamp

##  Quick Start Examples

### Create REST API
```json
{
  "nodes": [
    {"id": "endpoint", "type": "http_endpoint", "config": {"path": "/api/users"}},
    {"id": "db", "type": "database", "config": {"query": "SELECT * FROM users"}},
    {"id": "response", "type": "response", "config": {"format": "json"}}
  ],
  "edges": [
    {"source": "endpoint", "target": "db"},
    {"source": "db", "target": "response"}
  ]
}
```

### Slack Bot
```json
{
  "nodes": [
    {"id": "webhook", "type": "webhook_trigger", "config": {"path": "/slack"}},
    {"id": "llm", "type": "llm_intent_processor", "config": {"model": "gpt-3.5-turbo"}},
    {"id": "slack", "type": "slack_integration", "config": {"action": "send_message"}},
  ],
  "edges": [
    {"source": "webhook", "target": "llm"},
    {"source": "llm", "target": "slack"}
  ]
}
```

### Data ETL Pipeline
```json
{
  "nodes": [
    {"id": "schedule", "type": "schedule", "config": {"cron": "0 * * * *"}},
    {"id": "extract", "type": "database", "config": {"query": "SELECT * FROM source"}},
    {"id": "transform", "type": "map_data", "config": {"mapping": {"old": "new"}}},
    {"id": "load", "type": "http_request", "config": {"url": "https://api.target.com"}}
  ],
  "edges": [
    {"source": "schedule", "target": "extract"},
    {"source": "extract", "target": "transform"},
    {"source": "transform", "target": "load"}
  ]
}
```

##  Node Categories Summary

| Category | Count | Primary Use |
|----------|-------|-------------|
| Trigger | 3 | Workflow initiation |
| Action | 2 | External operations |
| Integration | 8 | Service connections |
| Logic | 3 | Flow control |
| Transform | 3 | Data manipulation |
| Output | 2 | Result delivery |
| Agent Core | 14 | AI capabilities |
| **Total** | **35** | |

##  Finding the Right Node

### Need to...
- **Start a workflow?** → Use Trigger nodes
- **Call an API?** → Use HTTP Request or Integration nodes
- **Process data?** → Use Transform nodes
- **Add conditions?** → Use Logic nodes
- **Add AI?** → Use Agent Core nodes
- **Return results?** → Use Output nodes

### Common Combinations
- **API + AI**: HTTP Endpoint → LLM Intent → Response
- **Scheduled Job**: Schedule → Database → Notification
- **Smart Router**: Intent Router → Tool Router → [Multiple Actions]
- **Data Pipeline**: Trigger → Transform → Filter → Aggregate → Output

##  Pro Tips

1. **Chain nodes** for complex workflows
2. **Use variables** for dynamic configuration
3. **Add Try/Catch** for error resilience
4. **Use Context Manager** to share state
5. **Combine memories** for intelligent agents
6. **Test with Code Execution** node first

---
