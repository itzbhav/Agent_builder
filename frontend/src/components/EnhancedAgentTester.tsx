import React, { useState, useEffect, useRef } from 'react';
import { Send, Bot, User, Trash2, Download, Settings, Play, Square, X, Bug, Eye, Zap } from 'lucide-react';
import { ConfirmationModal } from './ConfirmationModal';
import { DebugWorkflowCanvas } from './DebugWorkflowCanvas';
import { useWorkflowStore } from '../store/workflowStore';
import toast from 'react-hot-toast';

interface ChatMessage {
  id: string;
  role: 'user' | 'agent';
  content: string;
  timestamp: string;
  metadata?: Record<string, any>;
}

interface TestSession {
  id: string;
  agent_id: string;
  created_at: string;
  message_count: number;
  agent_running: boolean;
  workflow_info?: {
    name: string;
    description: string;
    node_count: number;
    edge_count: number;
  };
}

interface AgentCapabilities {
  llm_enabled: boolean;
  integrations: string[];
  tool_count: number;
  has_conditional_logic: boolean;
  has_loops: boolean;
  supported_actions: string[];
}

interface DebugExecution {
  workflow_id: string;
  execution_id: string;
  status: string;
  duration_seconds: number;
  node_count: number;
  successful_nodes: number;
  failed_nodes: number;
}

interface EnhancedAgentTesterProps {
  workflowId?: string;
  onClose?: () => void;
}

export function EnhancedAgentTester({ workflowId, onClose }: EnhancedAgentTesterProps) {
  const [sessions, setSessions] = useState<TestSession[]>([]);
  const [currentSession, setCurrentSession] = useState<TestSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [testMode, setTestMode] = useState<'workflow' | 'generated'>('workflow');
  const [capabilities, setCapabilities] = useState<AgentCapabilities | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [showClearConfirm, setShowClearConfirm] = useState(false);
  const [debugMode, setDebugMode] = useState(false);
  const [showWorkflowView, setShowWorkflowView] = useState(false);
  const [lastDebugExecution, setLastDebugExecution] = useState<DebugExecution | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { loadWorkflow } = useWorkflowStore();

  // Auto-scroll to bottom when messages update
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Load sessions on mount
  useEffect(() => {
    loadSessions();
  }, []);

  // Create session if workflowId provided
  useEffect(() => {
    if (workflowId && !currentSession) {
      createSession(workflowId);
      loadWorkflowForDebug(workflowId);
    }
  }, [workflowId]);

  const loadWorkflowForDebug = async (workflow_id: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/workflows/${workflow_id}`);
      if (response.ok) {
        const workflowData = await response.json();
        loadWorkflow(workflowData);
      }
    } catch (error) {
      console.error('Failed to load workflow for debug:', error);
    }
  };

  const loadSessions = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/testing/sessions');
      const data = await response.json();
      setSessions(data.sessions);
    } catch (error) {
      console.error('Failed to load sessions:', error);
    }
  };

  const createSession = async (workflow_id: string) => {
    try {
      setIsLoading(true);
      const response = await fetch('http://localhost:8000/api/testing/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workflow_id, agent_config: {} })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data = await response.json();
      if (data.success && data.session_id) {
        await loadSessions();
        await loadSession(data.session_id);
      } else {
        throw new Error(data.message || 'Failed to create session');
      }
    } catch (error) {
      console.error('Failed to create session:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
      toast.error(`Failed to create test session: ${errorMessage}`);
    } finally {
      setIsLoading(false);
    }
  };

  const loadSession = async (sessionId: string) => {
    try {
      const [sessionRes, messagesRes, capabilitiesRes] = await Promise.all([
        fetch(`http://localhost:8000/api/testing/sessions/${sessionId}`),
        fetch(`http://localhost:8000/api/testing/sessions/${sessionId}/messages`),
        fetch(`http://localhost:8000/api/testing/sessions/${sessionId}/capabilities`)
      ]);

      if (!sessionRes.ok) {
        throw new Error(`Failed to load session: ${sessionRes.status}`);
      }
      if (!messagesRes.ok) {
        throw new Error(`Failed to load messages: ${messagesRes.status}`);
      }
      if (!capabilitiesRes.ok) {
        console.warn('Failed to load capabilities - continuing without them');
      }

      const sessionData = await sessionRes.json();
      const messagesData = await messagesRes.json();
      const capabilitiesData = capabilitiesRes.ok ? await capabilitiesRes.json() : null;

      setCurrentSession(sessionData.session || sessionData);
      setMessages(messagesData.messages || []);
      setCapabilities(capabilitiesData?.capabilities || capabilitiesData);
    } catch (error) {
      console.error('Failed to load session:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
      toast.error(`Failed to load test session: ${errorMessage}`);
      setCurrentSession(null);
      setMessages([]);
      setCapabilities(null);
    }
  };

  const sendMessage = async () => {
    if (!currentSession || !inputMessage.trim()) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString()
    };

    const originalMessage = inputMessage;
    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      let endpoint: string;
      let requestBody: any;

      if (debugMode) {
        // Use debug endpoint
        endpoint = 'http://localhost:8000/debug/execute-workflow';
        
        // Get current workflow from store
        const { nodes, edges, workflowId: currentWorkflowId } = useWorkflowStore.getState();
        
        requestBody = {
          workflow: {
            id: currentWorkflowId || 'test-workflow',
            name: 'Debug Test Workflow',
            description: 'Testing workflow with debug mode',
            nodes: nodes,
            edges: edges
          },
          trigger_data: {
            user_input: originalMessage,
            user_id: 'test-user',
            timestamp: new Date().toISOString()
          },
          debug_mode: true
        };
      } else {
        // Use normal testing endpoint
        endpoint = `http://localhost:8000/api/testing/sessions/${currentSession.id}/message`;
        requestBody = {
          message: originalMessage,
          test_mode: testMode
        };
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody)
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();

      if (debugMode) {
        // Handle debug response
        if (data.execution_id) {
          setLastDebugExecution(data);
          
          const agentMessage: ChatMessage = {
            id: (Date.now() + 1).toString(),
            role: 'agent',
            content: `Debug execution completed!\n\n✅ Successful nodes: ${data.successful_nodes}/${data.node_count}\n❌ Failed nodes: ${data.failed_nodes}\n⏱️ Duration: ${data.duration_seconds.toFixed(2)}s\n\n🔍 Click "View Workflow Debug" to see detailed node execution data.`,
            timestamp: new Date().toISOString(),
            metadata: { 
              debug: true, 
              execution_id: data.execution_id,
              execution_summary: data
            }
          };
          setMessages(prev => [...prev, agentMessage]);
          toast.success('Debug execution completed! Click nodes to see details.');
        } else {
          throw new Error('Debug execution failed');
        }
      } else {
        // Handle normal response
        if (data.success && data.response) {
          const agentMessage: ChatMessage = {
            id: (Date.now() + 1).toString(),
            role: 'agent',
            content: data.response.content || data.response,
            timestamp: data.response.timestamp || new Date().toISOString(),
            metadata: data.response.metadata || data.metadata
          };
          setMessages(prev => [...prev, agentMessage]);
        } else {
          const errorMessage: ChatMessage = {
            id: (Date.now() + 1).toString(),
            role: 'agent',
            content: `Error: ${data.message || 'Failed to process message'}`,
            timestamp: new Date().toISOString(),
            metadata: { error: true, details: data }
          };
          setMessages(prev => [...prev, errorMessage]);
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'agent',
        content: `Connection Error: ${error instanceof Error ? error.message : 'Unable to communicate with the agent'}`,
        timestamp: new Date().toISOString(),
        metadata: { error: true, networkError: true }
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const clearMessages = async () => {
    if (!currentSession) return;
    setShowClearConfirm(true);
  };

  const handleConfirmClear = async () => {
    if (!currentSession) return;

    try {
      const response = await fetch(
        `http://localhost:8000/api/testing/sessions/${currentSession.id}/messages`,
        { method: 'DELETE' }
      );
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      setMessages([]);
      setLastDebugExecution(null);
      toast.success('Messages cleared');
    } catch (error) {
      console.error('Failed to clear messages:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
      toast.error(`Failed to clear messages: ${errorMessage}`);
    } finally {
      setShowClearConfirm(false);
    }
  };

  const handleCancelClear = () => {
    setShowClearConfirm(false);
  };

  const deleteSession = async (sessionId: string) => {
    try {
      await fetch(`http://localhost:8000/api/testing/sessions/${sessionId}`, {
        method: 'DELETE'
      });
      
      if (currentSession?.id === sessionId) {
        setCurrentSession(null);
        setMessages([]);
        setCapabilities(null);
        setLastDebugExecution(null);
      }
      
      await loadSessions();
      toast.success('Session deleted');
    } catch (error) {
      console.error('Failed to delete session:', error);
      toast.error('Failed to delete session');
    }
  };

  const exportChat = () => {
    const chatData = {
      session: currentSession,
      messages,
      capabilities,
      debugExecution: lastDebugExecution,
      exported_at: new Date().toISOString()
    };

    const blob = new Blob([JSON.stringify(chatData, null, 2)], {
      type: 'application/json'
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `agent-test-${currentSession?.id || 'session'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (showWorkflowView && lastDebugExecution) {
    return (
      <div className="flex flex-col h-full bg-background">
        {/* Header */}
        <div className="flex justify-between items-center p-4 bg-background-elevated border-b border-border">
          <div className="flex items-center space-x-4">
            <button
              onClick={() => setShowWorkflowView(false)}
              className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-md transition-colors"
            >
              ← Back to Chat
            </button>
            <h2 className="text-xl font-semibold text-foreground">Debug Workflow View</h2>
          </div>
        </div>

        {/* Debug Workflow Canvas */}
        <div className="flex-1">
          <DebugWorkflowCanvas
            executionId={lastDebugExecution.execution_id}
            isDebugMode={true}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-background rounded-lg overflow-hidden shadow-elevated">
      {/* Header */}
      <div className="flex justify-between items-center p-4 bg-background-elevated border-b border-border">
        <div className="flex items-center space-x-4">
          <h2 className="text-xl font-semibold text-foreground">Agent Testing Console</h2>
          {currentSession && (
            <div className="flex items-center space-x-2">
              <div className="flex items-center space-x-1 text-sm">
                {currentSession.agent_running ? (
                  <>
                    <div className="w-2 h-2 bg-success-500 rounded-full animate-pulse"></div>
                    <span className="text-success-600 dark:text-success-400">Running</span>
                  </>
                ) : (
                  <>
                    <div className="w-2 h-2 bg-gray-400 rounded-full"></div>
                    <span className="text-gray-600 dark:text-gray-400">Stopped</span>
                  </>
                )}
              </div>
            </div>
          )}
        </div>
        
        <div className="flex items-center space-x-2">
          {/* Debug Mode Toggle */}
          <button
            onClick={() => {
              setDebugMode(!debugMode);
              toast.success(debugMode ? 'Debug mode disabled' : 'Debug mode enabled');
            }}
            className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm transition-colors ${
              debugMode 
                ? 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300' 
                : 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-300'
            } hover:bg-opacity-80`}
            title={debugMode ? 'Disable debug mode' : 'Enable debug mode'}
          >
            <Bug size={16} />
            <span>Debug</span>
          </button>

          {/* View Workflow Debug Button */}
          {debugMode && lastDebugExecution && (
            <button
              onClick={() => setShowWorkflowView(true)}
              className="flex items-center space-x-2 px-3 py-2 rounded-md text-sm bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300 hover:bg-opacity-80 transition-colors"
              title="View workflow debug visualization"
            >
              <Eye size={16} />
              <span>View Workflow Debug</span>
            </button>
          )}

          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-md transition-colors"
            title="Settings"
          >
            <Settings size={18} />
          </button>
          {currentSession && (
            <>
              <button
                onClick={exportChat}
                className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-md transition-colors"
                title="Export chat"
              >
                <Download size={18} />
              </button>
              <button
                onClick={clearMessages}
                className="p-2 text-gray-400 hover:text-error-600 dark:hover:text-error-400 hover:bg-error-50 dark:hover:bg-error-900/20 rounded-md transition-colors"
                title="Clear messages"
              >
                <Trash2 size={18} />
              </button>
            </>
          )}
          {onClose && (
            <button 
              onClick={onClose}
              className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-md transition-colors"
            >
              <X size={18} />
            </button>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex flex-1 min-h-0">
        {/* Sessions Sidebar */}
        <div className="w-80 bg-background-secondary border-r border-border flex flex-col">
          <div className="p-4 border-b border-border">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-medium text-foreground">Test Sessions</h3>
              {workflowId && (
                <button
                  onClick={() => createSession(workflowId)}
                  disabled={isLoading}
                  className="px-3 py-1.5 text-sm bg-brand-500 text-white rounded-md hover:bg-brand-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  + New
                </button>
              )}
            </div>
            
            {/* Debug Mode Indicator */}
            {debugMode && (
              <div className="mt-3 flex items-center space-x-2 px-3 py-2 bg-purple-50 dark:bg-purple-900/20 rounded-lg border border-purple-200 dark:border-purple-700">
                <Bug size={16} className="text-purple-600 dark:text-purple-400" />
                <div>
                  <div className="text-sm font-medium text-purple-700 dark:text-purple-300">
                    Debug Mode Active
                  </div>
                  <div className="text-xs text-purple-600 dark:text-purple-400">
                    Messages will show detailed execution traces
                  </div>
                </div>
              </div>
            )}
          </div>
          <div className="flex-1 overflow-y-auto">
            {sessions.map(session => (
              <div
                key={session.id}
                className={`group p-4 border-b border-border cursor-pointer hover:bg-background-tertiary transition-colors ${
                  currentSession?.id === session.id ? 'bg-brand-50 dark:bg-brand-900/20 border-l-4 border-l-brand-500' : ''
                }`}
                onClick={() => loadSession(session.id)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium text-foreground truncate">
                      {session.workflow_info?.name || 'Unnamed Agent'}
                    </div>
                    <div className="flex items-center space-x-2 mt-1 text-xs text-foreground-secondary">
                      <span>{session.message_count} messages</span>
                      {session.agent_running && (
                        <div className="flex items-center space-x-1">
                          <div className="w-1.5 h-1.5 bg-success-500 rounded-full animate-pulse"></div>
                          <span className="text-success-600 dark:text-success-400">Running</span>
                        </div>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteSession(session.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-400 hover:text-error-600 dark:hover:text-error-400 transition-all"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Chat Area */}
        <div className="flex-1 flex flex-col bg-background">
          {currentSession ? (
            <>
              {/* Settings Panel */}
              {showSettings && (
                <div className="bg-background-secondary border-b border-border p-4">
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-foreground mb-2">Test Mode:</label>
                      <div className="flex space-x-2">
                        <button
                          className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm transition-colors ${
                            testMode === 'workflow' 
                              ? 'bg-brand-500 text-white' 
                              : 'bg-background text-foreground hover:bg-background-tertiary border border-border'
                          }`}
                          onClick={() => setTestMode('workflow')}
                          disabled={debugMode}
                        >
                          <Play size={14} />
                          <span>Workflow Mode</span>
                        </button>
                        <button
                          className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm transition-colors ${
                            testMode === 'generated' 
                              ? 'bg-brand-500 text-white' 
                              : 'bg-background text-foreground hover:bg-background-tertiary border border-border'
                          }`}
                          onClick={() => setTestMode('generated')}
                          disabled={debugMode}
                        >
                          <Square size={14} />
                          <span>Generated Agent</span>
                        </button>
                      </div>
                      {debugMode && (
                        <p className="mt-2 text-xs text-foreground-secondary">
                          Test mode is disabled in debug mode
                        </p>
                      )}
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-foreground mb-2">Debug Options:</label>
                      <div className="flex space-x-2">
                        <button
                          className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm transition-colors ${
                            !debugMode 
                              ? 'bg-green-500 text-white' 
                              : 'bg-background text-foreground hover:bg-background-tertiary border border-border'
                          }`}
                          onClick={() => setDebugMode(false)}
                        >
                          <Zap size={14} />
                          <span>Normal Testing</span>
                        </button>
                        <button
                          className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm transition-colors ${
                            debugMode 
                              ? 'bg-purple-500 text-white' 
                              : 'bg-background text-foreground hover:bg-background-tertiary border border-border'
                          }`}
                          onClick={() => setDebugMode(true)}
                        >
                          <Bug size={14} />
                          <span>Debug Mode</span>
                        </button>
                      </div>
                      <p className="mt-2 text-xs text-foreground-secondary">
                        {debugMode 
                          ? "Debug mode shows detailed node execution data and workflow visualization"
                          : "Normal mode shows only the final response from your agent"
                        }
                      </p>
                    </div>
                    
                    {capabilities && (
                      <div className="bg-background rounded-lg p-4 border border-border">
                        <h4 className="text-sm font-medium text-foreground mb-3">Agent Capabilities:</h4>
                        <div className="grid grid-cols-2 gap-3 text-sm">
                          <div className="flex items-center space-x-2">
                            <span className="text-foreground-secondary">LLM Enabled:</span>
                            <span>{capabilities.llm_enabled ? '✅' : '❌'}</span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="text-foreground-secondary">Tools:</span>
                            <span className="text-foreground">{capabilities.tool_count}</span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="text-foreground-secondary">Conditional Logic:</span>
                            <span>{capabilities.has_conditional_logic ? '✅' : '❌'}</span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="text-foreground-secondary">Loops:</span>
                            <span>{capabilities.has_loops ? '✅' : '❌'}</span>
                          </div>
                        </div>
                        <div className="mt-3">
                          <span className="text-foreground-secondary text-sm">Integrations:</span>
                          <span className="ml-2 text-foreground text-sm">
                            {capabilities.integrations.join(', ') || 'None'}
                          </span>
                        </div>
                        {capabilities.supported_actions.length > 0 && (
                          <div className="mt-3">
                            <h5 className="text-sm font-medium text-foreground mb-2">Supported Actions:</h5>
                            <div className="flex flex-wrap gap-1">
                              {capabilities.supported_actions.map(action => (
                                <span 
                                  key={action} 
                                  className="px-2 py-1 bg-brand-100 dark:bg-brand-900/20 text-brand-700 dark:text-brand-300 text-xs rounded-md"
                                >
                                  {action}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Messages */}
              <div className="flex-1 overflow-y-auto p-4 bg-background">
                {messages.length === 0 ? (
                  <div className="flex flex-col items-center justify-center h-full text-center py-12">
                    <Bot size={48} className="text-gray-400 mb-4" />
                    <p className="text-lg font-medium text-foreground mb-2">
                      Start a conversation with your agent
                    </p>
                    <p className="text-sm text-foreground-secondary max-w-md">
                      {debugMode 
                        ? "Type a message to test your agent and see detailed execution traces for each node"
                        : "Type a message below to test your agent's responses and validate its functionality"
                      }
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {messages.map(message => (
                      <div
                        key={message.id}
                        className={`flex space-x-3 ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                      >
                        {message.role === 'agent' && (
                          <div className="flex-shrink-0 w-8 h-8 bg-brand-100 dark:bg-brand-900/30 rounded-full flex items-center justify-center">
                            <Bot size={16} className="text-brand-600 dark:text-brand-400" />
                          </div>
                        )}
                        <div className={`max-w-[70%] ${
                          message.role === 'user' 
                            ? 'bg-brand-500 text-white rounded-2xl rounded-br-md' 
                            : message.metadata?.error 
                              ? 'bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-800 rounded-2xl rounded-bl-md'
                              : message.metadata?.debug
                                ? 'bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-2xl rounded-bl-md'
                                : 'bg-background-elevated border border-border rounded-2xl rounded-bl-md'
                        } px-4 py-3`}>
                          <div className={`flex items-center justify-between mb-1 ${
                            message.role === 'user' ? 'text-brand-100' : 'text-foreground-secondary'
                          }`}>
                            <span className="text-xs font-medium flex items-center space-x-1">
                              <span>{message.role === 'user' ? 'You' : 'Agent'}</span>
                              {message.metadata?.debug && (
                                <Bug size={12} className="text-purple-500" />
                              )}
                            </span>
                            <span className="text-xs opacity-75">
                              {new Date(message.timestamp).toLocaleTimeString()}
                            </span>
                          </div>
                          <div className={`text-sm leading-relaxed whitespace-pre-wrap ${
                            message.role === 'user' 
                              ? 'text-white' 
                              : message.metadata?.error 
                                ? 'text-error-700 dark:text-error-300'
                                : message.metadata?.debug
                                  ? 'text-purple-700 dark:text-purple-300'
                                  : 'text-foreground'
                          }`}>
                            {message.content}
                          </div>
                          {message.metadata && Object.keys(message.metadata).length > 0 && (
                            <details className="mt-2 text-xs">
                              <summary className={`cursor-pointer ${
                                message.role === 'user' ? 'text-brand-100' : 'text-foreground-secondary'
                              }`}>
                                {message.metadata.debug ? 'Debug Info' : 'Metadata'}
                              </summary>
                              <pre className={`mt-1 p-2 rounded text-xs overflow-x-auto ${
                                message.role === 'user' 
                                  ? 'bg-brand-600/30 text-brand-100' 
                                  : 'bg-background-secondary text-foreground-secondary'
                              }`}>
                                {JSON.stringify(message.metadata, null, 2)}
                              </pre>
                            </details>
                          )}
                        </div>
                        {message.role === 'user' && (
                          <div className="flex-shrink-0 w-8 h-8 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center">
                            <User size={16} className="text-gray-600 dark:text-gray-400" />
                          </div>
                        )}
                      </div>
                    ))}
                    <div ref={messagesEndRef} />
                  </div>
                )}
              </div>

              {/* Input Area */}
              <div className="p-4 border-t border-border bg-background-secondary">
                {debugMode && (
                  <div className="mb-3 flex items-center space-x-2 text-sm text-purple-600 dark:text-purple-400">
                    <Bug size={16} />
                    <span>Debug mode: Your message will trigger detailed workflow execution tracing</span>
                  </div>
                )}
                <div className="flex space-x-3">
                  <input
                    type="text"
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                    placeholder={debugMode 
                      ? "Type your message to see debug execution traces..."
                      : "Type your message to test the agent..."
                    }
                    disabled={isLoading}
                    className="flex-1 px-4 py-3 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 text-foreground placeholder:text-foreground-muted disabled:opacity-50 disabled:cursor-not-allowed"
                  />
                  <button
                    onClick={sendMessage}
                    disabled={isLoading || !inputMessage.trim()}
                    className={`px-4 py-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center space-x-2 ${
                      debugMode 
                        ? 'bg-purple-500 hover:bg-purple-600 text-white'
                        : 'bg-brand-500 hover:bg-brand-600 text-white'
                    }`}
                  >
                    {isLoading ? (
                      <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    ) : (
                      <Send size={20} />
                    )}
                    <span className="hidden sm:inline">
                      {isLoading 
                        ? 'Processing...' 
                        : debugMode 
                          ? 'Debug' 
                          : 'Send'
                      }
                    </span>
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-center py-12">
              <Bot size={64} className="text-gray-400 mb-6" />
              <h3 className="text-xl font-semibold text-foreground mb-2">No Test Session Selected</h3>
              <p className="text-foreground-secondary max-w-md mb-6">
                Select a session from the sidebar or create a new one to start testing your agent
              </p>
              {workflowId && (
                <button
                  onClick={() => createSession(workflowId)}
                  disabled={isLoading}
                  className="px-6 py-3 bg-brand-500 text-white rounded-lg hover:bg-brand-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {isLoading ? 'Creating...' : 'Create New Session'}
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Confirmation Modal */}
      <ConfirmationModal
        isOpen={showClearConfirm}
        title="Clear Messages"
        message="Are you sure you want to clear all messages? This action cannot be undone."
        confirmLabel="Clear"
        cancelLabel="Cancel"
        confirmVariant="danger"
        onConfirm={handleConfirmClear}
        onCancel={handleCancelClear}
      />
    </div>
  );
}