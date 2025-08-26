"""
LLM Backend integration for Smart Data Scout.

Provides unified interface for different LLM backends (GroqCloud, Ollama)
with streaming support and error handling.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List, Optional, Union

import httpx
from groq import AsyncGroq
from openai import AsyncOpenAI

from config.settings import config

logger = logging.getLogger(__name__)


class LLMBackend(ABC):
    """Abstract base class for LLM backends."""
    
    @abstractmethod
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs
    ) -> Union[str, AsyncIterator[str]]:
        """Generate response from the LLM."""
        pass
    
    @abstractmethod
    async def generate_tool_calls(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict[str, Any]],
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Generate tool calls from the LLM."""
        pass


class GroqBackend(LLMBackend):
    """GroqCloud LLM backend implementation."""
    
    def __init__(self):
        """Initialize GroqCloud backend."""
        if not config.groq_api_key:
            raise ValueError("GROQ_API_KEY is required for GroqCloud backend")
        
        self.client = AsyncGroq(api_key=config.groq_api_key)
        self.model = config.groq_model
        
        logger.info(f"Initialized GroqCloud backend with model: {self.model}")
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs
    ) -> Union[str, AsyncIterator[str]]:
        """Generate response using GroqCloud API."""
        try:
            request_params = {
                "model": self.model,
                "messages": messages,
                "stream": stream,
                "temperature": kwargs.get("temperature", 0.1),
                "max_tokens": kwargs.get("max_tokens", 2000),
            }
            
            if tools:
                request_params["tools"] = tools
                request_params["tool_choice"] = "auto"
            
            if stream:
                return self._stream_response(request_params)
            
            response = await self.client.chat.completions.create(**request_params)
            return response.choices[0].message.content or ""
            
        except Exception as e:
            logger.error(f"GroqCloud API error: {e}")
            raise
    
    async def _stream_response(self, params: Dict[str, Any]) -> AsyncIterator[str]:
        """Stream response from GroqCloud."""
        try:
            stream = await self.client.chat.completions.create(**params)
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"GroqCloud streaming error: {e}")
            yield f"Error: {str(e)}"
    
    async def generate_tool_calls(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict[str, Any]],
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Generate tool calls using GroqCloud."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=kwargs.get("temperature", 0.1),
                max_tokens=kwargs.get("max_tokens", 1000)
            )
            
            message = response.choices[0].message
            
            if message.tool_calls:
                tool_calls = []
                for tool_call in message.tool_calls:
                    tool_calls.append({
                        "id": tool_call.id,
                        "name": tool_call.function.name,
                        "arguments": json.loads(tool_call.function.arguments)
                    })
                return tool_calls
            
            return []
            
        except Exception as e:
            logger.error(f"GroqCloud tool calls error: {e}")
            return []


class OllamaBackend(LLMBackend):
    """Ollama local LLM backend implementation."""
    
    def __init__(self):
        """Initialize Ollama backend."""
        self.base_url = config.ollama_base_url
        self.model = config.ollama_model
        self.client = AsyncOpenAI(
            base_url=f"{self.base_url}/v1",
            api_key="ollama"  # Ollama doesn't require API key
        )
        
        logger.info(f"Initialized Ollama backend with model: {self.model} at {self.base_url}")
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs
    ) -> Union[str, AsyncIterator[str]]:
        """Generate response using Ollama API."""
        try:
            # Check if Ollama is available
            await self._check_ollama_health()
            
            request_params = {
                "model": self.model,
                "messages": messages,
                "stream": stream,
                "temperature": kwargs.get("temperature", 0.1),
                "max_tokens": kwargs.get("max_tokens", 2000),
            }
            
            if stream:
                return self._stream_response(request_params)
            
            response = await self.client.chat.completions.create(**request_params)
            return response.choices[0].message.content or ""
            
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise
    
    async def _stream_response(self, params: Dict[str, Any]) -> AsyncIterator[str]:
        """Stream response from Ollama."""
        try:
            stream = await self.client.chat.completions.create(**params)
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"Ollama streaming error: {e}")
            yield f"Error: {str(e)}"
    
    async def generate_tool_calls(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict[str, Any]],
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Generate tool calls using Ollama (simplified implementation)."""
        try:
            # Ollama may not support function calling, so we use text generation
            # to simulate tool calling decisions
            system_prompt = self._create_tool_calling_prompt(tools)
            
            enhanced_messages = [
                {"role": "system", "content": system_prompt},
                *messages,
                {"role": "user", "content": "Based on the available tools, what should I do next? Respond with a JSON object containing tool calls."}
            ]
            
            response = await self.generate_response(
                enhanced_messages,
                stream=False,
                temperature=kwargs.get("temperature", 0.1)
            )
            
            # Parse the response to extract tool calls
            return self._parse_tool_calls_from_response(response)
            
        except Exception as e:
            logger.error(f"Ollama tool calls error: {e}")
            return []
    
    def _create_tool_calling_prompt(self, tools: List[Dict[str, Any]]) -> str:
        """Create a system prompt for tool calling simulation."""
        tool_descriptions = []
        for tool in tools:
            tool_desc = f"- {tool['function']['name']}: {tool['function']['description']}"
            if 'parameters' in tool['function']:
                params = tool['function']['parameters'].get('properties', {})
                param_list = ", ".join(params.keys())
                tool_desc += f" (Parameters: {param_list})"
            tool_descriptions.append(tool_desc)
        
        return f"""You are an AI assistant with access to the following tools:

{chr(10).join(tool_descriptions)}

When you need to use tools, respond with a JSON object in this format:
{{
    "tool_calls": [
        {{
            "name": "tool_name",
            "arguments": {{
                "parameter1": "value1",
                "parameter2": "value2"
            }}
        }}
    ]
}}

If no tools are needed, respond normally with text."""
    
    def _parse_tool_calls_from_response(self, response: str) -> List[Dict[str, Any]]:
        """Parse tool calls from Ollama response."""
        try:
            # Try to extract JSON from the response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                if 'tool_calls' in parsed:
                    tool_calls = []
                    for i, call in enumerate(parsed['tool_calls']):
                        tool_calls.append({
                            "id": f"call_{i}",
                            "name": call["name"],
                            "arguments": call["arguments"]
                        })
                    return tool_calls
            
            return []
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse tool calls from Ollama response: {e}")
            return []
    
    async def _check_ollama_health(self) -> None:
        """Check if Ollama service is running."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags", timeout=5.0)
                if response.status_code != 200:
                    raise ConnectionError(f"Ollama service not available: {response.status_code}")
        except Exception as e:
            raise ConnectionError(f"Cannot connect to Ollama at {self.base_url}: {e}")


def create_llm_backend() -> LLMBackend:
    """
    Create appropriate LLM backend based on configuration.
    
    Returns:
        LLMBackend: Configured LLM backend instance
        
    Raises:
        ValueError: If backend configuration is invalid
        ConnectionError: If backend service is unavailable
    """
    backend_type = config.llm_backend.lower()
    
    if backend_type == "groq":
        return GroqBackend()
    elif backend_type == "ollama":
        return OllamaBackend()
    else:
        raise ValueError(f"Unsupported LLM backend: {backend_type}")


# Global LLM backend instance
llm_backend = create_llm_backend()
