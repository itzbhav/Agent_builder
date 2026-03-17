"""
LLM Provider Configuration and Management
========================================
Handles configuration for multiple LLM providers including OpenAI, Anthropic, 
Azure OpenAI, Google, and local models.
"""

from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from abc import ABC, abstractmethod


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    AZURE_OPENAI = "azure_openai"
    GOOGLE = "google"
    LOCAL = "local"
    CUSTOM = "custom"


class ModelCapability(str, Enum):
    """Model capabilities"""
    TEXT_GENERATION = "text_generation"
    CHAT = "chat"
    EMBEDDINGS = "embeddings"
    FUNCTION_CALLING = "function_calling"
    VISION = "vision"
    CODE_GENERATION = "code_generation"


class LLMModel(BaseModel):
    """LLM model definition"""
    id: str
    name: str
    provider: LLMProvider
    capabilities: List[ModelCapability]
    context_window: int
    max_tokens: Optional[int] = None
    cost_per_1k_input: Optional[float] = None
    cost_per_1k_output: Optional[float] = None
    description: Optional[str] = None
    deprecated: bool = False


class LLMProviderConfig(BaseModel):
    """Base configuration for LLM providers"""
    provider: LLMProvider
    config_name: str = Field(description="User-friendly name for this configuration (e.g., 'OpenAI Dev', 'Claude Personal')")
    enabled: bool = True
    api_key: Optional[str] = Field(default=None, description="API key for the provider")
    base_url: Optional[str] = Field(default=None, description="Base URL for API calls")
    organization: Optional[str] = Field(default=None, description="Organization ID")
    default_model: Optional[str] = None
    timeout: int = Field(default=30, description="Request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum number of retries")
    custom_headers: Dict[str, str] = Field(default_factory=dict)


class OpenAIConfig(LLMProviderConfig):
    """OpenAI specific configuration"""
    provider: LLMProvider = LLMProvider.OPENAI
    base_url: str = "https://api.openai.com/v1"
    config_name: str = Field(default="OpenAI Default", description="Configuration name")
    
    # OpenAI specific settings
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    frequency_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)


class AnthropicConfig(LLMProviderConfig):
    """Anthropic specific configuration"""
    provider: LLMProvider = LLMProvider.ANTHROPIC
    base_url: str = "https://api.anthropic.com/v1"
    config_name: str = Field(default="Anthropic Default", description="Configuration name")
    
    # Anthropic specific settings
    default_temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    default_max_tokens: int = Field(default=1024, ge=1)
    claude_version: str = Field(default="claude-3", description="Claude API version")


class AzureOpenAIConfig(LLMProviderConfig):
    """Azure OpenAI specific configuration"""
    provider: LLMProvider = LLMProvider.AZURE_OPENAI
    config_name: str = Field(default="Azure OpenAI Default", description="Configuration name")
    
    # Azure specific settings
    azure_endpoint: Optional[str] = Field(default=None, description="Azure OpenAI endpoint")
    api_version: str = Field(default="2024-02-15-preview", description="API version")
    deployment_name: Optional[str] = Field(default=None, description="Deployment name")
    
    def __init__(self, **data):
        # Set base_url based on azure_endpoint if not provided
        if 'base_url' not in data and data.get('azure_endpoint'):
            data['base_url'] = f"{data['azure_endpoint']}/openai"
        super().__init__(**data)


class GoogleConfig(LLMProviderConfig):
    """Google AI specific configuration"""
    provider: LLMProvider = LLMProvider.GOOGLE
    base_url: str = "https://generativelanguage.googleapis.com/v1"
    
    # Google specific settings
    default_temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    default_top_k: int = Field(default=40, ge=1)
    default_top_p: float = Field(default=0.95, ge=0.0, le=1.0)
    safety_settings: Dict[str, str] = Field(default_factory=dict)


class LocalModelConfig(LLMProviderConfig):
    """Local model configuration (Ollama, llama.cpp, etc.)"""
    provider: LLMProvider = LLMProvider.LOCAL
    
    # Local model specific settings
    model_path: Optional[str] = Field(default=None, description="Path to model file")
    model_type: str = Field(default="ollama", description="Type of local model server")
    gpu_layers: int = Field(default=0, description="Number of layers to offload to GPU")
    context_size: int = Field(default=2048, description="Context window size")
    
    def __init__(self, **data):
        # Set default base_url based on model_type if not provided
        if 'base_url' not in data or data['base_url'] is None:
            if data.get('model_type') == 'ollama':
                data['base_url'] = "http://localhost:11434"
            else:
                data['base_url'] = "http://localhost:8080"
        super().__init__(**data)


class CustomProviderConfig(LLMProviderConfig):
    """Custom LLM provider configuration"""
    provider: LLMProvider = LLMProvider.CUSTOM
    
    # Custom provider settings
    auth_type: str = Field(default="bearer", description="Authentication type")
    model_list_endpoint: Optional[str] = None
    chat_endpoint: Optional[str] = Field(default=None, description="Chat completion endpoint")
    embeddings_endpoint: Optional[str] = None
    request_format: Dict[str, Any] = Field(default_factory=dict)
    response_format: Dict[str, Any] = Field(default_factory=dict)


class LLMProviderRegistry:
    """Registry for LLM providers and models with support for multiple named configurations"""
    
    def __init__(self):
        # Changed to support multiple configs per provider type
        self.named_providers: Dict[str, LLMProviderConfig] = {}  # config_name -> config
        self.providers: Dict[LLMProvider, LLMProviderConfig] = {}  # Legacy support
        self.models: Dict[str, LLMModel] = {}
        self._initialize_default_models()
    
    def _initialize_default_models(self):
        """Initialize default models for each provider"""
        # OpenAI models
        openai_models = [
            LLMModel(
                id="gpt-4-turbo",
                name="GPT-4 Turbo",
                provider=LLMProvider.OPENAI,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.FUNCTION_CALLING,
                    ModelCapability.VISION,
                    ModelCapability.CODE_GENERATION
                ],
                context_window=128000,
                max_tokens=4096,
                cost_per_1k_input=0.01,
                cost_per_1k_output=0.03,
                description="Most capable GPT-4 model with vision"
            ),
            LLMModel(
                id="gpt-4",
                name="GPT-4",
                provider=LLMProvider.OPENAI,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.FUNCTION_CALLING,
                    ModelCapability.CODE_GENERATION
                ],
                context_window=8192,
                max_tokens=4096,
                cost_per_1k_input=0.03,
                cost_per_1k_output=0.06
            ),
            LLMModel(
                id="gpt-3.5-turbo",
                name="GPT-3.5 Turbo",
                provider=LLMProvider.OPENAI,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.FUNCTION_CALLING
                ],
                context_window=16385,
                max_tokens=4096,
                cost_per_1k_input=0.0005,
                cost_per_1k_output=0.0015,
                description="Fast and cost-effective model"
            ),
        ]
        
        # Anthropic models
        anthropic_models = [
            LLMModel(
                id="claude-3-opus",
                name="Claude 3 Opus",
                provider=LLMProvider.ANTHROPIC,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.VISION,
                    ModelCapability.CODE_GENERATION
                ],
                context_window=200000,
                max_tokens=4096,
                cost_per_1k_input=0.015,
                cost_per_1k_output=0.075,
                description="Most capable Claude model"
            ),
            LLMModel(
                id="claude-3-sonnet",
                name="Claude 3 Sonnet",
                provider=LLMProvider.ANTHROPIC,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.VISION,
                    ModelCapability.CODE_GENERATION
                ],
                context_window=200000,
                max_tokens=4096,
                cost_per_1k_input=0.003,
                cost_per_1k_output=0.015,
                description="Balanced performance and cost"
            ),
            LLMModel(
                id="claude-3-haiku",
                name="Claude 3 Haiku",
                provider=LLMProvider.ANTHROPIC,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.VISION
                ],
                context_window=200000,
                max_tokens=4096,
                cost_per_1k_input=0.00025,
                cost_per_1k_output=0.00125,
                description="Fast and affordable"
            ),
        ]
        
        # Google models
        google_models = [
            LLMModel(
                id="gemini-1.5-pro",
                name="Gemini 1.5 Pro",
                provider=LLMProvider.GOOGLE,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.VISION,
                    ModelCapability.CODE_GENERATION
                ],
                context_window=1000000,
                max_tokens=8192,
                description="Long context multimodal model"
            ),
            LLMModel(
                id="gemini-1.5-flash",
                name="Gemini 1.5 Flash",
                provider=LLMProvider.GOOGLE,
                capabilities=[
                    ModelCapability.TEXT_GENERATION,
                    ModelCapability.CHAT,
                    ModelCapability.VISION
                ],
                context_window=1000000,
                max_tokens=8192,
                description="Fast multimodal model"
            ),
        ]
        
        # Add all models to registry
        for model in openai_models + anthropic_models + google_models:
            self.models[model.id] = model
    
    def register_provider(self, config: LLMProviderConfig):
        """Register an LLM provider with named configuration support"""
        # Store in named providers dict
        config_name = config.config_name
        self.named_providers[config_name] = config
        
        # Also store in legacy dict (overwrite previous of same type for backwards compatibility)
        self.providers[config.provider] = config
    
    def get_provider(self, provider: LLMProvider) -> Optional[LLMProviderConfig]:
        """Get provider configuration by enum (legacy support)"""
        return self.providers.get(provider)
    
    def get_named_provider(self, config_name: str) -> Optional[LLMProviderConfig]:
        """Get provider configuration by name"""
        return self.named_providers.get(config_name)
    
    def list_named_providers(self) -> List[LLMProviderConfig]:
        """List all named provider configurations"""
        return list(self.named_providers.values())
    
    def delete_named_provider(self, config_name: str) -> bool:
        """Delete a named provider configuration"""
        if config_name in self.named_providers:
            del self.named_providers[config_name]
            return True
        return False
    
    def get_model(self, model_id: str) -> Optional[LLMModel]:
        """Get model by ID"""
        return self.models.get(model_id)
    
    def list_models(self, provider: Optional[LLMProvider] = None) -> List[LLMModel]:
        """List all models, optionally filtered by provider"""
        models = list(self.models.values())
        if provider:
            models = [m for m in models if m.provider == provider]
        return models
    
    def list_providers(self) -> List[LLMProviderConfig]:
        """List all registered providers"""
        return list(self.providers.values())
    
    def validate_model_provider(self, model_id: str, provider: LLMProvider) -> bool:
        """Validate that a model belongs to a provider"""
        model = self.get_model(model_id)
        return model and model.provider == provider


# Global registry instance
llm_registry = LLMProviderRegistry()