import React, { useState, useEffect } from 'react';
import { useWorkflowStore } from '../store/workflowStore';
import { 
  FiBook, 
  FiSettings, 
  FiArrowRight, 
  FiArrowLeft, 
  FiInfo, 
  FiCode,
  FiPlay,
  FiZap,
  FiDatabase,
  FiFilter,
  FiSend,
  FiCpu,
  FiSearch
} from 'react-icons/fi';
import clsx from 'clsx';

interface NodeDocProps {
  nodeId: string;
  name: string;
  category: string;
  description: string;
  icon: string;
  inputs: any[];
  outputs: any[];
  config: any;
}

const categoryIcons: Record<string, any> = {
  trigger: FiZap,
  action: FiPlay,
  integration: FiDatabase,
  logic: FiFilter,
  transform: FiCode,
  output: FiSend,
  agent_core: FiCpu
};

const categoryColors: Record<string, string> = {
  trigger: 'bg-green-100 text-green-700 border-green-200',
  action: 'bg-blue-100 text-blue-700 border-blue-200',
  integration: 'bg-purple-100 text-purple-700 border-purple-200',
  logic: 'bg-orange-100 text-orange-700 border-orange-200',
  transform: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  output: 'bg-red-100 text-red-700 border-red-200',
  agent_core: 'bg-indigo-100 text-indigo-700 border-indigo-200'
};

const NodeCard: React.FC<NodeDocProps> = ({ 
  nodeId, 
  name, 
  category, 
  description, 
  inputs, 
  outputs, 
  config 
}) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const IconComponent = categoryIcons[category] || FiSettings;

  const getSimpleExplanation = (nodeId: string) => {
    const explanations: Record<string, string> = {
      // Trigger Nodes
      'http_endpoint': 'This is where your agent receives requests from users or other systems. Think of it as the "front door" of your agent.',
      'schedule': 'This automatically triggers your agent at specific times, like running a report every Monday at 9 AM.',
      'webhook_trigger': 'This listens for notifications from external services like when someone submits a form or updates a record.',
      
      // Action Nodes  
      'http_request': 'This makes your agent call external websites or APIs to get or send information.',
      'code_execution': 'This lets you run custom code (Python or JavaScript) to do special calculations or processing.',
      
      // Integration Nodes
      'notion_integration': 'This connects your agent to Notion so it can read, create, or update pages and databases.',
      'jira_integration': 'This connects to Jira to manage tickets, create issues, or update project status.',
      'slack_integration': 'This sends messages or notifications to Slack channels or users.',
      'github_integration': 'This interacts with GitHub to manage code repositories, issues, or pull requests.',
      'database': 'This connects to databases to store, retrieve, or update information.',
      'generic_api': 'This is a flexible connector that can work with any REST API or web service.',
      
      // Logic Nodes
      'conditional': 'This makes decisions - "if this condition is true, do this, otherwise do that".',
      'loop': 'This repeats an action multiple times, like processing each item in a list.',
      'try_catch': 'This handles errors gracefully - if something fails, it tries an alternative or shows a helpful message.',
      
      // Transform Nodes
      'map_data': 'This reshapes data - taking information in one format and converting it to another format.',
      'filter': 'This removes unwanted items from lists based on conditions you set.',
      'aggregate': 'This summarizes data - like counting items, calculating averages, or grouping information.',
      
      // Output Nodes
      'response': 'This formats and sends the final answer back to the user.',
      'notification': 'This sends alerts or updates via email, webhook, or other notification methods.',
      
      // Agent Core Nodes
      'llm_intent_processor': 'This uses AI to understand what the user wants and figures out which tool to use.',
      'intent_router': 'This directs user requests to the right tool based on what they\'re asking for.',
      'response_formatter': 'This takes raw results and formats them into user-friendly responses.',
      'rag_retriever': 'This searches through documents to find relevant information for answering questions.'
    };
    
    return explanations[nodeId] || 'This node performs a specific function in your workflow.';
  };

  const getConfigurationGuidance = (nodeId: string) => {
    const guidance: Record<string, { 
      required: string[]; 
      optional: string[]; 
      tips: string[];
      configExample?: string;
    }> = {
      // Trigger Nodes
      'http_endpoint': {
        required: ['path: API endpoint path', 'method: HTTP Method (GET, POST, PUT, DELETE, PATCH)'],
        optional: ['auth.type: Authentication type (none, api_key, bearer, basic)', 'auth.config: Authentication configuration'],
        tips: [
          'Use /process for main agent endpoints',
          'POST method is most common for receiving data',
          'Keep paths simple and descriptive',
          'Set authentication for secure endpoints'
        ],
        configExample: '{\n  "path": "/process",\n  "method": "POST",\n  "auth": {\n    "type": "none",\n    "config": {}\n  }\n}'
      },
      'schedule': {
        required: ['cron: Cron expression for scheduling'],
        optional: ['timezone: Timezone (default UTC)', 'enabled: Enable/disable trigger', 'metadata: Additional data'],
        tips: [
          'Use online cron generators for complex schedules',
          'Test with short intervals during development',
          'Consider timezone for user-facing schedules',
          'Monitor for missed executions'
        ],
        configExample: '{\n  "cron": "0 * * * *",\n  "timezone": "UTC",\n  "enabled": true,\n  "metadata": {}\n}'
      },
      'webhook_trigger': {
        required: ['path: Webhook endpoint path', 'method: HTTP method'],
        optional: ['secret: Webhook secret for validation', 'validation.enabled: Enable signature validation', 'validation.type: Validation type'],
        tips: [
          'Use secrets for webhook validation',
          'Different services use different validation methods',
          'Log webhook payloads during development',
          'Handle various content types'
        ],
        configExample: '{\n  "path": "/webhook",\n  "method": "POST",\n  "secret": "",\n  "validation": {\n    "enabled": false,\n    "type": "hmac_sha256"\n  }\n}'
      },

      // Action Nodes
      'http_request': {
        required: ['url: Target API URL', 'method: HTTP method'],
        optional: ['headers: Request headers', 'body: Request body', 'auth: Authentication', 'timeout: Request timeout', 'retries: Retry attempts'],
        tips: [
          'Use {{variable}} syntax for dynamic values',
          'Set appropriate timeouts for external APIs',
          'Handle authentication properly',
          'Log requests during development'
        ],
        configExample: '{\n  "url": "https://api.example.com/data",\n  "method": "GET",\n  "headers": {\n    "Authorization": "Bearer {{token}}"\n  },\n  "timeout": 30000,\n  "retries": 3\n}'
      },
      'code_execution': {
        required: ['language: Programming language (python, javascript)', 'code: Code to execute'],
        optional: ['timeout: Execution timeout', 'sandbox: Enable sandboxing', 'imports: Allowed imports'],
        tips: [
          'Use sandbox mode for untrusted code',
          'Keep code simple and focused',
          'Handle errors gracefully',
          'Test with various input types'
        ],
        configExample: '{\n  "language": "python",\n  "code": "# Your code here\\nreturn input_data",\n  "timeout": 30000,\n  "sandbox": true,\n  "imports": ["json", "datetime"]\n}'
      },

      // Integration Nodes
      'database': {
        required: ['db_type: Database type (postgresql, mysql, mongodb, redis)', 'operation: Database operation', 'connection: Database connection details'],
        optional: ['query: SQL query or operation', 'parameters: Query parameters'],
        tips: [
          'Use connection pooling for performance',
          'Parameterize queries to prevent injection',
          'Test connection before deployment',
          'Monitor query performance'
        ],
        configExample: '{\n  "db_type": "postgresql",\n  "operation": "query",\n  "query": "SELECT * FROM users WHERE id = $1",\n  "parameters": ["{{user_id}}"],\n  "connection": {\n    "host": "localhost",\n    "port": 5432,\n    "database": "mydb"\n  }\n}'
      },
      'notion_integration': {
        required: ['action: Notion operation (create_page, search, etc.)', 'api_token: Notion API token'],
        optional: ['parent_id: Parent page/database ID', 'properties: Page properties', 'retry_attempts: Retry attempts', 'timeout_seconds: Request timeout'],
        tips: [
          'Get your API token from Notion integrations page',
          'Different operations need different IDs (database vs page)',
          'Set retry attempts to handle temporary failures',
          'Test with a small database first'
        ],
        configExample: '{\n  "operation": "create_page",\n  "api_token": "{{NOTION_API_TOKEN}}",\n  "retry_attempts": 3,\n  "timeout_seconds": 30\n}'
      },
      'slack_integration': {
        required: ['action: Slack operation', 'token: Slack API token'],
        optional: ['channel: Target channel', 'text: Message text', 'attachments: Message attachments'],
        tips: [
          'Use bot tokens for most operations',
          'Test with a development workspace first',
          'Handle rate limits properly',
          'Format messages for better readability'
        ],
        configExample: '{\n  "action": "send_message",\n  "channel": "#general",\n  "text": "Hello from AgentBuilder!",\n  "token": "{{SLACK_TOKEN}}"\n}'
      },
      'github_integration': {
        required: ['action: GitHub operation', 'repository: Repository name (owner/repo)'],
        optional: ['title: Issue/PR title', 'body: Description', 'labels: Labels array', 'assignees: Assignees array'],
        tips: [
          'Use personal access tokens or GitHub Apps',
          'Follow repository naming conventions',
          'Set appropriate labels for organization',
          'Consider automated PR reviews'
        ],
        configExample: '{\n  "action": "create_issue",\n  "repository": "owner/repo",\n  "title": "New Issue",\n  "body": "Issue description",\n  "labels": ["bug", "enhancement"]\n}'
      },
      'jira_integration': {
        required: ['action: Jira operation', 'project: Project key'],
        optional: ['issue_type: Issue type', 'summary: Issue summary', 'description: Issue description', 'priority: Priority level'],
        tips: [
          'Use API tokens for authentication',
          'Follow project naming conventions',
          'Set appropriate issue types',
          'Include relevant components'
        ],
        configExample: '{\n  "action": "create_issue",\n  "project": "PROJ",\n  "issue_type": "Bug",\n  "summary": "Issue title",\n  "description": "Issue description"\n}'
      },
      'email_integration': {
        required: ['provider: Email provider (smtp, sendgrid, ses)', 'to: Recipient email addresses', 'subject: Email subject'],
        optional: ['body: Plain text body', 'html: HTML content', 'attachments: File attachments', 'smtp_config: SMTP configuration'],
        tips: [
          'Use SMTP for simple setups',
          'Consider deliverability with email services',
          'Test with different email clients',
          'Handle bounces and failures'
        ],
        configExample: '{\n  "provider": "smtp",\n  "to": ["recipient@example.com"],\n  "subject": "Email Subject",\n  "body": "Email body",\n  "smtp_config": {\n    "host": "smtp.gmail.com",\n    "port": 587\n  }\n}'
      },
      'generic_api': {
        required: ['base_url: API base URL', 'endpoint: API endpoint', 'method: HTTP method'],
        optional: ['auth_type: Authentication type', 'headers: Request headers', 'query_params: Query parameters', 'body_type: Request body type'],
        tips: [
          'Use for APIs not covered by specific integrations',
          'Test authentication methods',
          'Handle different response formats',
          'Set appropriate timeouts'
        ],
        configExample: '{\n  "base_url": "https://api.service.com",\n  "endpoint": "/v1/resource",\n  "method": "POST",\n  "auth_type": "oauth2",\n  "body_type": "json"\n}'
      },

      // Logic Nodes
      'conditional': {
        required: ['condition.type: Condition type (comparison, expression)', 'condition.operator: Comparison operator'],
        optional: ['condition.field: Field to compare', 'condition.value: Comparison value', 'multiple_conditions: Multiple condition logic'],
        tips: [
          'Use simple conditions for better performance',
          'Test with edge cases',
          'Consider using multiple conditions for complex logic',
          'Document condition logic clearly'
        ],
        configExample: '{\n  "condition": {\n    "type": "comparison",\n    "operator": "equals",\n    "field": "status",\n    "value": "active"\n  }\n}'
      },
      'loop': {
        required: ['type: Loop type (for_each, while, for_range)'],
        optional: ['max_iterations: Maximum iterations', 'batch_size: Batch processing size', 'parallel: Enable parallel processing'],
        tips: [
          'Set reasonable iteration limits',
          'Use batch processing for large datasets',
          'Consider parallel execution for independent operations',
          'Handle errors gracefully in loops'
        ],
        configExample: '{\n  "type": "for_each",\n  "max_iterations": 1000,\n  "batch_size": 10,\n  "parallel": false\n}'
      },
      'try_catch': {
        required: [],
        optional: ['retries: Number of retry attempts', 'retry_delay: Delay between retries', 'error_types: Error types to catch', 'log_errors: Enable error logging'],
        tips: [
          'Set appropriate retry counts',
          'Use exponential backoff for retries',
          'Log errors for debugging',
          'Provide meaningful fallback values'
        ],
        configExample: '{\n  "retries": 3,\n  "retry_delay": 1000,\n  "error_types": ["network", "timeout"],\n  "log_errors": true\n}'
      },

      // Transform Nodes
      'map_data': {
        required: ['mapping: Field mapping configuration'],
        optional: ['defaults: Default values', 'remove_nulls: Remove null values'],
        tips: [
          'Use {{field}} syntax for dynamic mapping',
          'Test with various data structures',
          'Handle missing fields gracefully',
          'Use filters for data transformation'
        ],
        configExample: '{\n  "mapping": {\n    "user_id": "{{id}}",\n    "full_name": "{{firstName}} {{lastName}}",\n    "email": "{{contact.email}}"\n  },\n  "remove_nulls": true\n}'
      },
      'filter': {
        required: ['condition.field: Field to filter on', 'condition.operator: Filter operator'],
        optional: ['condition.value: Filter value', 'multiple: Multiple condition logic', 'limit: Result limit'],
        tips: [
          'Use indexes for better performance',
          'Test filter conditions thoroughly',
          'Consider pagination for large results',
          'Use multiple conditions for complex filtering'
        ],
        configExample: '{\n  "condition": {\n    "field": "status",\n    "operator": "equals",\n    "value": "active"\n  },\n  "limit": 100\n}'
      },
      'aggregate': {
        required: ['operations: Aggregation operations array'],
        optional: ['group_by: Grouping fields'],
        tips: [
          'Use appropriate aggregation functions',
          'Group by relevant fields',
          'Consider performance with large datasets',
          'Test with different data types'
        ],
        configExample: '{\n  "operations": [\n    {\n      "type": "count",\n      "field": "*",\n      "as": "total"\n    }\n  ],\n  "group_by": ["category"]\n}'
      },

      // Output Nodes
      'response': {
        required: ['format: Response format (json, xml, text, html)'],
        optional: ['status_code: HTTP status code', 'headers: Response headers', 'transform: Data transformation'],
        tips: [
          'Use JSON for API responses',
          'Set appropriate status codes',
          'Include helpful metadata',
          'Test response formats'
        ],
        configExample: '{\n  "format": "json",\n  "status_code": 200,\n  "headers": {\n    "Content-Type": "application/json"\n  }\n}'
      },
      'notification': {
        required: ['channel: Notification channel (email, slack, webhook, sms)'],
        optional: ['template: Notification template', 'recipients: Recipient list', 'priority: Message priority'],
        tips: [
          'Choose appropriate channels for urgency',
          'Use templates for consistency',
          'Test notification delivery',
          'Handle delivery failures'
        ],
        configExample: '{\n  "channel": "email",\n  "template": "notification_template",\n  "recipients": ["user@example.com"],\n  "priority": "normal"\n}'
      },

      // Agent Core Nodes
      'llm_intent_processor': {
        required: ['model: LLM model name', 'system_prompt: System prompt for intent extraction'],
        optional: ['temperature: Model temperature', 'max_tokens: Maximum tokens', 'confidence_threshold: Minimum confidence', 'available_tools: Available tools list'],
        tips: [
          'GPT-4 is more accurate but slower than GPT-3.5',
          'Lower temperature (0.1-0.3) for more consistent results',
          'List all tools your agent can use',
          'Write clear descriptions for each tool'
        ],
        configExample: '{\n  "model": "gpt-3.5-turbo",\n  "temperature": 0.7,\n  "system_prompt": "Extract intent and parameters",\n  "confidence_threshold": 0.8\n}'
      },
      'intent_router': {
        required: ['routes: Routing configuration mapping intents to keywords'],
        optional: ['fuzzy_matching: Enable fuzzy matching', 'default_route: Default route for unknown intents'],
        tips: [
          'Add multiple keywords for each tool (create, new, make → create_content)',
          'Enable fuzzy matching to handle typos',
          'Set a sensible default route for unclear requests',
          'Test with various user inputs'
        ],
        configExample: '{\n  "routes": {\n    "create_ticket": ["create", "new", "add"],\n    "search": ["find", "search", "look"]\n  },\n  "fuzzy_matching": {\n    "enabled": true,\n    "threshold": 0.7\n  }\n}'
      },
      'rag_retriever': {
        required: ['vector_store: Vector store type', 'embedding_model: Embedding model name'],
        optional: ['chunk_size: Text chunk size', 'top_k: Number of results', 'similarity_threshold: Similarity threshold'],
        tips: [
          'Choose appropriate chunk sizes for your content',
          'Fine-tune similarity thresholds',
          'Consider reranking for better results',
          'Test with representative queries'
        ],
        configExample: '{\n  "vector_store": "pinecone",\n  "embedding_model": "text-embedding-ada-002",\n  "top_k": 5,\n  "similarity_threshold": 0.7\n}'
      },
      'response_formatter': {
        required: ['template: Response template name'],
        optional: ['templates: Template definitions', 'format: Output format', 'include_metadata: Include metadata'],
        tips: [
          'Use JSON for API responses',
          'Include helpful metadata in responses',
          'Make error messages user-friendly',
          'Test your templates with sample data'
        ],
        configExample: '{\n  "template": "default",\n  "templates": {\n    "default": "Result: {{data}}"\n  },\n  "format": "markdown"\n}'
      }
    };
    
    return guidance[nodeId] || {
      required: ['Check the node configuration panel for required settings'],
      optional: ['Review available options in the UI'],
      tips: ['Refer to the NODE_CATALOG.md for detailed configuration examples']
    };
  };

  const configGuidance = getConfigurationGuidance(nodeId);

  return (
    <div className="border border-border rounded-lg p-6 bg-background-elevated">
      <div className="flex items-start gap-4 mb-4">
        <div className={clsx(
          'p-2 rounded-lg border',
          categoryColors[category]
        )}>
          <IconComponent size={20} />
        </div>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <h3 className="text-lg font-semibold text-foreground">{name}</h3>
            <span className={clsx(
              'px-2 py-1 text-xs font-medium rounded border',
              categoryColors[category]
            )}>
              {category.charAt(0).toUpperCase() + category.slice(1)}
            </span>
          </div>
          <p className="text-sm text-foreground-muted mb-3">{description}</p>
          <p className="text-sm text-foreground bg-background-secondary p-3 rounded border-l-4 border-brand-500">
            <strong>What it does:</strong> {getSimpleExplanation(nodeId)}
          </p>
        </div>
      </div>

      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex items-center gap-2 text-sm font-medium text-brand-600 hover:text-brand-700 transition-colors"
      >
        {isExpanded ? (
          <>
            <FiArrowLeft size={16} />
            Hide Details
          </>
        ) : (
          <>
            <FiArrowRight size={16} />
            Show Configuration Guide
          </>
        )}
      </button>

      {isExpanded && (
        <div className="mt-4 space-y-4">
          {/* Inputs and Outputs */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="font-medium text-foreground mb-2 flex items-center gap-2">
                <FiArrowRight size={16} className="text-green-600" />
                Inputs (What it receives)
              </h4>
              {inputs.length > 0 ? (
                <div className="space-y-2">
                  {inputs.map((input, index) => (
                    <div key={index} className="p-2 bg-green-50 border border-green-200 rounded text-sm">
                      <div className="font-medium text-green-800">{input.name}</div>
                      <div className="text-green-600 text-xs">{input.description}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-foreground-muted">No inputs required</p>
              )}
            </div>

            <div>
              <h4 className="font-medium text-foreground mb-2 flex items-center gap-2">
                <FiArrowLeft size={16} className="text-blue-600" />
                Outputs (What it produces)
              </h4>
              {outputs.length > 0 ? (
                <div className="space-y-2">
                  {outputs.map((output, index) => (
                    <div key={index} className="p-2 bg-blue-50 border border-blue-200 rounded text-sm">
                      <div className="font-medium text-blue-800">{output.name}</div>
                      <div className="text-blue-600 text-xs">{output.description}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-foreground-muted">No outputs</p>
              )}
            </div>
          </div>

          {/* Configuration Guide */}
          <div className="bg-background-secondary p-4 rounded-lg border">
            <h4 className="font-medium text-foreground mb-3 flex items-center gap-2">
              <FiSettings size={16} />
              Configuration Guide
            </h4>
            
            <div className="space-y-3">
              <div>
                <h5 className="text-sm font-medium text-red-600 mb-1">Required Settings:</h5>
                <ul className="text-sm text-foreground-muted space-y-1">
                  {configGuidance.required.map((item, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="text-red-500 mt-1">•</span>
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h5 className="text-sm font-medium text-blue-600 mb-1">Optional Settings:</h5>
                <ul className="text-sm text-foreground-muted space-y-1">
                  {configGuidance.optional.map((item, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="text-blue-500 mt-1">•</span>
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h5 className="text-sm font-medium text-green-600 mb-1">Pro Tips:</h5>
                <ul className="text-sm text-foreground-muted space-y-1">
                  {configGuidance.tips.map((tip, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="text-green-500 mt-1">💡</span>
                      {tip}
                    </li>
                  ))}
                </ul>
              </div>

              {/* Configuration Example */}
              {configGuidance.configExample && (
                <div>
                  <h5 className="text-sm font-medium text-purple-600 mb-2 flex items-center gap-1">
                    <FiCode size={14} />
                    Configuration Example:
                  </h5>
                  <pre className="text-xs bg-background-secondary p-3 rounded border overflow-x-auto">
                    <code className="text-foreground">{configGuidance.configExample}</code>
                  </pre>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

const NodeDocumentation: React.FC = () => {
  const { nodeDefinitions, nodeCategories, loadNodeDefinitions } = useWorkflowStore();
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    if (Object.keys(nodeDefinitions).length === 0) {
      loadNodeDefinitions();
    }
  }, [nodeDefinitions, loadNodeDefinitions]);

  const filteredNodes = Object.values(nodeDefinitions).filter(node => {
    const matchesCategory = selectedCategory === 'all' || node.category === selectedCategory;
    const matchesSearch = searchTerm === '' || 
      node.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      node.description.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  const categories = ['all', ...Object.keys(nodeCategories)];

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-foreground mb-2 flex items-center gap-3">
          <FiBook size={32} className="text-brand-600" />
          Node Documentation
        </h1>
        <p className="text-lg text-foreground-muted">
          Learn about each node type, what it does, and how to configure it properly.
        </p>
      </div>

      {/* Search and Filter */}
      <div className="mb-6 space-y-4">
        <div className="relative">
          <FiSearch className="absolute left-3 top-1/2 transform -translate-y-1/2 text-foreground-muted" size={20} />
          <input
            type="text"
            placeholder="Search nodes by name or description..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-border rounded-lg bg-background focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {categories.map(category => (
            <button
              key={category}
              onClick={() => setSelectedCategory(category)}
              className={clsx(
                'px-3 py-1 rounded-full text-sm font-medium transition-colors',
                selectedCategory === category
                  ? 'bg-brand-600 text-white'
                  : 'bg-background-secondary text-foreground-muted hover:bg-background-elevated'
              )}
            >
              {category.charAt(0).toUpperCase() + category.slice(1)}
              {category !== 'all' && (
                <span className="ml-1 opacity-70">
                  ({nodeCategories[category]?.length || 0})
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Node Cards */}
      <div className="space-y-6">
        {filteredNodes.length > 0 ? (
          filteredNodes.map(node => (
            <NodeCard
              key={node.id}
              nodeId={node.id}
              name={node.name}
              category={node.category}
              description={node.description}
              icon={node.icon || categoryIcons[node.category] || '⚙️'}
              inputs={node.inputs || []}
              outputs={node.outputs || []}
              config={node.config || {}}
            />
          ))
        ) : (
          <div className="text-center py-12">
            <FiInfo size={48} className="text-foreground-muted mx-auto mb-4" />
            <h3 className="text-lg font-medium text-foreground mb-2">No nodes found</h3>
            <p className="text-foreground-muted">
              Try adjusting your search term or category filter.
            </p>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="mt-12 p-6 bg-brand-50 border border-brand-200 rounded-lg">
        <h3 className="font-semibold text-brand-800 mb-2">Need More Help?</h3>
        <p className="text-brand-700 text-sm">
          This documentation covers the basics of each node. For advanced configuration options, 
          check the node's configuration panel when building your workflow, or refer to the specific 
          integration documentation for external services.
        </p>
      </div>
    </div>
  );
};

export default NodeDocumentation;