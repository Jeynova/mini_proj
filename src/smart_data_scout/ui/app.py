"""
Streamlit application for Smart Data Scout.

Professional web interface for interacting with the MCP-based agentic system.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Import core components
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from src.smart_data_scout.core.orchestrator import SmartDataScoutOrchestrator, ExecutionStatus
from config.settings import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Streamlit configuration
st.set_page_config(
    page_title="Smart Data Scout",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f4e79;
        text-align: center;
        margin-bottom: 2rem;
        padding: 1rem 0;
        background: linear-gradient(90deg, #e3f2fd 0%, #f8f9fa 100%);
        border-radius: 10px;
    }
    
    .metric-container {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    
    .status-running {
        color: #ff9800;
        font-weight: bold;
    }
    
    .status-completed {
        color: #4caf50;
        font-weight: bold;
    }
    
    .status-failed {
        color: #f44336;
        font-weight: bold;
    }
    
    .tool-execution {
        background: #f5f5f5;
        padding: 1rem;
        border-left: 4px solid #2196f3;
        margin: 0.5rem 0;
        border-radius: 0 5px 5px 0;
    }
    
    .insight-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)


class SmartDataScoutApp:
    """Main Streamlit application class."""
    
    def __init__(self):
        """Initialize the application."""
        self.initialize_session_state()
        
    def initialize_session_state(self):
        """Initialize Streamlit session state variables."""
        if 'orchestrator' not in st.session_state:
            st.session_state.orchestrator = None
        
        if 'initialized' not in st.session_state:
            st.session_state.initialized = False
        
        if 'current_execution' not in st.session_state:
            st.session_state.current_execution = None
        
        if 'execution_history' not in st.session_state:
            st.session_state.execution_history = []
        
        if 'show_advanced' not in st.session_state:
            st.session_state.show_advanced = False
    
    def render_header(self):
        """Render the application header."""
        st.markdown('<h1 class="main-header">🔍 Smart Data Scout</h1>', unsafe_allow_html=True)
        st.markdown(
            "**Expert AI-powered data discovery and analysis system**  \n"
            "Integrates multiple MCP servers for comprehensive insights generation"
        )
    
    def render_sidebar(self):
        """Render the sidebar with configuration and status."""
        st.sidebar.header("🛠️ Configuration")
        
        # LLM Backend Selection
        backend_options = ["groq", "ollama"]
        selected_backend = st.sidebar.selectbox(
            "LLM Backend",
            options=backend_options,
            index=backend_options.index(config.llm_backend),
            help="Choose between GroqCloud (hosted) or Ollama (local) models"
        )
        
        # Model configuration based on backend
        if selected_backend == "groq":
            st.sidebar.text_input(
                "GroqCloud Model",
                value=config.groq_model,
                help="Groq model to use for analysis"
            )
            
            api_key_status = "✅ Configured" if config.groq_api_key else "❌ Missing"
            st.sidebar.write(f"API Key: {api_key_status}")
            
        else:  # ollama
            st.sidebar.text_input(
                "Ollama Model",
                value=config.ollama_model,
                help="Local Ollama model to use"
            )
            st.sidebar.write(f"Ollama URL: {config.ollama_base_url}")
        
        st.sidebar.divider()
        
        # System Status
        st.sidebar.header("📊 System Status")
        
        if st.session_state.orchestrator and st.session_state.initialized:
            st.sidebar.success("🟢 System Ready")
            
            # Show available tools
            with st.sidebar.expander("Available Tools"):
                if hasattr(st.session_state.orchestrator, 'mcp_client'):
                    tools = st.session_state.orchestrator.mcp_client.get_available_tools()
                    st.write(f"**{len(tools)} tools loaded**")
                    for tool in tools[:5]:  # Show first 5 tools
                        st.write(f"• {tool['function']['name']}")
                    if len(tools) > 5:
                        st.write(f"... and {len(tools) - 5} more")
        else:
            st.sidebar.warning("🟡 System Initializing...")
        
        # Advanced Settings
        if st.sidebar.checkbox("Show Advanced Settings"):
            st.session_state.show_advanced = True
            
            st.sidebar.subheader("Advanced Configuration")
            st.sidebar.slider("Max Retries", 1, 10, config.max_retries)
            st.sidebar.slider("Request Timeout", 5, 120, int(config.request_timeout))
            st.sidebar.checkbox("Enable Streaming", config.enable_streaming)
    
    def render_main_interface(self):
        """Render the main application interface."""
        # Goal Input Section
        st.header("🎯 Define Your Data Discovery Goal")
        
        goal = st.text_area(
            "What would you like to discover or analyze?",
            placeholder="e.g., Find recent trends in renewable energy stocks and provide investment insights",
            height=100,
            help="Describe your data discovery or analysis goal in natural language"
        )
        
        # Example goals
        with st.expander("💡 Example Goals"):
            st.write("""
            **Market Research:**
            - Analyze competitor pricing strategies in the SaaS market
            - Find emerging trends in the cryptocurrency space
            
            **Business Intelligence:**
            - Compare quarterly performance data across different regions
            - Identify growth opportunities in the renewable energy sector
            
            **Technical Analysis:**
            - Research latest developments in artificial intelligence
            - Analyze patent filings in the semiconductor industry
            """)
        
        # Execution Controls
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            start_analysis = st.button(
                "🚀 Start Analysis",
                type="primary",
                disabled=not goal or st.session_state.current_execution is not None
            )
        
        with col2:
            if st.session_state.current_execution:
                if st.button("⏹️ Stop Analysis", type="secondary"):
                    self.stop_current_execution()
        
        with col3:
            if st.button("🗑️ Clear History"):
                st.session_state.execution_history = []
                st.rerun()
        
        # Start analysis if requested
        if start_analysis and goal:
            asyncio.run(self.start_analysis(goal))
        
        # Render current execution status
        if st.session_state.current_execution:
            self.render_execution_status()
        
        # Render execution history
        if st.session_state.execution_history:
            self.render_execution_history()
    
    async def initialize_orchestrator(self):
        """Initialize the orchestrator asynchronously."""
        try:
            if not st.session_state.orchestrator:
                with st.spinner("Initializing Smart Data Scout..."):
                    st.session_state.orchestrator = SmartDataScoutOrchestrator()
                    success = await st.session_state.orchestrator.initialize()
                    
                    if success:
                        st.session_state.initialized = True
                        st.success("✅ System initialized successfully!")
                        logger.info("Orchestrator initialized successfully")
                    else:
                        st.error("❌ Failed to initialize system. Check your configuration.")
                        logger.error("Orchestrator initialization failed")
                        
        except Exception as e:
            st.error(f"❌ Initialization error: {str(e)}")
            logger.error(f"Orchestrator initialization error: {e}")
    
    async def start_analysis(self, goal: str):
        """Start the analysis workflow."""
        try:
            if not st.session_state.orchestrator or not st.session_state.initialized:
                await self.initialize_orchestrator()
                return
            
            # Create execution tracking
            execution_id = f"exec_{int(time.time())}"
            st.session_state.current_execution = {
                "id": execution_id,
                "goal": goal,
                "start_time": time.time(),
                "status": "running",
                "steps": [],
                "final_result": None
            }
            
            # Start the workflow
            workflow = await st.session_state.orchestrator.execute_workflow(
                goal=goal,
                stream_updates=False  # We'll handle updates manually for Streamlit
            )
            
            # Update execution status
            execution = st.session_state.current_execution
            execution["status"] = workflow.status.value
            execution["final_result"] = workflow.final_result
            execution["end_time"] = time.time()
            execution["workflow"] = workflow
            
            # Add to history
            st.session_state.execution_history.insert(0, execution.copy())
            st.session_state.current_execution = None
            
            st.rerun()
            
        except Exception as e:
            st.error(f"❌ Analysis failed: {str(e)}")
            logger.error(f"Analysis execution error: {e}")
            
            if st.session_state.current_execution:
                st.session_state.current_execution["status"] = "failed"
                st.session_state.current_execution["error"] = str(e)
    
    def stop_current_execution(self):
        """Stop the current execution."""
        if st.session_state.current_execution:
            execution = st.session_state.current_execution
            execution["status"] = "cancelled"
            execution["end_time"] = time.time()
            
            # Add to history
            st.session_state.execution_history.insert(0, execution.copy())
            st.session_state.current_execution = None
            
            st.rerun()
    
    def render_execution_status(self):
        """Render the current execution status."""
        execution = st.session_state.current_execution
        
        st.header("⏳ Analysis in Progress")
        
        # Progress indicator
        progress_container = st.container()
        
        with progress_container:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Status",
                    execution["status"].title(),
                    help="Current execution status"
                )
            
            with col2:
                elapsed = time.time() - execution["start_time"]
                st.metric(
                    "Elapsed Time",
                    f"{elapsed:.1f}s",
                    help="Time elapsed since start"
                )
            
            with col3:
                st.metric(
                    "Goal",
                    "🎯 Active",
                    help=execution["goal"]
                )
        
        # Show a spinner for running analysis
        if execution["status"] == "running":
            with st.spinner("Analyzing data and generating insights..."):
                time.sleep(1)  # Simulate work
                st.rerun()
    
    def render_execution_history(self):
        """Render the execution history."""
        st.header("📊 Analysis History")
        
        for i, execution in enumerate(st.session_state.execution_history):
            with st.expander(
                f"Analysis {i+1}: {execution['goal'][:60]}{'...' if len(execution['goal']) > 60 else ''}",
                expanded=i == 0
            ):
                self.render_execution_details(execution)
    
    def render_execution_details(self, execution: Dict):
        """Render details for a specific execution."""
        # Execution metadata
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            status_color = {
                "completed": "🟢",
                "running": "🟡",
                "failed": "🔴",
                "cancelled": "⚫"
            }.get(execution["status"], "⚪")
            
            st.metric("Status", f"{status_color} {execution['status'].title()}")
        
        with col2:
            if "end_time" in execution:
                duration = execution["end_time"] - execution["start_time"]
                st.metric("Duration", f"{duration:.1f}s")
        
        with col3:
            start_time = datetime.fromtimestamp(execution["start_time"])
            st.metric("Started", start_time.strftime("%H:%M:%S"))
        
        with col4:
            if "workflow" in execution and execution["workflow"]:
                step_count = len(execution["workflow"].steps)
                st.metric("Steps", str(step_count))
        
        st.divider()
        
        # Goal
        st.subheader("🎯 Goal")
        st.write(execution["goal"])
        
        # Results
        if execution.get("final_result"):
            st.subheader("💡 Insights")
            st.markdown(
                f'<div class="insight-box">{execution["final_result"]}</div>',
                unsafe_allow_html=True
            )
        
        # Error handling
        if execution.get("error"):
            st.subheader("❌ Error")
            st.error(execution["error"])
        
        # Workflow steps (if available)
        if "workflow" in execution and execution["workflow"] and execution["workflow"].steps:
            self.render_workflow_steps(execution["workflow"])
    
    def render_workflow_steps(self, workflow):
        """Render the workflow execution steps."""
        st.subheader("🔄 Execution Steps")
        
        for i, step in enumerate(workflow.steps, 1):
            status_icon = {
                ExecutionStatus.COMPLETED: "✅",
                ExecutionStatus.RUNNING: "🔄",
                ExecutionStatus.FAILED: "❌",
                ExecutionStatus.CANCELLED: "⏹️",
                ExecutionStatus.PENDING: "⏳"
            }.get(step.status, "❓")
            
            with st.expander(f"Step {i}: {status_icon} {step.tool_name}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Arguments:**")
                    st.json(step.arguments)
                
                with col2:
                    if step.result:
                        st.write("**Result:**")
                        if step.result.get("success"):
                            st.success("Success")
                            if step.result.get("result"):
                                st.write(step.result["result"])
                        else:
                            st.error(f"Failed: {step.result.get('error', 'Unknown error')}")
                
                if step.duration:
                    st.caption(f"Duration: {step.duration:.2f}s")
    
    def run(self):
        """Run the Streamlit application."""
        self.render_header()
        self.render_sidebar()
        self.render_main_interface()
        
        # Initialize orchestrator on first run
        if not st.session_state.initialized and not st.session_state.orchestrator:
            asyncio.run(self.initialize_orchestrator())


def main():
    """Main entry point for the Streamlit application."""
    app = SmartDataScoutApp()
    app.run()


if __name__ == "__main__":
    main()
