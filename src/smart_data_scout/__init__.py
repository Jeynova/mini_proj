"""
Smart Data Scout - Core Package

Expert-level agentic application for intelligent data discovery and analysis.
"""

__version__ = "1.0.0"
__author__ = "Expert AI Engineering Team"
__description__ = "Professional MCP-based agentic data analysis system"

from .core.orchestrator import SmartDataScoutOrchestrator
from .core.llm_backend import LLMBackend, create_llm_backend
from .core.mcp_client import MCPClient

__all__ = [
    "SmartDataScoutOrchestrator",
    "LLMBackend", 
    "create_llm_backend",
    "MCPClient"
]
