# API Documentation - Smart Data Scout

## Overview

Smart Data Scout provides a comprehensive API for integrating MCP servers and orchestrating AI-driven data analysis workflows. This document outlines the core APIs and integration patterns.

## Core Components

### 1. Orchestrator API

The `SmartDataScoutOrchestrator` is the main coordination engine.

#### Initialization

```python
from smart_data_scout import SmartDataScoutOrchestrator

orchestrator = SmartDataScoutOrchestrator()
await orchestrator.initialize()
```

#### Execute Workflow

```python
# Streaming execution
async for update in orchestrator.execute_workflow(
    goal="Analyze renewable energy market trends",
    stream_updates=True
):
    print(f"Update: {update}")

# Blocking execution
workflow = await orchestrator.execute_workflow(
    goal="Find competitor pricing data",
    stream_updates=False
)
print(f"Result: {workflow.final_result}")
```

#### Workflow Management

```python
# Get execution status
status = orchestrator.get_execution_status(workflow_id)

# List active executions
active = orchestrator.list_active_executions()

# Cancel execution
await orchestrator.cancel_execution(workflow_id)
```

### 2. MCP Client API

The `MCPClient` manages connections to multiple MCP servers.

#### Server Management

```python
from smart_data_scout.core.mcp_client import MCPClient

client = MCPClient()

# Add server
success = await client.add_server(
    server_id="web_search",
    server_name="Web Search Server",
    server_url="stdio://path/to/server.py",
    api_key="optional_api_key"
)

# Execute tool
result = await client.execute_tool(
    tool_name="search_web",
    arguments={"query": "AI market trends", "limit": 10}
)

# Get available tools
tools = client.get_available_tools()
```

#### Tool Discovery

```python
# Discover tools from all servers
tools = client.get_available_tools()

for tool in tools:
    print(f"Tool: {tool['function']['name']}")
    print(f"Description: {tool['function']['description']}")
    print(f"Server: {tool['server']}")
```

### 3. LLM Backend API

Unified interface for different LLM providers.

#### Backend Creation

```python
from smart_data_scout.core.llm_backend import create_llm_backend

# Uses configuration to determine backend
llm = create_llm_backend()

# Generate response
response = await llm.generate_response([
    {"role": "system", "content": "You are a data analyst"},
    {"role": "user", "content": "Analyze this data..."}
])

# Generate tool calls
tools = [{"type": "function", "function": {"name": "analyze", ...}}]
tool_calls = await llm.generate_tool_calls(messages, tools)
```

## Data Models

### WorkflowExecution

```python
@dataclass
class WorkflowExecution:
    id: str
    goal: str
    steps: List[ExecutionStep]
    status: ExecutionStatus
    start_time: Optional[float]
    end_time: Optional[float]
    final_result: Optional[str]
    error: Optional[str]
```

### ExecutionStep

```python
@dataclass
class ExecutionStep:
    id: str
    tool_name: str
    arguments: Dict[str, Any]
    result: Optional[Dict[str, Any]]
    status: ExecutionStatus
    start_time: Optional[float]
    end_time: Optional[float]
    error: Optional[str]
    retry_count: int
```

### MCPTool

```python
@dataclass
class MCPTool:
    name: str
    description: str
    parameters: Dict[str, Any]
    server_id: str
```

## Configuration API

### Settings Management

```python
from config.settings import config

# Access configuration
print(f"LLM Backend: {config.llm_backend}")
print(f"Max Retries: {config.max_retries}")
print(f"Log Level: {config.log_level}")

# Validate configuration
try:
    validated_config = AppConfig()
except ValidationError as e:
    print(f"Configuration error: {e}")
```

## Streaming API

### Workflow Updates

Stream types and their data structures:

#### workflow_started
```json
{
    "type": "workflow_started",
    "workflow_id": "workflow_123",
    "goal": "User's goal",
    "timestamp": 1640995200.0
}
```

#### planning_completed
```json
{
    "type": "planning_completed",
    "plan": [
        {
            "tool_name": "search_web",
            "arguments": {"query": "..."},
            "description": "Search for information"
        }
    ],
    "timestamp": 1640995210.0
}
```

#### step_completed
```json
{
    "type": "step_completed",
    "step_id": "step_123",
    "success": true,
    "result": "Tool execution result",
    "duration": 2.5,
    "timestamp": 1640995220.0
}
```

#### workflow_completed
```json
{
    "type": "workflow_completed",
    "workflow_id": "workflow_123",
    "final_result": "Synthesized insights",
    "duration": 45.2,
    "timestamp": 1640995300.0
}
```

## Error Handling

### Standard Error Response

```python
{
    "success": False,
    "error": "Error description",
    "error_code": "ERROR_CODE",
    "timestamp": "2024-01-01T12:00:00",
    "details": {
        "additional": "context"
    }
}
```

### Exception Types

- `ConfigurationError`: Invalid configuration
- `MCPServerError`: MCP server connection issues
- `LLMBackendError`: LLM API failures
- `WorkflowExecutionError`: Workflow execution failures

## Utility Functions

### Logging

```python
from smart_data_scout.utils import StructuredLogger

logger = StructuredLogger(__name__)
logger.info("Operation completed", duration=2.5, success=True)
```

### Retry Decorator

```python
from smart_data_scout.utils import retry_async

@retry_async(max_retries=3, delay=1.0)
async def unreliable_operation():
    # Your code here
    pass
```

### Performance Timing

```python
from smart_data_scout.utils import PerformanceTimer

async def some_operation():
    with PerformanceTimer("operation_name") as timer:
        # Your operation
        pass
    
    print(f"Duration: {timer.duration}s")
```

## Integration Examples

### Custom MCP Server

```python
from mcp.server import Server
from mcp.types import TextContent

server = Server("custom-server")

@server.tool("custom_analysis")
async def custom_analysis(data: str) -> List[TextContent]:
    # Your custom analysis logic
    result = analyze_data(data)
    return [TextContent(type="text", text=result)]

# Run server
await server.run()
```

### Custom LLM Backend

```python
from smart_data_scout.core.llm_backend import LLMBackend

class CustomLLMBackend(LLMBackend):
    async def generate_response(self, messages, **kwargs):
        # Your custom LLM integration
        pass
    
    async def generate_tool_calls(self, messages, tools, **kwargs):
        # Your custom tool calling logic
        pass

# Register backend
orchestrator = SmartDataScoutOrchestrator(llm=CustomLLMBackend())
```

### Workflow Customization

```python
class CustomOrchestrator(SmartDataScoutOrchestrator):
    async def _create_execution_plan(self, goal):
        # Custom planning logic
        return custom_plan
    
    async def _synthesize_results(self, goal, context):
        # Custom result synthesis
        return custom_insights
```

## Testing API

### Mocking Components

```python
from unittest.mock import AsyncMock
import pytest

@pytest.fixture
def mock_llm():
    mock = AsyncMock()
    mock.generate_response.return_value = "Test response"
    return mock

@pytest.mark.asyncio
async def test_orchestrator(mock_llm):
    orchestrator = SmartDataScoutOrchestrator(llm=mock_llm)
    # Your tests here
```

### Test Utilities

```python
from smart_data_scout.utils import create_success_response, create_error_response

# Create test responses
success = create_success_response("test_result")
error = create_error_response("test_error", "TEST_ERROR")
```

## Performance Considerations

### Concurrency Control

```python
# Configure concurrent request limits
config.max_concurrent_requests = 3

# Use rate limiting
from smart_data_scout.utils import RateLimiter

rate_limiter = RateLimiter(max_calls=10, time_window=60)
if await rate_limiter.acquire():
    # Make API call
    pass
```

### Memory Management

```python
# Configure response limits
config.max_response_length = 8000

# Monitor memory usage
import psutil
memory_usage = psutil.Process().memory_info().rss
```

## Deployment API

### Health Checks

```python
# Check system health
health_status = await orchestrator.health_check()

# Component status
{
    "status": "healthy",
    "components": {
        "mcp_client": "connected",
        "llm_backend": "available",
        "servers": {
            "web_search": "active",
            "file_server": "active"
        }
    }
}
```

### Metrics Collection

```python
# Performance metrics
metrics = {
    "total_workflows": 150,
    "successful_workflows": 142,
    "average_duration": 35.5,
    "active_executions": 3
}
```

This API documentation provides comprehensive coverage of the Smart Data Scout system, enabling developers to effectively integrate and extend the platform.
