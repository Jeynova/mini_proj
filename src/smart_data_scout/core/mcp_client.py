"""
MCP (Model Context Protocol) Client implementation for Smart Data Scout.

Handles communication with multiple MCP servers, tool discovery, and execution
with comprehensive error handling and retry logic.
"""

import asyncio
import json
import logging
import subprocess
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

import httpx

from config.settings import config

logger = logging.getLogger(__name__)


@dataclass
class MCPTool:
    """Represents an MCP tool with its metadata."""
    name: str
    description: str
    parameters: Dict[str, Any]
    server_id: str


@dataclass
class MCPServer:
    """Represents an MCP server configuration."""
    id: str
    name: str
    url: str
    api_key: Optional[str] = None
    process: Optional[subprocess.Popen] = None
    tools: List[MCPTool] = None
    
    def __post_init__(self):
        if self.tools is None:
            self.tools = []


class MCPClient:
    """
    MCP Client for managing multiple server connections and tool execution.
    
    Provides high-level interface for discovering and executing tools across
    multiple MCP servers with robust error handling and retry mechanisms.
    """
    
    def __init__(self):
        """Initialize MCP client."""
        self.servers: Dict[str, MCPServer] = {}
        self.tools: Dict[str, MCPTool] = {}
        self._session_id = str(uuid.uuid4())
        
        logger.info(f"Initialized MCP client with session ID: {self._session_id}")
    
    async def add_server(
        self,
        server_id: str,
        server_name: str,
        server_url: str,
        api_key: Optional[str] = None
    ) -> bool:
        """
        Add and initialize an MCP server.
        
        Args:
            server_id: Unique identifier for the server
            server_name: Human-readable name for the server
            server_url: URL or command to start the server
            api_key: Optional API key for the server
            
        Returns:
            bool: True if server was successfully added and initialized
        """
        try:
            server = MCPServer(
                id=server_id,
                name=server_name,
                url=server_url,
                api_key=api_key
            )
            
            # Start the server if it's a stdio URL
            if server_url.startswith("stdio://"):
                success = await self._start_stdio_server(server)
                if not success:
                    logger.error(f"Failed to start stdio server: {server_id}")
                    return False
            
            # Discover available tools
            tools = await self._discover_tools(server)
            server.tools = tools
            
            # Register tools globally
            for tool in tools:
                self.tools[f"{server_id}.{tool.name}"] = tool
            
            self.servers[server_id] = server
            logger.info(f"Successfully added server '{server_name}' with {len(tools)} tools")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add server {server_id}: {e}")
            return False
    
    async def add_stdio_server(
        self,
        server_id: str,
        script_path: str,
        server_name: Optional[str] = None
    ) -> bool:
        """
        Add a stdio-based MCP server.
        
        Args:
            server_id: Unique identifier for the server
            script_path: Path to the server script
            server_name: Human-readable name for the server
            
        Returns:
            bool: True if server was successfully added and initialized
        """
        try:
            if server_name is None:
                server_name = f"{server_id.title()} Server"
            
            # Use stdio:// URL format for consistency
            server_url = f"stdio://{script_path}"
            
            return await self.add_server(
                server_id=server_id,
                server_name=server_name,
                server_url=server_url
            )
            
        except Exception as e:
            logger.error(f"Failed to add stdio server {server_id}: {e}")
            return False
    
    async def _start_stdio_server(self, server: MCPServer) -> bool:
        """Start a stdio-based MCP server."""
        try:
            # Extract the actual script path from stdio:// URL
            script_path = server.url.replace("stdio://", "")
            
            # Start the server process
            process = subprocess.Popen(
                ["python", script_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            server.process = process
            
            # Wait a bit for the server to start
            await asyncio.sleep(1.0)
            
            # Check if process is still running
            if process.poll() is None:
                logger.info(f"Successfully started stdio server: {script_path}")
                return True
            else:
                logger.error(f"Stdio server failed to start: {script_path}")
                return False
            
        except Exception as e:
            logger.error(f"Error starting stdio server: {e}")
            return False
    
    async def _discover_tools(self, server: MCPServer) -> List[MCPTool]:
        """Discover available tools from an MCP server."""
        try:
            if server.url.startswith("stdio://"):
                return await self._discover_stdio_tools(server)
            elif server.url.startswith("http"):
                return await self._discover_http_tools(server)
            else:
                logger.warning(f"Unsupported server URL format: {server.url}")
                return []
                
        except Exception as e:
            logger.error(f"Error discovering tools from {server.id}: {e}")
            return []
    
    async def _discover_stdio_tools(self, server: MCPServer) -> List[MCPTool]:
        """Discover tools from a stdio-based MCP server."""
        if not server.process:
            return []
        
        try:
            # Send tools/list request
            request = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/list"
            }
            
            # Send request to the server
            server.process.stdin.write(json.dumps(request) + "\n")
            server.process.stdin.flush()
            
            # Read response
            response_line = server.process.stdout.readline()
            if not response_line:
                logger.warning(f"No response from stdio server {server.id}")
                return []
            
            response = json.loads(response_line.strip())
            
            if "result" in response and "tools" in response["result"]:
                tools = []
                for tool_data in response["result"]["tools"]:
                    tool = MCPTool(
                        name=tool_data["name"],
                        description=tool_data.get("description", ""),
                        parameters=tool_data.get("inputSchema", {}),
                        server_id=server.id
                    )
                    tools.append(tool)
                
                logger.info(f"Discovered {len(tools)} tools from stdio server {server.id}")
                return tools
            
            return []
            
        except Exception as e:
            logger.error(f"Error discovering stdio tools from {server.id}: {e}")
            return []
    
    async def _discover_http_tools(self, server: MCPServer) -> List[MCPTool]:
        """Discover tools from an HTTP-based MCP server."""
        try:
            headers = {}
            if server.api_key:
                headers["Authorization"] = f"Bearer {server.api_key}"
            
            async with httpx.AsyncClient(timeout=config.request_timeout) as client:
                response = await client.post(
                    f"{server.url}/tools/list",
                    headers=headers,
                    json={
                        "jsonrpc": "2.0",
                        "id": str(uuid.uuid4()),
                        "method": "tools/list"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if "result" in data and "tools" in data["result"]:
                        tools = []
                        for tool_data in data["result"]["tools"]:
                            tool = MCPTool(
                                name=tool_data["name"],
                                description=tool_data.get("description", ""),
                                parameters=tool_data.get("inputSchema", {}),
                                server_id=server.id
                            )
                            tools.append(tool)
                        
                        logger.info(f"Discovered {len(tools)} tools from HTTP server {server.id}")
                        return tools
                
                logger.warning(f"Failed to discover tools from HTTP server {server.id}: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error discovering HTTP tools from {server.id}: {e}")
            return []
    
    async def execute_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        retry_count: int = None
    ) -> Dict[str, Any]:
        """
        Execute a tool with the given arguments.
        
        Args:
            tool_name: Name of the tool to execute (can include server prefix)
            arguments: Tool arguments
            retry_count: Number of retries (defaults to config.max_retries)
            
        Returns:
            Dict containing the tool execution result
        """
        if retry_count is None:
            retry_count = config.max_retries
        
        # Find the tool
        tool = self.tools.get(tool_name)
        if not tool:
            # Try without server prefix
            for full_name, t in self.tools.items():
                if full_name.endswith(f".{tool_name}"):
                    tool = t
                    tool_name = full_name
                    break
        
        if not tool:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        server = self.servers.get(tool.server_id)
        if not server:
            raise ValueError(f"Server '{tool.server_id}' not found")
        
        # Execute with retry logic
        last_error = None
        for attempt in range(retry_count + 1):
            try:
                logger.info(f"Executing tool '{tool_name}' (attempt {attempt + 1}/{retry_count + 1})")
                
                if server.url.startswith("stdio://"):
                    result = await self._execute_stdio_tool(server, tool, arguments)
                else:
                    result = await self._execute_http_tool(server, tool, arguments)
                
                logger.info(f"Successfully executed tool '{tool_name}'")
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name,
                    "attempts": attempt + 1
                }
                
            except Exception as e:
                last_error = e
                logger.warning(f"Tool execution attempt {attempt + 1} failed: {e}")
                
                if attempt < retry_count:
                    await asyncio.sleep(config.retry_delay * (attempt + 1))
                else:
                    logger.error(f"All attempts failed for tool '{tool_name}': {e}")
        
        return {
            "success": False,
            "error": str(last_error),
            "tool": tool_name,
            "attempts": retry_count + 1
        }
    
    async def _execute_stdio_tool(
        self,
        server: MCPServer,
        tool: MCPTool,
        arguments: Dict[str, Any]
    ) -> Any:
        """Execute a tool on a stdio-based MCP server."""
        if not server.process or server.process.poll() is not None:
            raise RuntimeError(f"Stdio server {server.id} is not running")
        
        try:
            request = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/call",
                "params": {
                    "name": tool.name,
                    "arguments": arguments
                }
            }
            
            # Send request
            server.process.stdin.write(json.dumps(request) + "\n")
            server.process.stdin.flush()
            
            # Read response
            response_line = server.process.stdout.readline()
            if not response_line:
                raise RuntimeError("No response from stdio server")
            
            response = json.loads(response_line.strip())
            
            if "error" in response:
                raise RuntimeError(f"Server error: {response['error']}")
            
            return response.get("result")
            
        except Exception as e:
            logger.error(f"Stdio tool execution error: {e}")
            raise
    
    async def _execute_http_tool(
        self,
        server: MCPServer,
        tool: MCPTool,
        arguments: Dict[str, Any]
    ) -> Any:
        """Execute a tool on an HTTP-based MCP server."""
        try:
            headers = {"Content-Type": "application/json"}
            if server.api_key:
                headers["Authorization"] = f"Bearer {server.api_key}"
            
            request_data = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/call",
                "params": {
                    "name": tool.name,
                    "arguments": arguments
                }
            }
            
            async with httpx.AsyncClient(timeout=config.request_timeout) as client:
                response = await client.post(
                    f"{server.url}/tools/call",
                    headers=headers,
                    json=request_data
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if "error" in data:
                        raise RuntimeError(f"Server error: {data['error']}")
                    return data.get("result")
                else:
                    raise RuntimeError(f"HTTP error: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"HTTP tool execution error: {e}")
            raise
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of all available tools across all servers."""
        tools_list = []
        
        for tool_name, tool in self.tools.items():
            server = self.servers.get(tool.server_id)
            tools_list.append({
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool.description,
                    "parameters": tool.parameters
                },
                "server": server.name if server else "unknown"
            })
        
        return tools_list
    
    async def shutdown(self):
        """Shutdown all MCP servers and clean up resources."""
        logger.info("Shutting down MCP client...")
        
        for server_id, server in self.servers.items():
            if server.process:
                try:
                    server.process.terminate()
                    await asyncio.sleep(1.0)
                    
                    if server.process.poll() is None:
                        server.process.kill()
                    
                    logger.info(f"Shut down stdio server: {server_id}")
                except Exception as e:
                    logger.error(f"Error shutting down server {server_id}: {e}")
        
        self.servers.clear()
        self.tools.clear()
        logger.info("MCP client shutdown complete")
