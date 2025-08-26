"""
Test suite for Smart Data Scout core functionality.

Comprehensive tests for orchestrator, MCP client, and LLM backend
with mocking and async support.
"""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Import modules under test
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from smart_data_scout.core.orchestrator import SmartDataScoutOrchestrator, ExecutionStatus
from smart_data_scout.core.mcp_client import MCPClient, MCPTool, MCPServer
from smart_data_scout.core.llm_backend import GroqBackend, OllamaBackend


class TestMCPClient:
    """Test suite for MCP Client functionality."""
    
    @pytest.fixture
    def mcp_client(self):
        """Create MCP client instance for testing."""
        return MCPClient()
    
    @pytest.mark.asyncio
    async def test_add_server_success(self, mcp_client):
        """Test successful server addition."""
        with patch.object(mcp_client, '_start_stdio_server', return_value=True), \
             patch.object(mcp_client, '_discover_tools', return_value=[]):
            
            result = await mcp_client.add_server(
                server_id="test_server",
                server_name="Test Server",
                server_url="stdio://test.py"
            )
            
            assert result is True
            assert "test_server" in mcp_client.servers
    
    @pytest.mark.asyncio
    async def test_discover_stdio_tools(self, mcp_client):
        """Test tool discovery from stdio server."""
        mock_server = MCPServer(
            id="test_server",
            name="Test Server",
            url="stdio://test.py"
        )
        
        # Mock process with stdout
        mock_process = MagicMock()
        mock_process.stdout.readline.return_value = json.dumps({
            "result": {
                "tools": [
                    {
                        "name": "test_tool",
                        "description": "Test tool description",
                        "inputSchema": {"type": "object"}
                    }
                ]
            }
        }) + "\n"
        mock_server.process = mock_process
        
        tools = await mcp_client._discover_stdio_tools(mock_server)
        
        assert len(tools) == 1
        assert tools[0].name == "test_tool"
        assert tools[0].server_id == "test_server"
    
    @pytest.mark.asyncio
    async def test_execute_tool_success(self, mcp_client):
        """Test successful tool execution."""
        # Setup mock tool and server
        tool = MCPTool(
            name="test_tool",
            description="Test tool",
            parameters={},
            server_id="test_server"
        )
        
        server = MCPServer(
            id="test_server",
            name="Test Server",
            url="stdio://test.py"
        )
        
        mock_process = MagicMock()
        mock_process.poll.return_value = None  # Process is running
        mock_process.stdout.readline.return_value = json.dumps({
            "result": "Tool executed successfully"
        }) + "\n"
        server.process = mock_process
        
        mcp_client.tools["test_tool"] = tool
        mcp_client.servers["test_server"] = server
        
        result = await mcp_client.execute_tool("test_tool", {"param": "value"})
        
        assert result["success"] is True
        assert result["result"] == "Tool executed successfully"
    
    @pytest.mark.asyncio
    async def test_execute_tool_retry_on_failure(self, mcp_client):
        """Test tool execution retry mechanism."""
        tool = MCPTool(
            name="test_tool",
            description="Test tool",
            parameters={},
            server_id="test_server"
        )
        
        server = MCPServer(
            id="test_server",
            name="Test Server",
            url="stdio://test.py"
        )
        
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        
        # First call fails, second succeeds
        responses = [
            json.dumps({"error": "Temporary failure"}) + "\n",
            json.dumps({"result": "Success after retry"}) + "\n"
        ]
        mock_process.stdout.readline.side_effect = responses
        server.process = mock_process
        
        mcp_client.tools["test_tool"] = tool
        mcp_client.servers["test_server"] = server
        
        with patch('asyncio.sleep', return_value=None):  # Speed up test
            result = await mcp_client.execute_tool("test_tool", {"param": "value"}, retry_count=1)
        
        assert result["success"] is True
        assert result["attempts"] == 2


class TestOrchestrator:
    """Test suite for Smart Data Scout Orchestrator."""
    
    @pytest.fixture
    def mock_llm(self):
        """Create mock LLM backend."""
        mock_llm = AsyncMock()
        mock_llm.generate_response.return_value = "Test response"
        return mock_llm
    
    @pytest.fixture
    def orchestrator(self, mock_llm):
        """Create orchestrator instance for testing."""
        return SmartDataScoutOrchestrator(llm=mock_llm)
    
    @pytest.mark.asyncio
    async def test_initialization(self, orchestrator):
        """Test orchestrator initialization."""
        with patch.object(orchestrator.mcp_client, 'add_server', return_value=True), \
             patch.object(orchestrator.mcp_client, 'get_available_tools', return_value=[{"name": "test_tool"}]):
            
            result = await orchestrator.initialize()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_create_execution_plan(self, orchestrator):
        """Test execution plan creation."""
        with patch.object(orchestrator.mcp_client, 'get_available_tools', return_value=[]):
            orchestrator.llm.generate_response.return_value = '''
            [
                {
                    "tool_name": "search_web",
                    "arguments": {"query": "test query"},
                    "description": "Search for information"
                }
            ]
            '''
            
            plan = await orchestrator._create_execution_plan("Find information about AI")
            
            assert len(plan) == 1
            assert plan[0]["tool_name"] == "search_web"
    
    @pytest.mark.asyncio
    async def test_execute_workflow_blocking(self, orchestrator):
        """Test blocking workflow execution."""
        with patch.object(orchestrator, '_create_execution_plan', return_value=[
            {"tool_name": "test_tool", "arguments": {"query": "test"}}
        ]), \
        patch.object(orchestrator, '_execute_step') as mock_execute, \
        patch.object(orchestrator, '_synthesize_results', return_value="Test results"):
            
            mock_execute.return_value = None
            
            workflow = await orchestrator._execute_workflow_blocking(
                orchestrator.WorkflowExecution(goal="Test goal")
            )
            
            assert workflow.status == ExecutionStatus.COMPLETED
            assert workflow.final_result == "Test results"
    
    @pytest.mark.asyncio
    async def test_workflow_error_handling(self, orchestrator):
        """Test workflow error handling."""
        with patch.object(orchestrator, '_create_execution_plan', side_effect=Exception("Test error")):
            
            workflow = await orchestrator._execute_workflow_blocking(
                orchestrator.WorkflowExecution(goal="Test goal")
            )
            
            assert workflow.status == ExecutionStatus.FAILED
            assert "Test error" in workflow.error


class TestLLMBackends:
    """Test suite for LLM backend implementations."""
    
    @pytest.mark.asyncio
    async def test_groq_backend_response(self):
        """Test GroqCloud backend response generation."""
        with patch('smart_data_scout.core.llm_backend.AsyncGroq') as mock_groq_class:
            mock_client = AsyncMock()
            mock_groq_class.return_value = mock_client
            
            # Mock response
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = "Test response"
            mock_client.chat.completions.create.return_value = mock_response
            
            with patch('smart_data_scout.core.llm_backend.config') as mock_config:
                mock_config.groq_api_key = "test_key"
                mock_config.groq_model = "test_model"
                
                backend = GroqBackend()
                result = await backend.generate_response([{"role": "user", "content": "test"}])
                
                assert result == "Test response"
    
    @pytest.mark.asyncio
    async def test_ollama_health_check(self):
        """Test Ollama backend health check."""
        with patch('smart_data_scout.core.llm_backend.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_client.get.return_value = mock_response
            
            with patch('smart_data_scout.core.llm_backend.config') as mock_config:
                mock_config.ollama_base_url = "http://localhost:11434"
                mock_config.ollama_model = "test_model"
                
                backend = OllamaBackend()
                
                # Should not raise exception
                await backend._check_ollama_health()


@pytest.mark.integration
class TestIntegration:
    """Integration tests for the complete system."""
    
    @pytest.mark.asyncio
    async def test_full_workflow_simulation(self):
        """Test complete workflow from goal to result."""
        # This would be a more comprehensive test
        # that exercises the full system integration
        pass


# Fixtures and utilities
@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
