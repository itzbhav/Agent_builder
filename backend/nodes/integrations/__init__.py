"""
Integration Nodes Package
=========================
Integration nodes for external services and APIs.
Automatically patches all integration nodes to use centralized configuration.
"""

from typing import Dict, Any
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def patch_integration_node_for_centralized_config(NodeClass):
    """
    Dynamically patch an integration node to use centralized configuration.
    This allows any integration node to use centralized credentials without modification.
    """
    # Check if already patched
    if getattr(NodeClass, '_centralized_config_patched', False):
        return NodeClass
    
    # Store original methods
    original_init = NodeClass.__init__
    original_execute = NodeClass.execute
    
    def patched_init(self, node_id: str, config: Dict[str, Any]):
        """Patched init that injects credentials from centralized config."""
        # Call original init first
        original_init(self, node_id, config)
        
        # Check configuration mode
        config_mode = config.get('integration_config_name')
        
        # Handle different configuration modes
        use_centralized = False
        config_name = None
        
        if config_mode == '__manual__':
            # Manual mode - NEVER use centralized config, respect user choice
            use_centralized = False
        elif config_mode and config_mode not in ['__manual__', '__auto__']:
            # Specific config explicitly selected by user
            use_centralized = True
            config_name = config_mode
        else:
            # No explicit selection - only use centralized if user hasn't provided manual credentials
            credential_fields = ['api_token', 'api_key', 'api_secret', 'access_token', 'bot_token']
            has_credentials = any(config.get(field) for field in credential_fields)
            
            if has_credentials:
                # Has manual credentials, use them
                use_centralized = False
            elif config_mode == '__auto__':
                # User explicitly selected auto mode - allow centralized fallback
                use_centralized = True
                config_name = None  # Will use default if available
            else:
                # No selection and no credentials - DON'T auto-inject someone else's credentials
                use_centralized = False
        
        # Legacy support: If use_centralized_config is explicitly set to False, respect it
        if config.get('use_centralized_config') is False:
            use_centralized = False
        
        if use_centralized:
            try:
                # Get the integration ID from node definition
                definition = self.get_definition()
                integration_id = definition.id
                
                # Import here to avoid circular imports
                import sys
                from pathlib import Path
                sys.path.insert(0, str(Path(__file__).parent.parent.parent))
                
                from core.integration_manager import get_integration_manager
                manager = get_integration_manager()
                
                # Get credentials from centralized config
                credentials = manager.get_credentials_for_node(integration_id, config_name)
                
                if credentials:
                    # Inject credentials into config (only if not already set)
                    injected_fields = []
                    for field_name, field_value in credentials.items():
                        if field_name not in self.config or not self.config[field_name]:
                            self.config[field_name] = field_value
                            injected_fields.append(field_name)
                    
                    if injected_fields:
                        config_source = f"config '{config_name}'" if config_name else "default config"
                        print(f"[{self.__class__.__name__}] Using credentials from {config_source}")
            except Exception as e:
                print(f"[{self.__class__.__name__}] Note: Centralized config not available: {e}")
    
    async def patched_execute(self, context: Dict[str, Any]) -> Any:
        """Patched execute that validates required credentials before execution."""
        try:
            # Get the integration ID
            definition = self.get_definition()
            integration_id = definition.id
            
            # Import here to avoid circular imports
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent.parent.parent))
            
            from core.integration_manager import get_integration_manager
            manager = get_integration_manager()
            
            # Get metadata to check required fields
            metadata = manager.get_integration_metadata(integration_id)
            
            if metadata:
                credential_fields = metadata.get('credential_fields', {})
                missing_fields = []
                
                # Check for missing required credentials
                for field_name, field_info in credential_fields.items():
                    if field_info.get('required'):
                        field_value = self.config.get(field_name)
                        if not field_value or field_value == '':
                            missing_fields.append(field_info.get('title', field_name))
                
                if missing_fields:
                    # Check if user has made an explicit configuration choice
                    config_mode = self.config.get('integration_config_name')
                    
                    if not config_mode:
                        # No explicit choice made - guide user to configure
                        return {
                            'success': False,
                            'error': 'Integration credentials not configured',
                            'help': 'Please either:\n1. Configure credentials in the Integration Configuration panel, or\n2. Select "Manual Configuration" and enter credentials directly in this node',
                            'integration': integration_id,
                            'action_required': 'configure_credentials'
                        }
                    else:
                        # User made a choice but credentials are still missing
                        return {
                            'success': False,
                            'error': f'Missing required credentials: {", ".join(missing_fields)}',
                            'help': 'Please check your integration configuration or switch to manual configuration',
                            'integration': integration_id
                        }
        except Exception as e:
            # If integration manager is not available, just proceed with original behavior
            pass
        
        # Call original execute method
        return await original_execute(self, context)
    
    # Apply the patches
    NodeClass.__init__ = patched_init
    NodeClass.execute = patched_execute
    
    # Mark as patched to avoid double-patching
    NodeClass._centralized_config_patched = True
    
    return NodeClass


# Import integration node classes and patch them
from .generic_api import GenericAPINode
from .jira import JiraIntegrationNode
from .slack import SlackIntegrationNode
from .slack_advanced import SlackAdvancedIntegrationNode
from .salesforce import SalesforceIntegrationNode
from .github import GitHubIntegrationNode
from .email import EmailIntegrationNode
from .notion import NotionIntegrationNode

# Import Razorpay if it exists
try:
    from .razorpay import RazorpayIntegrationNode
    has_razorpay = True
except ImportError:
    has_razorpay = False

# Patch all integration nodes
patch_integration_node_for_centralized_config(GenericAPINode)
patch_integration_node_for_centralized_config(JiraIntegrationNode)
patch_integration_node_for_centralized_config(SlackIntegrationNode)
patch_integration_node_for_centralized_config(SlackAdvancedIntegrationNode)
patch_integration_node_for_centralized_config(SalesforceIntegrationNode)
patch_integration_node_for_centralized_config(GitHubIntegrationNode)
patch_integration_node_for_centralized_config(EmailIntegrationNode)
patch_integration_node_for_centralized_config(NotionIntegrationNode)

if has_razorpay:
    patch_integration_node_for_centralized_config(RazorpayIntegrationNode)

print("✅ Integration nodes patched for centralized configuration support")

__all__ = [
    'GenericAPINode',
    'JiraIntegrationNode',
    'SlackIntegrationNode',
    'SlackAdvancedIntegrationNode',
    'SalesforceIntegrationNode',
    'GitHubIntegrationNode',
    'EmailIntegrationNode',
    'NotionIntegrationNode'
]

if has_razorpay:
    __all__.append('RazorpayIntegrationNode')