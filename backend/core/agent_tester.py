"""
Agent Testing Framework
=======================
Test generated agents with a chat-like interface.
"""

from typing import Dict, Any, List, Optional, AsyncGenerator
import asyncio
import json
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
import tempfile
import subprocess
import sys
import os

from .workflow_runtime import WorkflowDefinition, WorkflowRuntime
from .universal_agent_generator import UniversalAgentGenerator


@dataclass
class ChatMessage:
    """Represents a chat message in the testing interface"""
    id: str
    role: str  # 'user' or 'agent'
    content: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestSession:
    """Represents a testing session for an agent"""
    id: str
    agent_id: str
    messages: List[ChatMessage] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    agent_process: Optional[subprocess.Popen] = None
    agent_url: Optional[str] = None


class AgentTester:
    """
    Framework for testing generated agents with a chat interface.
    """
    
    def __init__(self, storage_dir: Path = None):
        self.storage_dir = storage_dir or Path("storage/testing")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.sessions: Dict[str, TestSession] = {}
        self.runtime = WorkflowRuntime()
    
    async def create_test_session(self, 
                                workflow_id: str,
                                agent_config: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a new testing session for an agent.
        
        Args:
            workflow_id: ID of the workflow to test
            agent_config: Optional agent configuration
            
        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        
        # Load workflow
        # Get the backend directory (parent of core directory)
        backend_dir = Path(__file__).parent.parent
        workflow_file = backend_dir / "storage" / "workflows" / f"{workflow_id}.json"
        if not workflow_file.exists():
            raise ValueError(f"Workflow {workflow_id} not found at {workflow_file}")
        
        with open(workflow_file) as f:
            workflow_data = json.load(f)
        
        workflow_def = WorkflowDefinition(
            id=workflow_id,
            name=workflow_data["name"],
            description=workflow_data["description"],
            nodes=workflow_data["nodes"],
            edges=workflow_data["edges"],
            variables=workflow_data.get("variables", {}),
            config=workflow_data.get("config", {})
        )
        
        # Create session
        session = TestSession(
            id=session_id,
            agent_id=workflow_id
        )
        
        # Initialize context with workflow and agent config
        session.context = {
            'workflow': workflow_def,
            'agent_config': agent_config or {},
            'conversation_history': [],
            'session_data': {}
        }
        
        self.sessions[session_id] = session
        
        return session_id
    
    async def send_message(self, 
                          session_id: str, 
                          message: str,
                          test_mode: str = "workflow") -> ChatMessage:
        """
        Send a message to the agent and get response.
        
        Args:
            session_id: Testing session ID
            message: User message
            test_mode: "workflow" for workflow execution, "generated" for full agent
            
        Returns:
            Agent response message
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        
        session = self.sessions[session_id]
        
        # Add user message to session
        user_msg = ChatMessage(
            id=str(uuid.uuid4()),
            role="user",
            content=message,
            timestamp=datetime.now()
        )
        session.messages.append(user_msg)
        
        # Process message based on test mode
        if test_mode == "workflow":
            response = await self._test_with_workflow(session, message)
        elif test_mode == "generated":
            response = await self._test_with_generated_agent(session, message)
        else:
            raise ValueError(f"Unknown test mode: {test_mode}")
        
        # Add agent response to session
        agent_msg = ChatMessage(
            id=str(uuid.uuid4()),
            role="agent",
            content=response['message'],
            timestamp=datetime.now(),
            metadata=response.get('metadata', {})
        )
        session.messages.append(agent_msg)
        
        return agent_msg
    
    async def _test_with_workflow(self, session: TestSession, message: str) -> Dict[str, Any]:
        """Test agent using workflow execution"""
        workflow = session.context['workflow']
        
        # Prepare trigger data
        trigger_data = {
            'user_input': message,
            'session_id': session.id,
            'conversation_history': session.context['conversation_history']
        }
        
        try:
            # Execute workflow
            state = await self.runtime.execute_workflow(
                workflow=workflow,
                trigger_data=trigger_data
            )
            
            # Extract response
            final_response = state.variables.get('_final_response', 'No response generated')
            
            # Update conversation history
            session.context['conversation_history'].append({
                'user': message,
                'agent': final_response,
                'timestamp': datetime.now().isoformat()
            })
            
            return {
                'message': final_response,
                'metadata': {
                    'execution_id': state.execution_id,
                    'duration': (state.end_time - state.start_time).total_seconds() if state.end_time else None,
                    'nodes_executed': len(state.nodes),
                    'test_mode': 'workflow'
                }
            }
            
        except Exception as e:
            return {
                'message': f"Error processing request: {str(e)}",
                'metadata': {
                    'error': True,
                    'test_mode': 'workflow'
                }
            }
    
    async def _test_with_generated_agent(self, session: TestSession, message: str) -> Dict[str, Any]:
        """Test agent using generated agent code"""
        # Generate agent if not already done
        if not session.agent_url:
            await self._generate_and_start_agent(session)
        
        if not session.agent_url:
            error_msg = getattr(session, 'agent_error', 'Unknown error')
            return {
                'message': f"Failed to start generated agent: {error_msg}",
                'metadata': {'error': True, 'test_mode': 'generated', 'error_details': error_msg}
            }
        
        try:
            # Send request to running agent
            import aiohttp
            async with aiohttp.ClientSession() as client_session:
                async with client_session.post(
                    f"{session.agent_url}/process",
                    json={
                        'user_input': message,
                        'session_id': session.id,
                        'conversation_history': session.context['conversation_history']
                    }
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        agent_response = result.get('response', 'No response')
                        
                        # Update conversation history
                        session.context['conversation_history'].append({
                            'user': message,
                            'agent': agent_response,
                            'timestamp': datetime.now().isoformat()
                        })
                        
                        return {
                            'message': agent_response,
                            'metadata': {
                                'success': result.get('success', True),
                                'test_mode': 'generated',
                                'agent_url': session.agent_url
                            }
                        }
                    else:
                        error_text = await response.text()
                        return {
                            'message': f"Agent error: {error_text}",
                            'metadata': {
                                'error': True,
                                'status_code': response.status,
                                'test_mode': 'generated'
                            }
                        }
                        
        except Exception as e:
            return {
                'message': f"Communication error: {str(e)}",
                'metadata': {
                    'error': True,
                    'test_mode': 'generated'
                }
            }
    
    async def _generate_and_start_agent(self, session: TestSession):
        """Generate agent code and start it for testing"""
        try:
            workflow = session.context['workflow']
            agent_config = session.context['agent_config']
            
            # Generate agent
            generator = UniversalAgentGenerator()
            temp_dir = Path(tempfile.mkdtemp(prefix=f"agent_test_{session.id}_"))
            
            files = generator.generate_agent(
                workflow=workflow,
                output_dir=temp_dir,
                agent_config=agent_config
            )
            
            # Install dependencies
            requirements_file = temp_dir / "requirements.txt"
            if requirements_file.exists():
                subprocess.run([
                    sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
                ], check=True, capture_output=True)
            
            # Start agent
            agent_file = temp_dir / "agent.py"
            if agent_file.exists():
                # Find available port
                import socket
                sock = socket.socket()
                sock.bind(('', 0))
                port = sock.getsockname()[1]
                sock.close()
                
                # Start agent process
                env = os.environ.copy()
                env['PORT'] = str(port)
                
                session.agent_process = subprocess.Popen([
                    sys.executable, str(agent_file)
                ], cwd=temp_dir, env=env)
                
                # Wait a moment for startup
                await asyncio.sleep(2)
                
                # Test if agent is responding
                agent_url = f"http://localhost:{port}"
                import aiohttp
                try:
                    async with aiohttp.ClientSession() as client_session:
                        async with client_session.get(f"{agent_url}/health") as response:
                            if response.status == 200:
                                session.agent_url = agent_url
                                return
                except:
                    pass
                
                # If we get here, agent didn't start properly
                if session.agent_process:
                    session.agent_process.terminate()
                    session.agent_process = None
                    
        except Exception as e:
            import traceback
            print(f"Error starting agent: {e}")
            print(f"Traceback: {traceback.format_exc()}")
            session.agent_error = str(e)
    
    async def get_session_messages(self, session_id: str) -> List[ChatMessage]:
        """Get all messages from a session"""
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        
        return self.sessions[session_id].messages
    
    async def clear_session(self, session_id: str):
        """Clear messages from a session"""
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        
        session = self.sessions[session_id]
        session.messages.clear()
        session.context['conversation_history'].clear()
    
    async def delete_session(self, session_id: str):
        """Delete a testing session"""
        if session_id not in self.sessions:
            return
        
        session = self.sessions[session_id]
        
        # Stop agent process if running
        if session.agent_process:
            try:
                session.agent_process.terminate()
                session.agent_process.wait(timeout=5)
            except:
                session.agent_process.kill()
        
        # Remove session
        del self.sessions[session_id]
    
    async def list_sessions(self) -> List[Dict[str, Any]]:
        """List all active testing sessions"""
        return [
            {
                'id': session.id,
                'agent_id': session.agent_id,
                'created_at': session.created_at.isoformat(),
                'message_count': len(session.messages),
                'agent_running': session.agent_url is not None
            }
            for session in self.sessions.values()
        ]
    
    async def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """Get detailed information about a session"""
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        
        session = self.sessions[session_id]
        workflow = session.context['workflow']
        
        return {
            'id': session.id,
            'agent_id': session.agent_id,
            'created_at': session.created_at.isoformat(),
            'message_count': len(session.messages),
            'agent_running': session.agent_url is not None,
            'agent_url': session.agent_url,
            'workflow_info': {
                'name': workflow.name,
                'description': workflow.description,
                'node_count': len(workflow.nodes),
                'edge_count': len(workflow.edges)
            },
            'context': {
                'conversation_length': len(session.context['conversation_history']),
                'session_data_keys': list(session.context['session_data'].keys())
            }
        }
    
    async def test_agent_capabilities(self, session_id: str) -> Dict[str, Any]:
        """Test various capabilities of the agent"""
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        
        session = self.sessions[session_id]
        workflow = session.context['workflow']
        
        # Analyze workflow capabilities
        capabilities = {
            'llm_enabled': False,
            'integrations': [],
            'tool_count': 0,
            'has_conditional_logic': False,
            'has_loops': False,
            'supported_actions': []
        }
        
        for node in workflow.nodes:
            node_type = node['type']
            
            if node_type == 'llm_intent_processor':
                capabilities['llm_enabled'] = True
            elif node_type in ['jira_integration', 'slack_integration', 'database', 'generic_api']:
                capabilities['integrations'].append(node_type)
                capabilities['tool_count'] += 1
            elif node_type == 'conditional':
                capabilities['has_conditional_logic'] = True
            elif node_type == 'loop':
                capabilities['has_loops'] = True
            
            # Extract supported actions from integration nodes
            config = node.get('config', {})
            if 'action' in config:
                capabilities['supported_actions'].append(config['action'])
        
        # Remove duplicates
        capabilities['integrations'] = list(set(capabilities['integrations']))
        capabilities['supported_actions'] = list(set(capabilities['supported_actions']))
        
        return capabilities
    
    def __del__(self):
        """Cleanup when tester is destroyed"""
        # Stop all running agent processes
        for session in self.sessions.values():
            if session.agent_process:
                try:
                    session.agent_process.terminate()
                except:
                    pass