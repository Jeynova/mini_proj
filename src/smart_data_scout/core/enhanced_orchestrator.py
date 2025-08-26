"""
Enhanced Multi-Server MCP Orchestrator for Part 2

Advanced orchestration engine that coordinates multiple MCP servers,
provides intelligent planning, and handles complex multi-step workflows
with error recovery and adaptive execution.
"""

import asyncio
import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Tuple, Union

from src.smart_data_scout.core.mcp_client import MCPClient
from src.smart_data_scout.core.llm_backend import LLMBackend
from config.settings import config


class TaskStatus(Enum):
    """Enhanced task execution status."""
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    RETRY = "retry"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class EnhancedTask:
    """Enhanced task definition with dependencies and retry logic."""
    id: str
    name: str
    tool_name: str
    server_name: str
    arguments: Dict[str, Any]
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    dependencies: List[str] = field(default_factory=list)
    max_retries: int = 3
    retry_count: int = 0
    timeout_seconds: int = 300
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionPlan:
    """Enhanced execution plan with dependency graph."""
    id: str
    description: str
    tasks: List[EnhancedTask]
    execution_order: List[str]
    estimated_duration: float
    created_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class EnhancedOrchestrator:
    """
    Enhanced orchestrator for multi-server MCP coordination.
    
    Features:
    - Multi-server coordination
    - Intelligent task planning with dependencies
    - Adaptive execution with error recovery
    - Real-time monitoring and logging
    - Context-aware decision making
    - Advanced caching and optimization
    """
    
    def __init__(self, config_override: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.session_id = str(uuid.uuid4())
        self.config = config_override or config
        
        # Core components
        self.mcp_client = MCPClient(session_id=self.session_id)
        self.llm_backend = LLMBackend(config=self.config)
        
        # Enhanced state management
        self.active_tasks: Dict[str, EnhancedTask] = {}
        self.completed_tasks: Dict[str, EnhancedTask] = {}
        self.execution_history: List[Dict[str, Any]] = []
        self.server_capabilities: Dict[str, Dict[str, Any]] = {}
        self.context_cache: Dict[str, Any] = {}
        
        # Performance tracking
        self.performance_metrics: Dict[str, Any] = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_execution_time": 0,
            "average_task_time": 0,
            "server_response_times": {},
            "tool_usage_stats": {}
        }
        
        self.logger.info(f"Enhanced Orchestrator initialized with session {self.session_id}")

    async def initialize(self) -> Dict[str, Any]:
        """Initialize the orchestrator with multiple MCP servers."""
        try:
            self.logger.info("Initializing enhanced multi-server orchestration...")
            
            # Server configurations for Part 2
            server_configs = [
                {
                    "name": "data_intelligence",
                    "type": "stdio",
                    "command": ["python", "./src/smart_data_scout/servers/data_intelligence_server.py"],
                    "description": "Advanced data intelligence and processing"
                },
                {
                    "name": "insights",
                    "type": "stdio", 
                    "command": ["python", "./src/smart_data_scout/servers/insights_server.py"],
                    "description": "Data analysis and insights generation"
                },
                {
                    "name": "web_search",
                    "type": "stdio",
                    "command": ["python", "./mcp-servers/src/brave-search/src/brave_search/server.py"],
                    "description": "Web search and content discovery"
                },
                {
                    "name": "filesystem",
                    "type": "stdio",
                    "command": ["python", "./mcp-servers/src/filesystem/src/mcp_server_filesystem/server.py"],
                    "description": "File system operations"
                },
                {
                    "name": "fetch",
                    "type": "stdio",
                    "command": ["python", "./mcp-servers/src/fetch/src/mcp_server_fetch/server.py"],
                    "description": "HTTP fetch and web content retrieval"
                }
            ]
            
            # Initialize servers with error handling
            initialization_results = {}
            for server_config in server_configs:
                try:
                    if server_config["type"] == "stdio":
                        result = await self.mcp_client.add_stdio_server(
                            server_config["name"],
                            server_config["command"]
                        )
                        initialization_results[server_config["name"]] = {
                            "status": "success" if result else "failed",
                            "description": server_config["description"],
                            "tools": list(self.mcp_client.get_available_tools().keys()) if result else []
                        }
                        
                        if result:
                            # Store server capabilities
                            self.server_capabilities[server_config["name"]] = {
                                "description": server_config["description"],
                                "tools": self.mcp_client.servers[server_config["name"]].available_tools.copy(),
                                "performance": {"avg_response_time": 0, "success_rate": 1.0}
                            }
                            
                except Exception as e:
                    self.logger.error(f"Failed to initialize {server_config['name']}: {e}")
                    initialization_results[server_config["name"]] = {
                        "status": "failed",
                        "error": str(e)
                    }
            
            # Log initialization summary
            total_tools = len(self.mcp_client.get_available_tools())
            successful_servers = sum(1 for r in initialization_results.values() 
                                   if r.get("status") == "success")
            
            self.logger.info(f"Initialized {successful_servers}/{len(server_configs)} servers with {total_tools} total tools")
            
            return {
                "session_id": self.session_id,
                "servers": initialization_results,
                "total_tools": total_tools,
                "available_tools": self.mcp_client.get_available_tools(),
                "server_capabilities": self.server_capabilities
            }
            
        except Exception as e:
            self.logger.error(f"Orchestrator initialization failed: {e}")
            raise

    async def create_execution_plan(
        self, 
        objective: str, 
        constraints: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionPlan:
        """
        Create an intelligent execution plan with dependency resolution.
        
        Uses LLM reasoning to analyze the objective and create an optimal
        execution plan with proper task ordering and dependency management.
        """
        try:
            self.logger.info(f"Creating execution plan for: {objective}")
            
            # Prepare planning context
            planning_context = {
                "objective": objective,
                "constraints": constraints or {},
                "context": context or {},
                "available_tools": self.mcp_client.get_available_tools(),
                "server_capabilities": self.server_capabilities,
                "performance_metrics": self.performance_metrics,
                "previous_executions": self.execution_history[-5:]  # Last 5 for context
            }
            
            # Enhanced planning prompt
            planning_prompt = f"""
            You are an expert task orchestrator for a multi-server MCP system. Create a detailed execution plan for this objective:

            OBJECTIVE: {objective}

            AVAILABLE RESOURCES:
            {json.dumps(planning_context, indent=2)}

            Create a comprehensive execution plan that:
            1. Breaks down the objective into specific, actionable tasks
            2. Identifies the optimal tools and servers for each task
            3. Establishes proper task dependencies and execution order
            4. Considers error handling and fallback strategies
            5. Estimates execution time and resource requirements
            6. Provides clear success criteria

            CONSTRAINTS TO CONSIDER:
            - Server performance and reliability
            - Task interdependencies
            - Resource optimization
            - Error recovery strategies
            - Time and computational limits

            Respond with a JSON object containing:
            {{
                "plan_description": "Overall plan description",
                "tasks": [
                    {{
                        "id": "unique_task_id",
                        "name": "human readable task name",
                        "tool_name": "exact tool name",
                        "server_name": "server name",
                        "arguments": {{"key": "value"}},
                        "dependencies": ["task_id_1", "task_id_2"],
                        "priority": "HIGH|NORMAL|LOW",
                        "estimated_duration": 30,
                        "timeout_seconds": 300,
                        "context": {{"additional": "context"}},
                        "success_criteria": "What defines success",
                        "fallback_strategy": "What to do if this fails"
                    }}
                ],
                "execution_order": ["task_1", "task_2", "task_3"],
                "estimated_total_duration": 120,
                "risk_assessment": "Assessment of potential risks",
                "success_probability": 0.85
            }}
            """
            
            # Get plan from LLM
            response = await self.llm_backend.generate_completion(
                messages=[{"role": "user", "content": planning_prompt}],
                temperature=0.3,  # Lower temperature for more consistent planning
                max_tokens=4000
            )
            
            # Parse the plan
            try:
                plan_data = json.loads(response)
            except json.JSONDecodeError:
                # Fallback: extract JSON from response if LLM added extra text
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    plan_data = json.loads(json_match.group())
                else:
                    raise ValueError("Could not parse execution plan from LLM response")
            
            # Create tasks with enhanced properties
            tasks = []
            for task_data in plan_data.get("tasks", []):
                # Map priority string to enum
                priority_map = {
                    "LOW": TaskPriority.LOW,
                    "NORMAL": TaskPriority.NORMAL,
                    "HIGH": TaskPriority.HIGH,
                    "CRITICAL": TaskPriority.CRITICAL
                }
                
                task = EnhancedTask(
                    id=task_data["id"],
                    name=task_data["name"],
                    tool_name=task_data["tool_name"],
                    server_name=task_data["server_name"],
                    arguments=task_data.get("arguments", {}),
                    dependencies=task_data.get("dependencies", []),
                    priority=priority_map.get(task_data.get("priority", "NORMAL"), TaskPriority.NORMAL),
                    timeout_seconds=task_data.get("timeout_seconds", 300),
                    context=task_data.get("context", {})
                )
                
                # Add success criteria and fallback strategy to context
                task.context.update({
                    "success_criteria": task_data.get("success_criteria"),
                    "fallback_strategy": task_data.get("fallback_strategy"),
                    "estimated_duration": task_data.get("estimated_duration", 60)
                })
                
                tasks.append(task)
            
            # Create execution plan
            plan = ExecutionPlan(
                id=str(uuid.uuid4()),
                description=plan_data.get("plan_description", f"Execution plan for: {objective}"),
                tasks=tasks,
                execution_order=plan_data.get("execution_order", [task.id for task in tasks]),
                estimated_duration=plan_data.get("estimated_total_duration", 300),
                metadata={
                    "objective": objective,
                    "risk_assessment": plan_data.get("risk_assessment"),
                    "success_probability": plan_data.get("success_probability", 0.7),
                    "constraints": constraints,
                    "context": context
                }
            )
            
            self.logger.info(f"Created execution plan '{plan.id}' with {len(tasks)} tasks")
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to create execution plan: {e}")
            raise

    async def execute_plan(
        self, 
        plan: ExecutionPlan,
        monitor_progress: bool = True
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Execute a plan with intelligent orchestration and real-time monitoring.
        
        Features:
        - Dependency-aware execution
        - Parallel processing where possible
        - Error recovery and retry logic
        - Real-time progress updates
        - Context propagation between tasks
        """
        try:
            execution_id = str(uuid.uuid4())
            start_time = time.time()
            
            self.logger.info(f"Starting execution of plan '{plan.id}' (execution: {execution_id})")
            
            # Initialize execution state
            self.active_tasks.clear()
            completed_task_ids: Set[str] = set()
            failed_task_ids: Set[str] = set()
            execution_context: Dict[str, Any] = plan.metadata.get("context", {}).copy()
            
            # Add tasks to active queue
            for task in plan.tasks:
                self.active_tasks[task.id] = task
            
            # Yield initial status
            if monitor_progress:
                yield {
                    "type": "execution_started",
                    "execution_id": execution_id,
                    "plan_id": plan.id,
                    "total_tasks": len(plan.tasks),
                    "timestamp": time.time()
                }
            
            # Execute tasks according to dependencies
            while self.active_tasks:
                # Find tasks ready for execution (dependencies satisfied)
                ready_tasks = []
                for task in self.active_tasks.values():
                    if (task.status == TaskStatus.PENDING and 
                        all(dep_id in completed_task_ids for dep_id in task.dependencies)):
                        ready_tasks.append(task)
                
                if not ready_tasks:
                    # Check for circular dependencies or other issues
                    remaining_tasks = [t for t in self.active_tasks.values() if t.status == TaskStatus.PENDING]
                    if remaining_tasks:
                        error_msg = f"No ready tasks found, possible circular dependency. Remaining: {[t.name for t in remaining_tasks]}"
                        self.logger.error(error_msg)
                        if monitor_progress:
                            yield {
                                "type": "execution_error",
                                "execution_id": execution_id,
                                "error": error_msg,
                                "timestamp": time.time()
                            }
                        break
                    else:
                        break  # All tasks completed
                
                # Sort by priority and execute in parallel where possible
                ready_tasks.sort(key=lambda t: t.priority.value, reverse=True)
                
                # Execute ready tasks (limit concurrent execution)
                max_concurrent = min(3, len(ready_tasks))  # Limit to 3 concurrent tasks
                task_batch = ready_tasks[:max_concurrent]
                
                # Execute batch concurrently
                batch_results = await asyncio.gather(
                    *[self._execute_single_task(task, execution_context) for task in task_batch],
                    return_exceptions=True
                )
                
                # Process results
                for task, result in zip(task_batch, batch_results):
                    if isinstance(result, Exception):
                        task.status = TaskStatus.FAILED
                        task.error = str(result)
                        failed_task_ids.add(task.id)
                        self.logger.error(f"Task {task.name} failed: {result}")
                    else:
                        task.status = TaskStatus.COMPLETED
                        task.result = result
                        task.completed_at = time.time()
                        completed_task_ids.add(task.id)
                        
                        # Update execution context with task results
                        execution_context[f"task_{task.id}_result"] = result
                        execution_context[f"task_{task.name}_result"] = result
                        
                        self.logger.info(f"Task {task.name} completed successfully")
                    
                    # Move to completed tasks
                    self.completed_tasks[task.id] = self.active_tasks.pop(task.id)
                    
                    # Yield progress update
                    if monitor_progress:
                        yield {
                            "type": "task_completed" if task.status == TaskStatus.COMPLETED else "task_failed",
                            "execution_id": execution_id,
                            "task_id": task.id,
                            "task_name": task.name,
                            "status": task.status.value,
                            "result": task.result if task.status == TaskStatus.COMPLETED else None,
                            "error": task.error if task.status == TaskStatus.FAILED else None,
                            "completed_tasks": len(completed_task_ids),
                            "total_tasks": len(plan.tasks),
                            "timestamp": time.time()
                        }
                
                # Small delay to prevent tight loops
                await asyncio.sleep(0.1)
            
            # Execution completed
            end_time = time.time()
            execution_duration = end_time - start_time
            
            # Update performance metrics
            self.performance_metrics["total_execution_time"] += execution_duration
            self.performance_metrics["tasks_completed"] += len(completed_task_ids)
            self.performance_metrics["tasks_failed"] += len(failed_task_ids)
            
            # Store execution history
            execution_record = {
                "execution_id": execution_id,
                "plan_id": plan.id,
                "objective": plan.metadata.get("objective"),
                "start_time": start_time,
                "end_time": end_time,
                "duration": execution_duration,
                "tasks_completed": len(completed_task_ids),
                "tasks_failed": len(failed_task_ids),
                "success_rate": len(completed_task_ids) / len(plan.tasks) if plan.tasks else 0
            }
            self.execution_history.append(execution_record)
            
            self.logger.info(f"Execution completed: {len(completed_task_ids)}/{len(plan.tasks)} tasks successful")
            
            # Yield final status
            if monitor_progress:
                yield {
                    "type": "execution_completed",
                    "execution_id": execution_id,
                    "plan_id": plan.id,
                    "duration": execution_duration,
                    "tasks_completed": len(completed_task_ids),
                    "tasks_failed": len(failed_task_ids),
                    "success_rate": len(completed_task_ids) / len(plan.tasks),
                    "final_context": execution_context,
                    "timestamp": time.time()
                }
            
        except Exception as e:
            self.logger.error(f"Execution failed: {e}")
            if monitor_progress:
                yield {
                    "type": "execution_error",
                    "execution_id": execution_id if 'execution_id' in locals() else "unknown",
                    "error": str(e),
                    "timestamp": time.time()
                }
            raise

    async def _execute_single_task(
        self, 
        task: EnhancedTask, 
        execution_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single task with error handling and retry logic."""
        task.status = TaskStatus.EXECUTING
        task.started_at = time.time()
        
        try:
            self.logger.info(f"Executing task: {task.name} using {task.tool_name}")
            
            # Resolve context variables in arguments
            resolved_arguments = self._resolve_context_variables(task.arguments, execution_context)
            
            # Execute the tool
            result = await self.mcp_client.execute_tool(
                tool_name=task.tool_name,
                arguments=resolved_arguments
            )
            
            # Update tool usage stats
            tool_key = f"{task.server_name}.{task.tool_name}"
            if tool_key not in self.performance_metrics["tool_usage_stats"]:
                self.performance_metrics["tool_usage_stats"][tool_key] = {"count": 0, "total_time": 0}
            
            self.performance_metrics["tool_usage_stats"][tool_key]["count"] += 1
            self.performance_metrics["tool_usage_stats"][tool_key]["total_time"] += time.time() - task.started_at
            
            return result
            
        except Exception as e:
            self.logger.error(f"Task execution failed: {e}")
            
            # Implement retry logic
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.RETRY
                
                # Exponential backoff
                retry_delay = min(2 ** task.retry_count, 60)  # Max 60 seconds
                self.logger.info(f"Retrying task {task.name} in {retry_delay} seconds (attempt {task.retry_count}/{task.max_retries})")
                
                await asyncio.sleep(retry_delay)
                return await self._execute_single_task(task, execution_context)
            else:
                task.status = TaskStatus.FAILED
                raise

    def _resolve_context_variables(self, arguments: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Resolve context variables in task arguments."""
        resolved = {}
        
        for key, value in arguments.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                # Extract variable name
                var_name = value[2:-1]
                resolved[key] = context.get(var_name, value)
            else:
                resolved[key] = value
        
        return resolved

    async def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestrator status."""
        return {
            "session_id": self.session_id,
            "active_tasks": len(self.active_tasks),
            "completed_tasks": len(self.completed_tasks),
            "available_servers": len(self.server_capabilities),
            "available_tools": len(self.mcp_client.get_available_tools()),
            "performance_metrics": self.performance_metrics,
            "server_capabilities": self.server_capabilities,
            "execution_history_count": len(self.execution_history)
        }


# Example usage and testing
async def test_enhanced_orchestrator():
    """Test the enhanced orchestrator with a complex workflow."""
    orchestrator = EnhancedOrchestrator()
    
    try:
        # Initialize
        init_result = await orchestrator.initialize()
        print("Initialization result:", json.dumps(init_result, indent=2))
        
        # Create a complex plan
        objective = """
        Research and analyze the current trends in artificial intelligence,
        specifically focusing on large language models and their applications.
        Then create a comprehensive report with visualizations and insights.
        """
        
        plan = await orchestrator.create_execution_plan(objective)
        print(f"Created plan with {len(plan.tasks)} tasks")
        
        # Execute the plan
        async for progress in orchestrator.execute_plan(plan):
            print("Progress:", json.dumps(progress, indent=2))
        
        # Get final status
        status = await orchestrator.get_orchestrator_status()
        print("Final status:", json.dumps(status, indent=2))
        
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_enhanced_orchestrator())
