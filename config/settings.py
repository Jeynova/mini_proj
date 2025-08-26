"""
Configuration management for Smart Data Scout.

This module provides centralized configuration management using environment variables
with validation and type safety.
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator, model_validator, model_validator


class AppConfig(BaseSettings):
    """
    Application configuration with environment variable support and validation.
    
    All configuration values can be overridden via environment variables.
    """
    
    # LLM Backend Configuration
    llm_backend: str = Field(default="groq", description="LLM backend to use")
    
    # GroqCloud Settings
    groq_api_key: Optional[str] = Field(default=None, description="GroqCloud API key")
    groq_model: str = Field(default="llama-3.1-8b-instant", description="GroqCloud model")
    
    # Ollama Settings
    ollama_base_url: str = Field(default="http://localhost:11434", description="Ollama base URL")
    ollama_model: str = Field(default="llama3", description="Ollama model")
    
    # MCP Server Configuration
    web_search_server_url: Optional[str] = Field(default=None, description="Web search MCP server URL")
    web_search_api_key: Optional[str] = Field(default=None, description="Web search API key")
    file_server_url: Optional[str] = Field(default=None, description="File server MCP URL")
    file_server_root: Optional[str] = Field(default=None, description="File server root directory")
    insights_server_url: Optional[str] = Field(default=None, description="Insights server MCP URL")
    
    # Application Settings
    max_retries: int = Field(default=3, description="Maximum number of retries for failed operations")
    retry_delay: float = Field(default=1.0, description="Delay between retries in seconds")
    request_timeout: float = Field(default=30.0, description="HTTP request timeout in seconds")
    max_concurrent_requests: int = Field(default=5, description="Maximum concurrent requests")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json or text)")
    log_file: str = Field(default="logs/smart_data_scout.log", description="Log file path")
    enable_console_logging: bool = Field(default=True, description="Enable console logging")
    
    # Streamlit Configuration
    streamlit_port: int = Field(default=8501, description="Streamlit port")
    streamlit_host: str = Field(default="localhost", description="Streamlit host")
    enable_streaming: bool = Field(default=True, description="Enable streaming responses")
    max_response_length: int = Field(default=10000, description="Maximum response length")
    
    # Security Settings
    allowed_hosts: str = Field(default="localhost,127.0.0.1", description="Allowed hosts")
    enable_cors: bool = Field(default=False, description="Enable CORS")
    session_timeout: int = Field(default=3600, description="Session timeout in seconds")
    
    @field_validator('llm_backend')
    @classmethod
    def validate_llm_backend(cls, v: str) -> str:
        """Validate LLM backend choice."""
        allowed_backends = ['groq', 'ollama']
        if v.lower() not in allowed_backends:
            raise ValueError(f"LLM backend must be one of: {allowed_backends}")
        return v.lower()
    
    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate logging level."""
        allowed_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in allowed_levels:
            raise ValueError(f"Log level must be one of: {allowed_levels}")
        return v.upper()
    
    @field_validator('groq_api_key')
    @classmethod
    def validate_groq_api_key(cls, v: Optional[str]) -> Optional[str]:
        """Validate GroqCloud API key when using groq backend."""
        # Note: Cross-field validation moved to model_validator
        return v
    
    @model_validator(mode='after')
    def validate_backend_requirements(self) -> 'AppConfig':
        """Validate that required API keys are provided for the selected backend."""
        if self.llm_backend == 'groq' and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when using 'groq' backend")
        return self
    
    def get_allowed_hosts_list(self) -> list[str]:
        """Get allowed hosts as a list."""
        return [host.strip() for host in self.allowed_hosts.split(',')]
    
    model_config = {
        "env_file": "config/.env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False
    }


def load_config() -> AppConfig:
    """
    Load and validate application configuration.
    
    Returns:
        AppConfig: Validated configuration instance
        
    Raises:
        ValidationError: If configuration validation fails
    """
    # Load environment variables from .env file
    env_path = Path(__file__).parent.parent / "config" / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    
    # Create and validate configuration
    config = AppConfig()
    
    # Ensure required directories exist
    log_dir = Path(config.log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    return config


# Global configuration instance
config = load_config()
