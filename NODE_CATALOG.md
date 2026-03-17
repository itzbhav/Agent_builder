# AgentBuilder Node Catalog

This comprehensive catalog documents all 35 nodes available in the AgentBuilder system, organized by category.

## Table of Contents
- [Trigger Nodes (3)](#trigger-nodes)
- [Action Nodes (2)](#action-nodes)
- [Integration Nodes (8)](#integration-nodes)
- [Logic Nodes (3)](#logic-nodes)
- [Transform Nodes (3)](#transform-nodes)
- [Output Nodes (2)](#output-nodes)
- [Agent Core Nodes (14)](#agent-core-nodes)

---

## Trigger Nodes

Trigger nodes are entry points that initiate workflow execution.

### 1. HTTP Endpoint 
**ID**: `http_endpoint`  
**Description**: Creates an HTTP endpoint that triggers the workflow

**Outputs**:
- `request` (object): Incoming HTTP request data

**Configuration**:
```json
{
  "path": "/process",        // API endpoint path
  "method": "POST",          // HTTP Method: GET, POST, PUT, DELETE, PATCH
  "auth": {
    "type": "none",          // Options: none, api_key, bearer, basic
    "config": {}
  }
}
```

**Use Cases**:
- Creating REST API endpoints
- Webhook receivers
- Form submission handlers
- API gateway integration

---

### 2. Schedule Trigger 
**ID**: `schedule`  
**Description**: Triggers workflow on a cron schedule

**Outputs**:
- `trigger` (object): Schedule trigger data

**Configuration**:
```json
{
  "cron": "0 * * * *",       // Cron expression
  "timezone": "UTC",         // Timezone
  "enabled": true,
  "metadata": {}
}
```

**Use Cases**:
- Periodic data synchronization
- Scheduled reports
- Cleanup tasks
- Monitoring and alerts

---

### 3. Webhook Trigger 
**ID**: `webhook_trigger`  
**Description**: Listens for incoming webhooks from external services

**Outputs**:
- `payload` (object): Webhook payload data
- `headers` (object): HTTP headers
- `query` (object): Query parameters

**Configuration**:
```json
{
  "path": "/webhook",
  "method": "POST",
  "secret": "",              // Webhook secret for validation
  "validation": {
    "enabled": false,
    "type": "hmac_sha256"
  }
}
```

**Use Cases**:
- GitHub/GitLab webhooks
- Payment processor callbacks
- Third-party service integrations
- Event-driven architectures

---

## Action Nodes

Action nodes perform operations and interact with external systems.

### 1. HTTP Request 
**ID**: `http_request`  
**Description**: Makes HTTP requests to external APIs

**Inputs**:
- `trigger` (any, required): Trigger to execute the request

**Outputs**:
- `response` (object): HTTP response data
- `error` (object): Error output if request fails

**Configuration**:
```json
{
  "url": "https://api.example.com/data",
  "method": "GET",
  "headers": {
    "Authorization": "Bearer {{token}}"
  },
  "body": {},
  "auth": {
    "type": "bearer",
    "token": "{{env.API_TOKEN}}"
  },
  "timeout": 30000,
  "retries": 3
}
```

**Features**:
- Variable substitution with `{{variable}}` syntax
- Multiple authentication methods
- Automatic retries
- Response parsing (JSON/XML/Text)

---

### 2. Code Execution 
**ID**: `code_execution`  
**Description**: Executes custom code (Python/JavaScript)

**Inputs**:
- `input` (any, required): Input data for the code

**Outputs**:
- `output` (any): Code execution result
- `error` (object): Error if execution fails

**Configuration**:
```json
{
  "language": "python",      // Options: python, javascript
  "code": "# Your code here\nreturn input_data",
  "timeout": 30000,
  "sandbox": true,
  "imports": ["json", "datetime"]
}
```

**Use Cases**:
- Custom data transformations
- Complex calculations
- Integration glue code
- Prototyping logic

---

## Integration Nodes

Integration nodes connect to specific external services and APIs.

### 1. Database 
**ID**: `database`  
**Description**: Connects to SQL/NoSQL databases

**Inputs**:
- `trigger` (any, required): Trigger to execute query

**Outputs**:
- `result` (object): Query results
- `error` (object): Database errors

**Configuration**:
```json
{
  "db_type": "postgresql",   // Options: postgresql, mysql, mongodb, redis
  "operation": "query",      // Options: query, insert, update, delete
  "query": "SELECT * FROM users WHERE id = $1",
  "parameters": ["{{user_id}}"],
  "connection": {
    "host": "localhost",
    "port": 5432,
    "database": "mydb",
    "pool_size": 10
  }
}
```

---

### 2. Slack Integration 
**ID**: `slack_integration`  
**Description**: Integrates with Slack for messaging and workspace operations

**Inputs**:
- `trigger` (any, required): Trigger to execute action

**Outputs**:
- `result` (object): Operation result
- `error` (object): Error details

**Configuration**:
```json
{
  "action": "send_message",  // Options: send_message, create_channel, search, etc.
  "channel": "#general",
  "text": "Hello from AgentBuilder!",
  "attachments": [],
  "token": "{{env.SLACK_TOKEN}}"
}
```

**Available Actions**:
- send_message
- create_channel
- invite_user
- search_messages
- upload_file
- get_user_info

---

### 3. GitHub Integration 
**ID**: `github_integration`  
**Description**: GitHub repository and issue management

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): GitHub API response
- `error` (object): Error details

**Configuration**:
```json
{
  "action": "create_issue",
  "repository": "owner/repo",
  "title": "New Issue",
  "body": "Issue description",
  "labels": ["bug", "enhancement"],
  "assignees": ["username"]
}
```

**Available Actions**:
- create_issue
- update_issue
- close_issue
- create_pr
- merge_pr
- create_comment
- create_release

---

### 4. Jira Integration 
**ID**: `jira_integration`  
**Description**: Jira issue tracking and project management

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): Jira API response
- `error` (object): Error details

**Configuration**:
```json
{
  "action": "create_issue",
  "project": "PROJ",
  "issue_type": "Bug",
  "summary": "Issue title",
  "description": "Issue description",
  "priority": "High",
  "components": ["Backend"],
  "custom_fields": {}
}
```

---

### 5. Email Integration 
**ID**: `email_integration`  
**Description**: Send emails via SMTP or email services

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): Send status
- `error` (object): Error details

**Configuration**:
```json
{
  "provider": "smtp",        // Options: smtp, sendgrid, ses
  "to": ["recipient@example.com"],
  "subject": "Email Subject",
  "body": "Email body",
  "html": "<h1>HTML content</h1>",
  "attachments": [],
  "smtp_config": {
    "host": "smtp.gmail.com",
    "port": 587,
    "secure": true
  }
}
```

---

### 6. Salesforce Integration 
**ID**: `salesforce_integration`  
**Description**: Salesforce CRM operations

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): Salesforce API response
- `error` (object): Error details

**Configuration**:
```json
{
  "action": "create_record",
  "object": "Contact",
  "fields": {
    "FirstName": "John",
    "LastName": "Doe",
    "Email": "john@example.com"
  }
}
```

---

### 7. Notion Integration 
**ID**: `notion_integration`  
**Description**: Notion workspace and database operations

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): Notion API response
- `error` (object): Error details

**Configuration**:
```json
{
  "action": "create_page",
  "parent_id": "database_id",
  "properties": {
    "Name": {"title": [{"text": {"content": "New Page"}}]},
    "Status": {"select": {"name": "In Progress"}}
  }
}
```

---

### 8. Generic API 🔌
**ID**: `generic_api`  
**Description**: Configure any REST/GraphQL API

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `response` (object): API response
- `error` (object): Error details

**Configuration**:
```json
{
  "base_url": "https://api.service.com",
  "endpoint": "/v1/resource",
  "method": "POST",
  "auth_type": "oauth2",
  "headers": {},
  "query_params": {},
  "body_type": "json",
  "response_type": "json"
}
```

---

## Logic Nodes

Logic nodes control workflow execution flow.

### 1. Conditional 
**ID**: `conditional`  
**Description**: If/else branching based on conditions

**Inputs**:
- `input` (any, required): Data to evaluate

**Outputs**:
- `true` (any): Output when condition is true
- `false` (any): Output when condition is false

**Configuration**:
```json
{
  "condition": {
    "type": "comparison",    // Options: comparison, expression, multiple
    "operator": "equals",    // Options: equals, contains, greater_than, etc.
    "field": "status",
    "value": "active"
  },
  "multiple_conditions": {
    "operator": "AND",       // Options: AND, OR
    "conditions": []
  }
}
```

---

### 2. Loop 
**ID**: `loop`  
**Description**: Iterate over arrays or repeat operations

**Inputs**:
- `items` (array, required): Items to iterate over

**Outputs**:
- `item` (any): Current item in iteration
- `completed` (array): All processed items

**Configuration**:
```json
{
  "type": "for_each",        // Options: for_each, while, for_range
  "max_iterations": 1000,
  "batch_size": 10,
  "parallel": false,
  "continue_on_error": true
}
```

---

### 3. Try/Catch 
**ID**: `try_catch`  
**Description**: Error handling and recovery

**Inputs**:
- `input` (any, required): Input to try block

**Outputs**:
- `success` (any): Output on success
- `error` (object): Error details on failure

**Configuration**:
```json
{
  "retries": 3,
  "retry_delay": 1000,
  "error_types": ["network", "timeout"],
  "fallback_value": null,
  "log_errors": true
}
```

---

## Transform Nodes

Transform nodes manipulate and process data.

### 1. Map Data 
**ID**: `map_data`  
**Description**: Transform data structures using mappings

**Inputs**:
- `input` (any, required): Input data to transform

**Outputs**:
- `output` (any): Transformed data

**Configuration**:
```json
{
  "mapping": {
    "user_id": "{{id}}",
    "full_name": "{{firstName}} {{lastName}}",
    "email": "{{contact.email}}",
    "age": "{{profile.age | number}}",
    "created": "{{createdAt | date}}"
  },
  "defaults": {
    "status": "active"
  },
  "remove_nulls": true
}
```

---

### 2. Filter 
**ID**: `filter`  
**Description**: Filter arrays based on conditions

**Inputs**:
- `input` (array, required): Array to filter

**Outputs**:
- `output` (array): Filtered array

**Configuration**:
```json
{
  "condition": {
    "field": "status",
    "operator": "equals",
    "value": "active"
  },
  "multiple": {
    "operator": "AND",
    "conditions": []
  },
  "limit": 100
}
```

---

### 3. Aggregate 
**ID**: `aggregate`  
**Description**: Aggregate data using various operations

**Inputs**:
- `input` (array, required): Data to aggregate

**Outputs**:
- `output` (object): Aggregated results

**Configuration**:
```json
{
  "operations": [
    {
      "type": "count",
      "field": "*",
      "as": "total"
    },
    {
      "type": "sum",
      "field": "amount",
      "as": "total_amount"
    },
    {
      "type": "average",
      "field": "rating",
      "as": "avg_rating"
    }
  ],
  "group_by": ["category", "status"]
}
```

---

## Output Nodes

Output nodes format and deliver results.

### 1. Response 
**ID**: `response`  
**Description**: Format and return workflow response

**Inputs**:
- `data` (any, required): Data to return

**Outputs**:
- `response` (object): Formatted response

**Configuration**:
```json
{
  "format": "json",          // Options: json, xml, text, html
  "status_code": 200,
  "headers": {
    "Content-Type": "application/json"
  },
  "transform": {
    "success": true,
    "data": "{{input}}",
    "timestamp": "{{now}}"
  }
}
```

---

### 2. Notification 
**ID**: `notification`  
**Description**: Send notifications through various channels

**Inputs**:
- `trigger` (any, required): Trigger input

**Outputs**:
- `result` (object): Notification status

**Configuration**:
```json
{
  "channel": "email",        // Options: email, slack, webhook, sms
  "template": "notification_template",
  "recipients": ["user@example.com"],
  "priority": "normal",
  "retry_on_failure": true
}
```

---

## Agent Core Nodes

Agent Core nodes provide AI and intelligent processing capabilities.

### 1. LLM Intent Processor 
**ID**: `llm_intent_processor`  
**Description**: Process natural language to extract intent and parameters

**Inputs**:
- `user_input` (string, required): Natural language input
- `context` (object): Conversation context

**Outputs**:
- `intent` (object): Extracted intent
- `parameters` (object): Extracted parameters
- `confidence` (number): Confidence score
- `fallback` (boolean): Whether to use fallback

**Configuration**:
```json
{
  "model": "gpt-3.5-turbo",
  "temperature": 0.7,
  "max_tokens": 150,
  "system_prompt": "Extract intent and parameters from user input",
  "intent_aliases": {
    "help": "get_help",
    "issue": "report_issue"
  },
  "available_tools": [],
  "confidence_threshold": 0.8
}
```

---

### 2. Intent Router 
**ID**: `intent_router`  
**Description**: Route requests based on intent with fuzzy matching

**Inputs**:
- `intent` (object, required): Intent to route
- `context` (object): Routing context

**Outputs**:
- `route` (string): Selected route
- `confidence` (number): Route confidence
- `parameters` (object): Route parameters

**Configuration**:
```json
{
  "routes": {
    "create_ticket": ["create", "new", "add", "ticket"],
    "update_ticket": ["update", "modify", "change"],
    "search": ["find", "search", "look", "query"]
  },
  "fuzzy_matching": {
    "enabled": true,
    "threshold": 0.7,
    "algorithm": "levenshtein"
  },
  "default_route": "unknown"
}
```

---

### 3. RAG Retriever 
**ID**: `rag_retriever`  
**Description**: Retrieve relevant documents using vector similarity

**Inputs**:
- `query` (string, required): Search query
- `documents` (array): Documents to search
- `embeddings` (object): Pre-computed embeddings

**Outputs**:
- `results` (array): Retrieved documents
- `context` (string): Combined context

**Configuration**:
```json
{
  "vector_store": "pinecone",  // Options: pinecone, weaviate, chroma
  "embedding_model": "text-embedding-ada-002",
  "chunk_size": 1000,
  "chunk_overlap": 200,
  "top_k": 5,
  "similarity_threshold": 0.7,
  "rerank": true
}
```

---

### 4. Memory Manager 
**ID**: `memory_manager`  
**Description**: Coordinate short-term and long-term memory

**Inputs**:
- `operation` (string, required): Memory operation
- `content` (any): Content to store
- `metadata` (object): Memory metadata

**Outputs**:
- `result` (any): Operation result
- `consolidated_memories` (array): Consolidated memories
- `stats` (object): Memory statistics

**Configuration**:
```json
{
  "consolidation_threshold": 5,
  "max_short_term_items": 50,
  "retention_policy": {
    "type": "time_based",
    "days": 30
  },
  "importance_scoring": true
}
```

---

### 5. Short-Term Memory 
**ID**: `short_term_memory`  
**Description**: Maintain conversation context and recent interactions

**Inputs**:
- `action` (string, required): store/retrieve/clear
- `data` (any): Data to store

**Outputs**:
- `result` (any): Retrieved or stored data
- `memory_state` (object): Current memory state

**Configuration**:
```json
{
  "max_items": 50,
  "ttl_seconds": 3600,
  "storage_type": "in_memory",
  "deduplication": true
}
```

---

### 6. Long-Term Memory 
**ID**: `long_term_memory`  
**Description**: Persistent storage with vector embeddings

**Inputs**:
- `operation` (string, required): Operation type
- `content` (any): Content to process
- `query` (string): Search query

**Outputs**:
- `result` (any): Operation result
- `similar_memories` (array): Similar memories found

**Configuration**:
```json
{
  "vector_store": "pinecone",
  "embedding_model": "text-embedding-ada-002",
  "namespace": "default",
  "metadata_fields": ["source", "timestamp", "user_id"],
  "similarity_threshold": 0.8
}
```

---

### 7. Chain of Thought 
**ID**: `chain_of_thought`  
**Description**: Step-by-step reasoning for complex problems

**Inputs**:
- `problem` (string, required): Problem to solve
- `context` (object): Additional context

**Outputs**:
- `reasoning` (array): Step-by-step reasoning
- `conclusion` (string): Final conclusion
- `confidence` (number): Confidence in solution

**Configuration**:
```json
{
  "max_steps": 10,
  "model": "gpt-4",
  "temperature": 0.7,
  "show_reasoning": true,
  "validation_enabled": true
}
```

---

### 8. Task Decomposer 
**ID**: `task_decomposer`  
**Description**: Break complex tasks into subtasks

**Inputs**:
- `task` (string, required): Task description
- `constraints` (object): Task constraints

**Outputs**:
- `subtasks` (array): Decomposed subtasks
- `dependencies` (object): Task dependencies
- `estimated_duration` (number): Time estimate

**Configuration**:
```json
{
  "strategy": "hierarchical",   // Options: hierarchical, sequential, parallel
  "max_depth": 3,
  "include_dependencies": true,
  "estimate_duration": true,
  "optimization": "time"        // Options: time, resource, quality
}
```

---

### 9. Plan Executor 
**ID**: `plan_executor`  
**Description**: Execute multi-step plans with monitoring

**Inputs**:
- `plan` (object, required): Execution plan
- `context` (object): Execution context

**Outputs**:
- `results` (array): Step results
- `status` (string): Overall status
- `summary` (object): Execution summary

**Configuration**:
```json
{
  "parallel_execution": true,
  "max_parallel_tasks": 5,
  "timeout_per_step": 60000,
  "continue_on_error": false,
  "progress_tracking": true,
  "rollback_on_failure": true
}
```

---

### 10. Self Reflection 
**ID**: `self_reflection`  
**Description**: Analyze and improve agent responses

**Inputs**:
- `response` (string, required): Response to analyze
- `criteria` (object): Evaluation criteria

**Outputs**:
- `improved_response` (string): Improved version
- `feedback` (object): Improvement feedback
- `score` (number): Quality score

**Configuration**:
```json
{
  "criteria": [
    "accuracy",
    "completeness",
    "clarity",
    "helpfulness"
  ],
  "improvement_iterations": 2,
  "model": "gpt-4",
  "include_explanations": true
}
```

---

### 11. Context Manager 
**ID**: `context_manager`  
**Description**: Manage execution context across nodes

**Inputs**:
- `operation` (string, required): get/set/merge/clear
- `data` (object): Context data

**Outputs**:
- `context` (object): Current context
- `previous` (object): Previous context state

**Configuration**:
```json
{
  "preserve_history": true,
  "max_history_size": 100,
  "merge_strategy": "deep",
  "persistence": "memory",
  "encryption": false
}
```

---

### 12. Field Mapper 
**ID**: `field_mapper`  
**Description**: Map fields between different data schemas

**Inputs**:
- `input_data` (object, required): Source data
- `field_metadata` (object): Field information

**Outputs**:
- `mapped_data` (object): Mapped data
- `validation_errors` (array): Validation errors

**Configuration**:
```json
{
  "mappings": {
    "source_field": "target_field",
    "user.name": "customer_name",
    "id": "external_id"
  },
  "fuzzy_matching": {
    "enabled": true,
    "threshold": 0.8
  },
  "validation": {
    "required_fields": ["id", "name"],
    "type_checking": true
  }
}
```

---

### 13. Tool Router 
**ID**: `tool_router`  
**Description**: Dynamically select and route to appropriate tools

**Inputs**:
- `request` (object, required): Tool request
- `available_tools` (array): Available tools

**Outputs**:
- `selected_tool` (string): Selected tool ID
- `parameters` (object): Tool parameters
- `alternatives` (array): Alternative tools

**Configuration**:
```json
{
  "selection_strategy": "best_match",
  "fallback_enabled": true,
  "tool_registry": {
    "search": ["find", "query", "lookup"],
    "create": ["add", "new", "insert"]
  },
  "confidence_threshold": 0.7
}
```

---

### 14. Response Formatter 
**ID**: `response_formatter`  
**Description**: Format responses using templates

**Inputs**:
- `data` (any, required): Data to format
- `template` (string): Template name

**Outputs**:
- `formatted` (string): Formatted response
- `metadata` (object): Response metadata

**Configuration**:
```json
{
  "template": "default",
  "templates": {
    "default": "Result: {{data}}",
    "error": "Error: {{error.message}}",
    "success": "✓ {{message}}"
  },
  "format": "markdown",        // Options: text, markdown, html
  "include_metadata": true,
  "localization": "en"
}
```

---

## Node Development Guide

### Creating Custom Nodes

To create a custom node, extend the `BaseNode` class:

```python
from nodes.base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig

class CustomNode(BaseNode):
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="custom_node",
            name="Custom Node",
            category=NodeCategory.ACTION,
            description="My custom node",
            icon="🔧",
            inputs=[
                NodePort(
                    id="input",
                    name="Input",
                    type="any",
                    required=True
                )
            ],
            outputs=[
                NodePort(
                    id="output",
                    name="Output",
                    type="any"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "option": {
                            "type": "string",
                            "default": "value"
                        }
                    }
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        # Implementation
        pass
    
    def generate_code(self, language: str = "python") -> str:
        # Code generation
        pass
```

### Best Practices

1. **Error Handling**: Always include error outputs for graceful failure
2. **Variable Substitution**: Support `{{variable}}` syntax in configurations
3. **Async Operations**: Use async/await for I/O operations
4. **Validation**: Validate inputs and configuration
5. **Documentation**: Provide clear descriptions and examples
6. **Testing**: Write unit tests for all node functionality

---

## Common Patterns

### 1. API Integration Pattern
```
HTTP Endpoint → Intent Router → HTTP Request → Response Formatter → Response
```

### 2. Data Processing Pipeline
```
Schedule → Database → Filter → Map Data → Aggregate → Notification
```

### 3. AI-Enhanced Workflow
```
HTTP Endpoint → LLM Intent Processor → Intent Router → Task Decomposer → Plan Executor → Response
```

### 4. Memory-Enabled Agent
```
HTTP Endpoint → Context Manager → Short-Term Memory → LLM Processor → Long-Term Memory → Response
```

---

## Troubleshooting

### Common Issues

1. **Node not loading**: Check dependencies (numpy for memory nodes)
2. **Variable substitution not working**: Ensure correct syntax `{{variable}}`
3. **Authentication failures**: Verify environment variables and credentials
4. **Timeout errors**: Increase timeout in node configuration
5. **Memory errors**: Check memory limits and consolidation settings

### Debug Tips

1. Enable debug logging in node configuration
2. Use the Code Execution node for quick testing
3. Check node outputs in the workflow debugger
4. Validate JSON schemas before saving
5. Test with small data sets first

---
