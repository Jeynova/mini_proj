"""
Main orchestration engine for Smart Data Scout.

Coordinates LLM planning, tool execution, and workflow management with
comprehensive error handling, logging, and streaming support.
"""

import asyncio
import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Union

from .llm_backend import LLMBackend, llm_backend
from .mcp_client import MCPClient
from config.settings import config

logger = logging.getLogger(__name__)


class ExecutionStatus(Enum):
    """Execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionStep:
    """Represents a single execution step in the workflow."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str = ""
    arguments: Dict[str, Any] = field(default_factory=dict)
    result: Optional[Dict[str, Any]] = None
    status: ExecutionStatus = ExecutionStatus.PENDING
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    error: Optional[str] = None
    retry_count: int = 0
    
    @property
    def duration(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None


@dataclass
class WorkflowExecution:
    """Represents a complete workflow execution."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    goal: str = ""
    steps: List[ExecutionStep] = field(default_factory=list)
    status: ExecutionStatus = ExecutionStatus.PENDING
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    final_result: Optional[str] = None
    error: Optional[str] = None
    
    @property
    def duration(self) -> Optional[float]:
        """Get total execution duration in seconds."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None


class SmartDataScoutOrchestrator:
    """
    Main orchestration engine for Smart Data Scout.
    
    Coordinates between LLM planning, MCP tool execution, and result synthesis
    with comprehensive monitoring and error handling.
    """
    
    def __init__(self, llm: Optional[LLMBackend] = None):
        """
        Initialize the orchestrator.
        
        Args:
            llm: LLM backend instance (uses global instance if not provided)
        """
        self.llm = llm or llm_backend
        self.mcp_client = MCPClient()
        self.active_executions: Dict[str, WorkflowExecution] = {}
        
        logger.info("Initialized Smart Data Scout Orchestrator")
    
    async def initialize(self) -> bool:
        """
        Initialize the orchestrator by setting up MCP servers.
        
        Returns:
            bool: True if initialization was successful
        """
        try:
            logger.info("Initializing MCP servers...")
            
            # Part 2 Enhancement: Add our sophisticated Data Intelligence Server
            success = await self.mcp_client.add_stdio_server(
                server_id="data_intelligence",
                script_path="./src/smart_data_scout/servers/data_intelligence_server.py",
                server_name="Advanced Data Intelligence Server"
            )
            if success:
                logger.info("✓ Data Intelligence Server initialized")
            else:
                logger.warning("Failed to add Data Intelligence server")
            
            # Add external MCP servers for Part 2
            
            # Web Fetch Server
            try:
                success = await self.mcp_client.add_stdio_server(
                    server_id="web_fetch",
                    script_path="./mcp-servers/src/fetch/src/mcp_server_fetch/__main__.py",
                    server_name="Web Fetch Server"
                )
                if success:
                    logger.info("✓ Web Fetch Server initialized")
                else:
                    logger.warning("Failed to add Web Fetch server")
            except Exception as e:
                logger.warning(f"Web Fetch server unavailable: {e}")
            
            # Filesystem Server
            try:
                success = await self.mcp_client.add_stdio_server(
                    server_id="filesystem",
                    script_path="./mcp-servers/src/filesystem/src/mcp_server_filesystem/__main__.py",
                    server_name="Filesystem Server"
                )
                if success:
                    logger.info("✓ Filesystem Server initialized")
                else:
                    logger.warning("Failed to add Filesystem server")
            except Exception as e:
                logger.warning(f"Filesystem server unavailable: {e}")
            
            # Time Server
            try:
                success = await self.mcp_client.add_stdio_server(
                    server_id="time_server",
                    script_path="./mcp-servers/src/time/src/mcp_server_time/__main__.py",
                    server_name="Time Analysis Server"
                )
                if success:
                    logger.info("✓ Time Server initialized")
                else:
                    logger.warning("Failed to add Time server")
            except Exception as e:
                logger.warning(f"Time server unavailable: {e}")
            
            # Git Server 
            try:
                success = await self.mcp_client.add_stdio_server(
                    server_id="git_server",
                    script_path="./mcp-servers/src/git/src/mcp_server_git/__main__.py",
                    server_name="Git Analysis Server"
                )
                if success:
                    logger.info("✓ Git Server initialized")
                else:
                    logger.warning("Failed to add Git server")
            except Exception as e:
                logger.warning(f"Git server unavailable: {e}")
            
            # Memory Server
            try:
                success = await self.mcp_client.add_stdio_server(
                    server_id="memory",
                    script_path="./mcp-servers/src/memory/src/mcp_server_memory/__main__.py",
                    server_name="Memory Management Server"
                )
                if success:
                    logger.info("✓ Memory Server initialized")
                else:
                    logger.warning("Failed to add Memory server")
            except Exception as e:
                logger.warning(f"Memory server unavailable: {e}")
            
            # Legacy server configurations (fallback)
            # Add web search server (e.g., brave-search)
            if hasattr(config, 'web_search_server_url') and config.web_search_server_url:
                success = await self.mcp_client.add_server(
                    server_id="web_search",
                    server_name="Web Search Server",
                    server_url=config.web_search_server_url,
                    api_key=getattr(config, 'web_search_api_key', None)
                )
                if not success:
                    logger.warning("Failed to add web search server")
            
            # Add insights server (stdio fallback)
            success = await self.mcp_client.add_stdio_server(
                server_id="insights",
                script_path="./src/smart_data_scout/servers/insights_server.py",
                server_name="Basic Insights Server"
            )
            if success:
                logger.info("✓ Basic Insights Server initialized as fallback")
            
            available_tools = self.mcp_client.get_available_tools()
            logger.info(f"Initialized with {len(available_tools)} available tools")
            
            return len(available_tools) > 0
            
        except Exception as e:
            logger.error(f"Orchestrator initialization failed: {e}")
            return False
    
    async def execute_workflow(
        self,
        goal: str,
        stream_updates: bool = True
    ) -> Union[WorkflowExecution, AsyncIterator[Dict[str, Any]]]:
        """
        Execute a complete workflow based on the user's goal.
        
        Args:
            goal: User's goal or task description
            stream_updates: Whether to stream execution updates
            
        Returns:
            WorkflowExecution or AsyncIterator of updates if streaming
        """
        workflow = WorkflowExecution(
            goal=goal,
            status=ExecutionStatus.RUNNING,
            start_time=time.time()
        )
        
        self.active_executions[workflow.id] = workflow
        
        if stream_updates:
            return self._execute_workflow_streaming(workflow)
        else:
            return await self._execute_workflow_blocking(workflow)
    
    async def _execute_workflow_streaming(
        self,
        workflow: WorkflowExecution
    ) -> AsyncIterator[Dict[str, Any]]:
        """Execute workflow with streaming updates."""
        try:
            yield {
                "type": "workflow_started",
                "workflow_id": workflow.id,
                "goal": workflow.goal,
                "timestamp": time.time()
            }
            
            # Generate initial plan
            yield {
                "type": "planning_started",
                "timestamp": time.time()
            }
            
            plan = await self._create_execution_plan(workflow.goal)
            
            yield {
                "type": "planning_completed",
                "plan": plan,
                "timestamp": time.time()
            }
            
            # Execute each step
            context = []
            for step_num, step_info in enumerate(plan, 1):
                step = ExecutionStep(
                    tool_name=step_info["tool_name"],
                    arguments=step_info["arguments"]
                )
                workflow.steps.append(step)
                
                yield {
                    "type": "step_started",
                    "step_number": step_num,
                    "step_id": step.id,
                    "tool_name": step.tool_name,
                    "arguments": step.arguments,
                    "timestamp": time.time()
                }
                
                # Execute step with streaming
                async for update in self._execute_step_streaming(step, context):
                    yield update
                
                # Update context for next steps
                if step.result and step.result.get("success"):
                    context.append({
                        "step": step_num,
                        "tool": step.tool_name,
                        "result": step.result.get("result")
                    })
            
            # Generate final insights
            yield {
                "type": "synthesis_started",
                "timestamp": time.time()
            }
            
            final_result = await self._synthesize_results(workflow.goal, context)
            workflow.final_result = final_result
            workflow.status = ExecutionStatus.COMPLETED
            workflow.end_time = time.time()
            
            yield {
                "type": "workflow_completed",
                "workflow_id": workflow.id,
                "final_result": final_result,
                "duration": workflow.duration,
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            workflow.status = ExecutionStatus.FAILED
            workflow.error = str(e)
            workflow.end_time = time.time()
            
            yield {
                "type": "workflow_failed",
                "workflow_id": workflow.id,
                "error": str(e),
                "timestamp": time.time()
            }
    
    async def _execute_workflow_blocking(
        self,
        workflow: WorkflowExecution
    ) -> WorkflowExecution:
        """Execute workflow and return final result."""
        try:
            # Generate plan
            plan = await self._create_execution_plan(workflow.goal)
            
            # Execute steps
            context = []
            for step_info in plan:
                step = ExecutionStep(
                    tool_name=step_info["tool_name"],
                    arguments=step_info["arguments"]
                )
                workflow.steps.append(step)
                
                await self._execute_step(step, context)
                
                if step.result and step.result.get("success"):
                    context.append({
                        "tool": step.tool_name,
                        "result": step.result.get("result")
                    })
            
            # Synthesize results
            workflow.final_result = await self._synthesize_results(workflow.goal, context)
            workflow.status = ExecutionStatus.COMPLETED
            workflow.end_time = time.time()
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            workflow.status = ExecutionStatus.FAILED
            workflow.error = str(e)
            workflow.end_time = time.time()
        
        return workflow
    
    async def _create_execution_plan(self, goal: str) -> List[Dict[str, Any]]:
        """
        Create an execution plan based on the user's goal.
        
        Args:
            goal: User's goal or task description
            
        Returns:
            List of execution steps with tool names and arguments
        """
        try:
            available_tools = self.mcp_client.get_available_tools()
            
            system_prompt = f"""You are an expert AI assistant that creates execution plans for data discovery and analysis tasks.

Available tools:
{json.dumps(available_tools, indent=2)}

Create a step-by-step execution plan for the following goal: "{goal}"

Respond with a JSON array of steps, where each step has:
- "tool_name": the exact tool name to use
- "arguments": a dictionary of arguments for the tool
- "description": a brief description of what this step accomplishes

Plan should be logical, efficient, and achieve the stated goal.
Only use tools that are available in the list above.
"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Create an execution plan for: {goal}"}
            ]
            
            response = await self.llm.generate_response(messages, temperature=0.1)
            
            # Parse the response to extract the plan
            try:
                import re
                json_match = re.search(r'\[.*\]', response, re.DOTALL)
                if json_match:
                    plan = json.loads(json_match.group())
                    logger.info(f"Created execution plan with {len(plan)} steps")
                    return plan
                else:
                    logger.warning("No valid JSON plan found in LLM response")
                    return []
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse execution plan: {e}")
                return []
                
        except Exception as e:
            logger.error(f"Error creating execution plan: {e}")
            return []
    
    async def _execute_step_streaming(
        self,
        step: ExecutionStep,
        context: List[Dict[str, Any]]
    ) -> AsyncIterator[Dict[str, Any]]:
        """Execute a single step with streaming updates."""
        step.status = ExecutionStatus.RUNNING
        step.start_time = time.time()
        
        try:
            # Execute the tool
            result = await self.mcp_client.execute_tool(
                tool_name=step.tool_name,
                arguments=step.arguments
            )
            
            step.result = result
            step.status = ExecutionStatus.COMPLETED if result.get("success") else ExecutionStatus.FAILED
            step.end_time = time.time()
            
            if not result.get("success"):
                step.error = result.get("error")
            
            yield {
                "type": "step_completed",
                "step_id": step.id,
                "success": result.get("success", False),
                "result": result.get("result") if result.get("success") else None,
                "error": result.get("error") if not result.get("success") else None,
                "duration": step.duration,
                "timestamp": time.time()
            }
            
        except Exception as e:
            step.status = ExecutionStatus.FAILED
            step.error = str(e)
            step.end_time = time.time()
            
            logger.error(f"Step execution failed: {e}")
            
            yield {
                "type": "step_failed",
                "step_id": step.id,
                "error": str(e),
                "timestamp": time.time()
            }
    
    async def _execute_step(
        self,
        step: ExecutionStep,
        context: List[Dict[str, Any]]
    ) -> None:
        """Execute a single step without streaming."""
        step.status = ExecutionStatus.RUNNING
        step.start_time = time.time()
        
        try:
            result = await self.mcp_client.execute_tool(
                tool_name=step.tool_name,
                arguments=step.arguments
            )
            
            step.result = result
            step.status = ExecutionStatus.COMPLETED if result.get("success") else ExecutionStatus.FAILED
            step.end_time = time.time()
            
            if not result.get("success"):
                step.error = result.get("error")
                
        except Exception as e:
            step.status = ExecutionStatus.FAILED
            step.error = str(e)
            step.end_time = time.time()
            logger.error(f"Step execution failed: {e}")
    
    async def _synthesize_results(
        self,
        goal: str,
        context: List[Dict[str, Any]]
    ) -> str:
        """
        Synthesize final results from all execution steps.
        
        Args:
            goal: Original user goal
            context: List of execution results
            
        Returns:
            Synthesized final result as a string
        """
        try:
            system_prompt = """You are an expert data analyst who synthesizes insights from multiple data sources.
Create a comprehensive, well-structured summary that directly addresses the user's goal.
Include key findings, insights, and actionable recommendations."""
            
            context_summary = json.dumps(context, indent=2)
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"""
Original Goal: {goal}

Execution Results:
{context_summary}

Please synthesize these results into a comprehensive summary that addresses the original goal.
"""}
            ]
            
            response = await self.llm.generate_response(
                messages,
                temperature=0.2,
                max_tokens=2000
            )
            
            logger.info("Successfully synthesized final results")
            return response
            
        except Exception as e:
            logger.error(f"Error synthesizing results: {e}")
            return f"Error synthesizing results: {str(e)}"
    
    def get_execution_status(self, workflow_id: str) -> Optional[WorkflowExecution]:
        """Get the current status of a workflow execution."""
        return self.active_executions.get(workflow_id)
    
    def list_active_executions(self) -> List[WorkflowExecution]:
        """Get list of all active workflow executions."""
        return list(self.active_executions.values())
    
    async def cancel_execution(self, workflow_id: str) -> bool:
        """
        Cancel a running workflow execution.
        
        Args:
            workflow_id: ID of the workflow to cancel
            
        Returns:
            bool: True if cancellation was successful
        """
        workflow = self.active_executions.get(workflow_id)
        if not workflow:
            return False
        
        workflow.status = ExecutionStatus.CANCELLED
        workflow.end_time = time.time()
        
        # Cancel any running steps
        for step in workflow.steps:
            if step.status == ExecutionStatus.RUNNING:
                step.status = ExecutionStatus.CANCELLED
                step.end_time = time.time()
        
        logger.info(f"Cancelled workflow execution: {workflow_id}")
        return True
    
    async def shutdown(self):
        """Shutdown the orchestrator and clean up resources."""
        logger.info("Shutting down orchestrator...")
        
        # Cancel all active executions
        for workflow_id in list(self.active_executions.keys()):
            await self.cancel_execution(workflow_id)
        
        # Shutdown MCP client
        await self.mcp_client.shutdown()
        
        logger.info("Orchestrator shutdown complete")
