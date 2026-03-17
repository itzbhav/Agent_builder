"""
Agent Architecture Templates
============================
Pre-built agent workflow templates for common use cases.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import uuid
from datetime import datetime

from .workflow_runtime import WorkflowDefinition


@dataclass
class AgentTemplate:
    """Represents a pre-built agent template"""
    id: str
    name: str
    description: str
    category: str
    icon: str
    tags: List[str] = field(default_factory=list)
    difficulty: str = "intermediate"  # beginner, intermediate, advanced
    workflow: Optional[WorkflowDefinition] = None
    preview_image: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'icon': self.icon,
            'tags': self.tags,
            'difficulty': self.difficulty,
            'preview_image': self.preview_image
        }


class AgentTemplateLibrary:
    """Library of pre-built agent templates"""
    
    def __init__(self):
        self.templates: Dict[str, AgentTemplate] = {}
        self._initialize_templates()
    
    def _initialize_templates(self):
        """Initialize the template library with pre-built templates"""
        
        # 1. Basic Chatbot Agent
        self.add_template(self._create_basic_chatbot_template())
        
        # 2. ITSM Agent (Jira)
        self.add_template(self._create_itsm_agent_template())
        
        # 3. CRM Agent (Salesforce)
        self.add_template(self._create_crm_agent_template())
        
        # 4. DevOps Agent (GitHub + Slack)
        self.add_template(self._create_devops_agent_template())
        
        # 5. Customer Support Agent
        self.add_template(self._create_support_agent_template())
        
        # 6. Data Processing Agent
        self.add_template(self._create_data_processing_template())
        
        # 7. Notification Hub Agent
        self.add_template(self._create_notification_hub_template())
        
        # 8. Multi-Tool Assistant
        self.add_template(self._create_multi_tool_assistant_template())
    
    def add_template(self, template: AgentTemplate):
        """Add a template to the library"""
        self.templates[template.id] = template
    
    def get_template(self, template_id: str) -> Optional[AgentTemplate]:
        """Get a specific template"""
        return self.templates.get(template_id)
    
    def list_templates(self, category: Optional[str] = None) -> List[AgentTemplate]:
        """List all templates, optionally filtered by category"""
        templates = list(self.templates.values())
        if category:
            templates = [t for t in templates if t.category == category]
        return templates
    
    def get_categories(self) -> List[str]:
        """Get all available categories"""
        categories = set(t.category for t in self.templates.values())
        return sorted(list(categories))
    
    def _create_basic_chatbot_template(self) -> AgentTemplate:
        """Create a basic chatbot template"""
        nodes = [
            {
                'id': 'endpoint-1',
                'type': 'http_endpoint',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'Chat Endpoint'},
                'config': {
                    'path': '/chat',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 350, 'y': 200},
                'data': {'label': 'Process Intent'},
                'config': {
                    'llm_provider': 'openai',
                    'model': 'gpt-3.5-turbo',
                    'temperature': 0.7,
                    'available_tools': [
                        {
                            'name': 'answer_question',
                            'description': 'Answer user questions',
                            'parameters': {}
                        },
                        {
                            'name': 'get_help',
                            'description': 'Get help information',
                            'parameters': {}
                        }
                    ]
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 600, 'y': 200},
                'data': {'label': 'Route to Tool'},
                'config': {
                    'tool_mappings': {
                        'answer_question': {
                            'tool_name': 'answer_question',
                            'method': 'process'
                        },
                        'get_help': {
                            'tool_name': 'get_help',
                            'method': 'process'
                        }
                    }
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Format Response'},
                'config': {
                    'response_templates': {
                        'answer_question': {
                            'success': '{{data}}',
                            'format_type': 'text'
                        }
                    }
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'endpoint-1',
                'target': 'llm-1',
                'sourceHandle': 'request',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            {
                'id': 'e3',
                'source': 'router-1',
                'target': 'formatter-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e4',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='chatbot-template',
            name='Basic Chatbot',
            description='A simple chatbot with LLM-powered intent processing',
            nodes=nodes,
            edges=edges,
            variables={},
            config={}
        )
        
        return AgentTemplate(
            id='basic-chatbot',
            name='Basic Chatbot',
            description='A simple chatbot agent with LLM-powered intent processing and response formatting',
            category='chatbots',
            icon='💬',
            tags=['chatbot', 'llm', 'conversation', 'beginner'],
            difficulty='beginner',
            workflow=workflow
        )
    
    def _create_itsm_agent_template(self) -> AgentTemplate:
        """Create an ITSM agent template for Jira"""
        nodes = [
            {
                'id': 'endpoint-1',
                'type': 'http_endpoint',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'ITSM Endpoint'},
                'config': {
                    'path': '/itsm',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 350, 'y': 200},
                'data': {'label': 'Process ITSM Intent'},
                'config': {
                    'llm_provider': 'openai',
                    'model': 'gpt-3.5-turbo',
                    'temperature': 0.1,
                    'available_tools': [
                        {
                            'name': 'create_ticket',
                            'description': 'Create a new support ticket',
                            'parameters': {'summary': 'string', 'description': 'string', 'priority': 'string'}
                        },
                        {
                            'name': 'update_ticket',
                            'description': 'Update an existing ticket',
                            'parameters': {'ticket_id': 'string', 'updates': 'object'}
                        },
                        {
                            'name': 'get_ticket_status',
                            'description': 'Get ticket status',
                            'parameters': {'ticket_id': 'string'}
                        }
                    ],
                    'intent_aliases': {
                        'open ticket': 'create_ticket',
                        'new ticket': 'create_ticket',
                        'report issue': 'create_ticket',
                        'check status': 'get_ticket_status',
                        'ticket status': 'get_ticket_status'
                    }
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 600, 'y': 200},
                'data': {'label': 'Route ITSM Action'},
                'config': {
                    'tool_mappings': {
                        'create_ticket': {
                            'tool_name': 'jira_create_issue',
                            'integration': 'jira',
                            'method': 'create_issue',
                            'parameter_mapping': {
                                'summary': 'summary',
                                'description': 'description',
                                'priority': 'priority'
                            }
                        },
                        'update_ticket': {
                            'tool_name': 'jira_update_issue',
                            'integration': 'jira',
                            'method': 'update_issue',
                            'parameter_mapping': {
                                'ticket_id': 'issue_key'
                            }
                        },
                        'get_ticket_status': {
                            'tool_name': 'jira_get_issue',
                            'integration': 'jira',
                            'method': 'get_issue',
                            'parameter_mapping': {
                                'ticket_id': 'issue_key'
                            }
                        }
                    }
                }
            },
            {
                'id': 'jira-1',
                'type': 'jira_integration',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Jira Integration'},
                'config': {
                    'action': 'create_issue',
                    'jira_url': 'https://your-domain.atlassian.net',
                    'username': 'your-email@example.com',
                    'api_token': 'your-api-token',
                    'project_key': 'PROJ',
                    'issue_type': 'Task'
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Format ITSM Response'},
                'config': {
                    'response_templates': {
                        'jira_create_issue': {
                            'success': '✅ Ticket created: {{issue_key}} - {{url}}',
                            'error': '❌ Failed to create ticket: {{error}}',
                            'format_type': 'text'
                        },
                        'jira_get_issue': {
                            'success': '📋 Ticket {{issue.key}}: {{issue.summary}}\\nStatus: {{issue.status}}\\nAssignee: {{issue.assignee}}',
                            'format_type': 'text'
                        }
                    }
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1350, 'y': 200},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'endpoint-1',
                'target': 'llm-1',
                'sourceHandle': 'request',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            {
                'id': 'e3',
                'source': 'router-1',
                'target': 'jira-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e4',
                'source': 'jira-1',
                'target': 'formatter-1',
                'sourceHandle': 'result',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e5',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='itsm-template',
            name='ITSM Agent',
            description='IT Service Management agent with Jira integration',
            nodes=nodes,
            edges=edges,
            variables={},
            config={'enable_discovery': True}
        )
        
        return AgentTemplate(
            id='itsm-jira',
            name='ITSM Agent (Jira)',
            description='Complete IT Service Management agent with Jira integration for ticket creation, updates, and status tracking',
            category='itsm',
            icon='🎫',
            tags=['itsm', 'jira', 'tickets', 'support', 'helpdesk'],
            difficulty='intermediate',
            workflow=workflow
        )
    
    def _create_crm_agent_template(self) -> AgentTemplate:
        """Create a CRM agent template for Salesforce"""
        nodes = [
            {
                'id': 'endpoint-1',
                'type': 'http_endpoint',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'CRM Endpoint'},
                'config': {
                    'path': '/crm',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 350, 'y': 200},
                'data': {'label': 'Process CRM Intent'},
                'config': {
                    'llm_provider': 'openai',
                    'model': 'gpt-4',
                    'temperature': 0.1,
                    'available_tools': [
                        {
                            'name': 'create_lead',
                            'description': 'Create a new sales lead',
                            'parameters': {'first_name': 'string', 'last_name': 'string', 'company': 'string', 'email': 'string'}
                        },
                        {
                            'name': 'create_opportunity',
                            'description': 'Create a new sales opportunity',
                            'parameters': {'name': 'string', 'amount': 'number', 'stage': 'string'}
                        },
                        {
                            'name': 'search_contacts',
                            'description': 'Search for contacts',
                            'parameters': {'query': 'string'}
                        }
                    ],
                    'intent_aliases': {
                        'new lead': 'create_lead',
                        'add prospect': 'create_lead',
                        'new deal': 'create_opportunity',
                        'find contact': 'search_contacts'
                    }
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 600, 'y': 200},
                'data': {'label': 'Route CRM Action'},
                'config': {
                    'tool_mappings': {
                        'create_lead': {
                            'tool_name': 'salesforce_create_lead',
                            'integration': 'salesforce',
                            'method': 'create_lead'
                        },
                        'create_opportunity': {
                            'tool_name': 'salesforce_create_opportunity',
                            'integration': 'salesforce',
                            'method': 'create_opportunity'
                        },
                        'search_contacts': {
                            'tool_name': 'salesforce_search',
                            'integration': 'salesforce',
                            'method': 'soql_query'
                        }
                    }
                }
            },
            {
                'id': 'salesforce-1',
                'type': 'salesforce_integration',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Salesforce Integration'},
                'config': {
                    'action': 'create_lead',
                    'instance_url': 'https://your-instance.salesforce.com',
                    'access_token': 'your-access-token',
                    'api_version': 'v58.0'
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Format CRM Response'},
                'config': {
                    'response_templates': {
                        'salesforce_create_lead': {
                            'success': '✅ Lead created successfully! ID: {{id}}',
                            'error': '❌ Failed to create lead: {{error}}',
                            'format_type': 'text'
                        },
                        'salesforce_create_opportunity': {
                            'success': '💰 Opportunity created! ID: {{id}}',
                            'format_type': 'text'
                        }
                    }
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1350, 'y': 200},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'endpoint-1',
                'target': 'llm-1',
                'sourceHandle': 'request',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            {
                'id': 'e3',
                'source': 'router-1',
                'target': 'salesforce-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e4',
                'source': 'salesforce-1',
                'target': 'formatter-1',
                'sourceHandle': 'result',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e5',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='crm-template',
            name='CRM Agent',
            description='Customer Relationship Management agent with Salesforce',
            nodes=nodes,
            edges=edges,
            variables={},
            config={'enable_discovery': True}
        )
        
        return AgentTemplate(
            id='crm-salesforce',
            name='CRM Agent (Salesforce)',
            description='Complete CRM agent with Salesforce integration for lead management, opportunities, and contact search',
            category='sales',
            icon='☁️',
            tags=['crm', 'salesforce', 'sales', 'leads', 'opportunities'],
            difficulty='intermediate',
            workflow=workflow
        )
    
    def _create_devops_agent_template(self) -> AgentTemplate:
        """Create a DevOps agent template with GitHub and Slack"""
        nodes = [
            {
                'id': 'endpoint-1',
                'type': 'http_endpoint',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'DevOps Endpoint'},
                'config': {
                    'path': '/devops',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 300, 'y': 200},
                'data': {'label': 'Process DevOps Intent'},
                'config': {
                    'llm_provider': 'openai',
                    'model': 'gpt-3.5-turbo',
                    'available_tools': [
                        {
                            'name': 'create_issue',
                            'description': 'Create GitHub issue',
                            'parameters': {'title': 'string', 'body': 'string'}
                        },
                        {
                            'name': 'create_pr',
                            'description': 'Create pull request',
                            'parameters': {'title': 'string', 'branch': 'string'}
                        },
                        {
                            'name': 'notify_team',
                            'description': 'Send Slack notification',
                            'parameters': {'message': 'string', 'channel': 'string'}
                        }
                    ]
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 550, 'y': 200},
                'data': {'label': 'Route Action'},
                'config': {
                    'tool_mappings': {
                        'create_issue': {
                            'tool_name': 'github_issue',
                            'integration': 'github'
                        },
                        'create_pr': {
                            'tool_name': 'github_pr',
                            'integration': 'github'
                        },
                        'notify_team': {
                            'tool_name': 'slack_notify',
                            'integration': 'slack'
                        }
                    }
                }
            },
            {
                'id': 'conditional-1',
                'type': 'conditional',
                'position': {'x': 800, 'y': 200},
                'data': {'label': 'Check Integration'},
                'config': {
                    'condition': "{{integration}} == 'github'"
                }
            },
            {
                'id': 'github-1',
                'type': 'github_integration',
                'position': {'x': 1050, 'y': 100},
                'data': {'label': 'GitHub Actions'},
                'config': {
                    'action': 'create_issue',
                    'token': 'ghp_your_token',
                    'owner': 'your-org',
                    'repo': 'your-repo'
                }
            },
            {
                'id': 'slack-1',
                'type': 'slack_integration',
                'position': {'x': 1050, 'y': 300},
                'data': {'label': 'Slack Notifications'},
                'config': {
                    'action': 'send_message',
                    'bot_token': 'xoxb-your-token',
                    'default_channel': '#devops'
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 1300, 'y': 200},
                'data': {'label': 'Format Response'},
                'config': {
                    'response_templates': {
                        'github_issue': {
                            'success': '🐛 Issue #{{number}} created: {{url}}'
                        },
                        'github_pr': {
                            'success': '🔀 PR #{{number}} created: {{url}}'
                        },
                        'slack_notify': {
                            'success': '📢 Notification sent to {{channel}}'
                        }
                    }
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1550, 'y': 200},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'endpoint-1',
                'target': 'llm-1',
                'sourceHandle': 'request',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            {
                'id': 'e3',
                'source': 'router-1',
                'target': 'conditional-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'input'
            },
            {
                'id': 'e4',
                'source': 'conditional-1',
                'target': 'github-1',
                'sourceHandle': 'true',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e5',
                'source': 'conditional-1',
                'target': 'slack-1',
                'sourceHandle': 'false',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e6',
                'source': 'github-1',
                'target': 'formatter-1',
                'sourceHandle': 'result',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e7',
                'source': 'slack-1',
                'target': 'formatter-1',
                'sourceHandle': 'result',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e8',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='devops-template',
            name='DevOps Agent',
            description='DevOps automation with GitHub and Slack',
            nodes=nodes,
            edges=edges,
            variables={},
            config={'enable_discovery': True}
        )
        
        return AgentTemplate(
            id='devops-github-slack',
            name='DevOps Agent',
            description='DevOps automation agent with GitHub issue/PR management and Slack notifications',
            category='devops',
            icon='🚀',
            tags=['devops', 'github', 'slack', 'automation', 'ci/cd'],
            difficulty='advanced',
            workflow=workflow
        )
    
    def _create_support_agent_template(self) -> AgentTemplate:
        """Create a customer support agent template"""
        nodes = [
            {
                'id': 'webhook-1',
                'type': 'webhook_trigger',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'Support Webhook'},
                'config': {
                    'webhook_path': '/support/webhook',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 350, 'y': 200},
                'data': {'label': 'Analyze Request'},
                'config': {
                    'llm_provider': 'openai',
                    'model': 'gpt-4',
                    'available_tools': [
                        {
                            'name': 'create_ticket',
                            'description': 'Create support ticket'
                        },
                        {
                            'name': 'send_email',
                            'description': 'Send email to customer'
                        },
                        {
                            'name': 'escalate',
                            'description': 'Escalate to team'
                        }
                    ]
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 600, 'y': 200},
                'data': {'label': 'Route Support Action'},
                'config': {
                    'tool_mappings': {
                        'create_ticket': {
                            'tool_name': 'jira_ticket',
                            'integration': 'jira'
                        },
                        'send_email': {
                            'tool_name': 'email_customer',
                            'integration': 'email'
                        },
                        'escalate': {
                            'tool_name': 'slack_escalate',
                            'integration': 'slack'
                        }
                    }
                }
            },
            {
                'id': 'jira-1',
                'type': 'jira_integration',
                'position': {'x': 850, 'y': 100},
                'data': {'label': 'Create Ticket'},
                'config': {
                    'action': 'create_issue',
                    'project_key': 'SUP',
                    'issue_type': 'Support'
                }
            },
            {
                'id': 'email-1',
                'type': 'email_integration',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Email Customer'},
                'config': {
                    'provider': 'smtp',
                    'from_email': 'support@company.com'
                }
            },
            {
                'id': 'slack-1',
                'type': 'slack_integration',
                'position': {'x': 850, 'y': 300},
                'data': {'label': 'Escalate to Slack'},
                'config': {
                    'action': 'send_message',
                    'default_channel': '#support-escalations'
                }
            },
            {
                'id': 'aggregate-1',
                'type': 'aggregate',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Combine Results'},
                'config': {
                    'wait_for_all': False
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 1350, 'y': 200},
                'data': {'label': 'Format Support Response'},
                'config': {
                    'include_metadata': True
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1600, 'y': 200},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'webhook-1',
                'target': 'llm-1',
                'sourceHandle': 'payload',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            {
                'id': 'e3-1',
                'source': 'router-1',
                'target': 'jira-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-2',
                'source': 'router-1',
                'target': 'email-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-3',
                'source': 'router-1',
                'target': 'slack-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e4-1',
                'source': 'jira-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-2',
                'source': 'email-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-3',
                'source': 'slack-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e5',
                'source': 'aggregate-1',
                'target': 'formatter-1',
                'sourceHandle': 'output',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e6',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='support-template',
            name='Customer Support Agent',
            description='Multi-channel customer support automation',
            nodes=nodes,
            edges=edges,
            variables={},
            config={'enable_discovery': True}
        )
        
        return AgentTemplate(
            id='customer-support',
            name='Customer Support Agent',
            description='Comprehensive customer support agent with ticket creation, email responses, and team escalation',
            category='support',
            icon='🎧',
            tags=['support', 'customer service', 'tickets', 'email', 'escalation'],
            difficulty='advanced',
            workflow=workflow
        )
    
    def _create_data_processing_template(self) -> AgentTemplate:
        """Create a data processing agent template"""
        nodes = [
            {
                'id': 'schedule-1',
                'type': 'schedule',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'Daily Schedule'},
                'config': {
                    'cron': '0 9 * * *',
                    'timezone': 'UTC'
                }
            },
            {
                'id': 'database-1',
                'type': 'database',
                'position': {'x': 350, 'y': 100},
                'data': {'label': 'Fetch Data'},
                'config': {
                    'database': 'analytics_db',
                    'operation': 'query',
                    'query': 'SELECT * FROM daily_metrics WHERE date = CURRENT_DATE'
                }
            },
            {
                'id': 'transform-1',
                'type': 'map_data',
                'position': {'x': 600, 'y': 100},
                'data': {'label': 'Transform Metrics'},
                'config': {
                    'mapping': {
                        'total_sales': 'revenue',
                        'user_count': 'active_users',
                        'conversion_rate': 'conversion'
                    }
                }
            },
            {
                'id': 'aggregate-1',
                'type': 'aggregate',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Calculate Summary'},
                'config': {
                    'operation': 'sum',
                    'group_by': 'category'
                }
            },
            {
                'id': 'conditional-1',
                'type': 'conditional',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Check Threshold'},
                'config': {
                    'condition': '{{revenue}} > 10000'
                }
            },
            {
                'id': 'email-1',
                'type': 'email_integration',
                'position': {'x': 1350, 'y': 100},
                'data': {'label': 'Send Report'},
                'config': {
                    'provider': 'sendgrid',
                    'from_email': 'analytics@company.com',
                    'default_template': 'html'
                }
            },
            {
                'id': 'slack-1',
                'type': 'slack_integration',
                'position': {'x': 1350, 'y': 300},
                'data': {'label': 'Alert Team'},
                'config': {
                    'action': 'send_message',
                    'default_channel': '#alerts'
                }
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'schedule-1',
                'target': 'database-1',
                'sourceHandle': 'trigger',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e2',
                'source': 'database-1',
                'target': 'transform-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e3',
                'source': 'transform-1',
                'target': 'aggregate-1',
                'sourceHandle': 'output',
                'targetHandle': 'input'
            },
            {
                'id': 'e4',
                'source': 'aggregate-1',
                'target': 'conditional-1',
                'sourceHandle': 'output',
                'targetHandle': 'input'
            },
            {
                'id': 'e5',
                'source': 'conditional-1',
                'target': 'email-1',
                'sourceHandle': 'true',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e6',
                'source': 'conditional-1',
                'target': 'slack-1',
                'sourceHandle': 'false',
                'targetHandle': 'trigger'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='data-processing-template',
            name='Data Processing Agent',
            description='Automated data processing and reporting',
            nodes=nodes,
            edges=edges,
            variables={},
            config={}
        )
        
        return AgentTemplate(
            id='data-processor',
            name='Data Processing Agent',
            description='Automated data processing agent with database queries, transformations, and conditional alerts',
            category='analytics',
            icon='📊',
            tags=['data', 'analytics', 'etl', 'reporting', 'automation'],
            difficulty='intermediate',
            workflow=workflow
        )
    
    def _create_notification_hub_template(self) -> AgentTemplate:
        """Create a notification hub template"""
        nodes = [
            {
                'id': 'webhook-1',
                'type': 'webhook_trigger',
                'position': {'x': 100, 'y': 200},
                'data': {'label': 'Event Webhook'},
                'config': {
                    'webhook_path': '/events',
                    'verify_signature': True
                }
            },
            {
                'id': 'filter-1',
                'type': 'filter',
                'position': {'x': 350, 'y': 200},
                'data': {'label': 'Filter Events'},
                'config': {
                    'condition': "{{event_type}} in ['alert', 'error', 'critical']"
                }
            },
            {
                'id': 'transform-1',
                'type': 'map_data',
                'position': {'x': 600, 'y': 200},
                'data': {'label': 'Format Message'},
                'config': {
                    'mapping': {
                        'event_type': 'type',
                        'event_message': 'message',
                        'event_timestamp': 'timestamp'
                    }
                }
            },
            {
                'id': 'email-1',
                'type': 'email_integration',
                'position': {'x': 850, 'y': 100},
                'data': {'label': 'Email Alert'},
                'config': {
                    'provider': 'smtp',
                    'from_email': 'alerts@company.com'
                }
            },
            {
                'id': 'slack-1',
                'type': 'slack_integration',
                'position': {'x': 850, 'y': 200},
                'data': {'label': 'Slack Alert'},
                'config': {
                    'action': 'send_message',
                    'message_format': 'blocks'
                }
            },
            {
                'id': 'notification-1',
                'type': 'notification',
                'position': {'x': 850, 'y': 300},
                'data': {'label': 'Push Notification'},
                'config': {
                    'channel': 'push',
                    'priority': 'high'
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1100, 'y': 200},
                'data': {'label': 'Acknowledge'},
                'config': {
                    'status': 200,
                    'body': {'received': True}
                }
            }
        ]
        
        edges = [
            {
                'id': 'e1',
                'source': 'webhook-1',
                'target': 'filter-1',
                'sourceHandle': 'payload',
                'targetHandle': 'input'
            },
            {
                'id': 'e2',
                'source': 'filter-1',
                'target': 'transform-1',
                'sourceHandle': 'pass',
                'targetHandle': 'input'
            },
            {
                'id': 'e3-1',
                'source': 'transform-1',
                'target': 'email-1',
                'sourceHandle': 'output',
                'targetHandle': 'content'
            },
            {
                'id': 'e3-2',
                'source': 'transform-1',
                'target': 'slack-1',
                'sourceHandle': 'output',
                'targetHandle': 'message'
            },
            {
                'id': 'e3-3',
                'source': 'transform-1',
                'target': 'notification-1',
                'sourceHandle': 'output',
                'targetHandle': 'message'
            },
            {
                'id': 'e4',
                'source': 'transform-1',
                'target': 'response-1',
                'sourceHandle': 'output',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='notification-hub-template',
            name='Notification Hub',
            description='Multi-channel notification system',
            nodes=nodes,
            edges=edges,
            variables={},
            config={}
        )
        
        return AgentTemplate(
            id='notification-hub',
            name='Notification Hub',
            description='Multi-channel notification system that routes alerts to email, Slack, and push notifications',
            category='communication',
            icon='🔔',
            tags=['notifications', 'alerts', 'communication', 'webhook'],
            difficulty='intermediate',
            workflow=workflow
        )
    
    def _create_multi_tool_assistant_template(self) -> AgentTemplate:
        """Create a multi-tool assistant template"""
        nodes = [
            {
                'id': 'endpoint-1',
                'type': 'http_endpoint',
                'position': {'x': 100, 'y': 300},
                'data': {'label': 'Assistant API'},
                'config': {
                    'path': '/assistant',
                    'method': 'POST'
                }
            },
            {
                'id': 'llm-1',
                'type': 'llm_intent_processor',
                'position': {'x': 350, 'y': 300},
                'data': {'label': 'AI Assistant'},
                'config': {
                    'llm_provider': 'anthropic',
                    'model': 'claude-3-opus-20240229',
                    'temperature': 0.7,
                    'available_tools': [
                        {
                            'name': 'search_knowledge',
                            'description': 'Search internal knowledge base'
                        },
                        {
                            'name': 'create_task',
                            'description': 'Create a task in project management'
                        },
                        {
                            'name': 'schedule_meeting',
                            'description': 'Schedule a meeting'
                        },
                        {
                            'name': 'send_message',
                            'description': 'Send a message via Slack'
                        },
                        {
                            'name': 'query_data',
                            'description': 'Query business data'
                        }
                    ]
                }
            },
            {
                'id': 'router-1',
                'type': 'tool_router',
                'position': {'x': 600, 'y': 300},
                'data': {'label': 'Tool Router'},
                'config': {
                    'tool_mappings': {
                        'search_knowledge': {
                            'tool_name': 'database_search',
                            'integration': 'database'
                        },
                        'create_task': {
                            'tool_name': 'jira_task',
                            'integration': 'jira'
                        },
                        'schedule_meeting': {
                            'tool_name': 'calendar_event',
                            'integration': 'calendar'
                        },
                        'send_message': {
                            'tool_name': 'slack_message',
                            'integration': 'slack'
                        },
                        'query_data': {
                            'tool_name': 'analytics_query',
                            'integration': 'database'
                        }
                    }
                }
            },
            {
                'id': 'database-1',
                'type': 'database',
                'position': {'x': 900, 'y': 100},
                'data': {'label': 'Knowledge Base'},
                'config': {
                    'database': 'knowledge_db'
                }
            },
            {
                'id': 'jira-1',
                'type': 'jira_integration',
                'position': {'x': 900, 'y': 200},
                'data': {'label': 'Task Management'},
                'config': {
                    'action': 'create_issue'
                }
            },
            {
                'id': 'slack-1',
                'type': 'slack_integration',
                'position': {'x': 900, 'y': 300},
                'data': {'label': 'Team Chat'},
                'config': {
                    'action': 'send_message'
                }
            },
            {
                'id': 'github-1',
                'type': 'github_integration',
                'position': {'x': 900, 'y': 400},
                'data': {'label': 'Code Repos'},
                'config': {
                    'action': 'create_issue'
                }
            },
            {
                'id': 'salesforce-1',
                'type': 'salesforce_integration',
                'position': {'x': 900, 'y': 500},
                'data': {'label': 'CRM Data'},
                'config': {
                    'action': 'soql_query'
                }
            },
            {
                'id': 'aggregate-1',
                'type': 'aggregate',
                'position': {'x': 1200, 'y': 300},
                'data': {'label': 'Combine Results'},
                'config': {
                    'wait_for_all': False
                }
            },
            {
                'id': 'formatter-1',
                'type': 'response_formatter',
                'position': {'x': 1450, 'y': 300},
                'data': {'label': 'Format Response'},
                'config': {
                    'response_templates': {
                        'database_search': {
                            'success': '📚 Found {{records.length}} results:\\n{{data}}',
                            'format_type': 'list'
                        },
                        'jira_task': {
                            'success': '✅ Task created: {{issue_key}}'
                        },
                        'slack_message': {
                            'success': '💬 Message sent to {{channel}}'
                        }
                    }
                }
            },
            {
                'id': 'response-1',
                'type': 'response',
                'position': {'x': 1700, 'y': 300},
                'data': {'label': 'Send Response'},
                'config': {}
            }
        ]
        
        # Complex routing edges
        edges = [
            {
                'id': 'e1',
                'source': 'endpoint-1',
                'target': 'llm-1',
                'sourceHandle': 'request',
                'targetHandle': 'user_input'
            },
            {
                'id': 'e2',
                'source': 'llm-1',
                'target': 'router-1',
                'sourceHandle': 'intent',
                'targetHandle': 'intent'
            },
            # Tool connections
            {
                'id': 'e3-db',
                'source': 'router-1',
                'target': 'database-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-jira',
                'source': 'router-1',
                'target': 'jira-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-slack',
                'source': 'router-1',
                'target': 'slack-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-github',
                'source': 'router-1',
                'target': 'github-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            {
                'id': 'e3-sf',
                'source': 'router-1',
                'target': 'salesforce-1',
                'sourceHandle': 'tool_call',
                'targetHandle': 'trigger'
            },
            # Aggregation
            {
                'id': 'e4-db',
                'source': 'database-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-jira',
                'source': 'jira-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-slack',
                'source': 'slack-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-github',
                'source': 'github-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            {
                'id': 'e4-sf',
                'source': 'salesforce-1',
                'target': 'aggregate-1',
                'sourceHandle': 'result',
                'targetHandle': 'input'
            },
            # Final formatting
            {
                'id': 'e5',
                'source': 'aggregate-1',
                'target': 'formatter-1',
                'sourceHandle': 'output',
                'targetHandle': 'tool_result'
            },
            {
                'id': 'e6',
                'source': 'formatter-1',
                'target': 'response-1',
                'sourceHandle': 'formatted_response',
                'targetHandle': 'data'
            }
        ]
        
        workflow = WorkflowDefinition(
            id='multi-tool-template',
            name='Multi-Tool Assistant',
            description='AI assistant with access to multiple tools and services',
            nodes=nodes,
            edges=edges,
            variables={},
            config={'enable_discovery': True}
        )
        
        return AgentTemplate(
            id='multi-tool-assistant',
            name='Multi-Tool AI Assistant',
            description='Advanced AI assistant with access to knowledge base, task management, team chat, code repos, and CRM',
            category='productivity',
            icon='🤖',
            tags=['ai', 'assistant', 'multi-tool', 'productivity', 'automation'],
            difficulty='advanced',
            workflow=workflow
        )
    
    def instantiate_template(self, template_id: str, customizations: Optional[Dict[str, Any]] = None) -> WorkflowDefinition:
        """
        Create a new workflow instance from a template with optional customizations.
        
        Args:
            template_id: ID of the template to instantiate
            customizations: Optional customizations to apply
            
        Returns:
            New WorkflowDefinition instance
        """
        template = self.get_template(template_id)
        if not template or not template.workflow:
            raise ValueError(f"Template {template_id} not found or has no workflow")
        
        # Create a copy of the workflow
        workflow = WorkflowDefinition(
            id=str(uuid.uuid4()),
            name=template.workflow.name,
            description=template.workflow.description,
            nodes=template.workflow.nodes.copy(),
            edges=template.workflow.edges.copy(),
            variables=template.workflow.variables.copy(),
            config=template.workflow.config.copy()
        )
        
        # Apply customizations if provided
        if customizations:
            if 'name' in customizations:
                workflow.name = customizations['name']
            if 'description' in customizations:
                workflow.description = customizations['description']
            
            # Update node configurations
            if 'node_configs' in customizations:
                for node_id, config_updates in customizations['node_configs'].items():
                    for node in workflow.nodes:
                        if node['id'] == node_id:
                            node['config'].update(config_updates)
                            break
        
        return workflow


# Global template library instance
template_library = AgentTemplateLibrary()