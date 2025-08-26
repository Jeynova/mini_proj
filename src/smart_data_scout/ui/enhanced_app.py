"""
Enhanced Streamlit UI for Smart Data Scout - Part 2

Advanced interface supporting multi-server orchestration, sophisticated workflows,
and real-time monitoring of complex data intelligence operations.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
import time

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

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

# Page config
st.set_page_config(
    page_title="Smart Data Scout - Part 2",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5em;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 30px;
    }
    .metric-card {
        background: linear-gradient(45deg, #f0f2f6, #ffffff);
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 10px 0;
    }
    .server-status {
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .status-active { background-color: #d4edda; color: #155724; }
    .status-failed { background-color: #f8d7da; color: #721c24; }
    .status-pending { background-color: #ffeaa7; color: #6c5400; }
    .workflow-step {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #007bff;
        margin: 10px 0;
    }
    .insight-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
    }
    .error-box {
        background: #f8d7da;
        color: #721c24;
        padding: 15px;
        border-radius: 5px;
        border: 1px solid #f5c6cb;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

class EnhancedDataScoutUI:
    """Enhanced UI controller for Part 2 functionality."""
    
    def __init__(self):
        """Initialize the enhanced UI controller."""
        if 'orchestrator' not in st.session_state:
            st.session_state.orchestrator = None
            st.session_state.initialized = False
            st.session_state.server_status = {}
            st.session_state.execution_history = []
            st.session_state.current_execution = None
        
    def render_header(self):
        """Render the enhanced application header."""
        st.markdown('<div class="main-header">🔍 Smart Data Scout v2.0</div>', unsafe_allow_html=True)
        st.markdown("**Advanced MCP Multi-Server Orchestration Platform**")
        
        # Version and capabilities info
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info("**Part 2 Enhanced Features**\n- Multi-server orchestration\n- Advanced data intelligence\n- Real-time workflow monitoring")
        with col2:
            st.info("**Integrated Servers**\n- Data Intelligence Server\n- Web Fetch & Analysis\n- Filesystem Operations")
        with col3:
            st.info("**AI Capabilities**\n- Smart workflow planning\n- Context-aware execution\n- Intelligent result synthesis")
    
    def render_sidebar(self):
        """Render enhanced sidebar with server management."""
        with st.sidebar:
            st.header("🎛️ Control Panel")
            
            # System Status Section
            st.subheader("System Status")
            
            if not st.session_state.initialized:
                if st.button("🚀 Initialize System", type="primary", use_container_width=True):
                    with st.spinner("Initializing multi-server environment..."):
                        success = self.initialize_system()
                        if success:
                            st.success("System initialized successfully!")
                            st.rerun()
                        else:
                            st.error("Initialization failed. Check logs for details.")
            else:
                st.success("✅ System Ready")
                
                # Server Status Display
                st.subheader("Active Servers")
                for server_id, status in st.session_state.server_status.items():
                    status_class = f"status-{status.get('status', 'pending')}"
                    tools_count = status.get('tools_count', 0)
                    st.markdown(
                        f'<div class="server-status {status_class}">'
                        f'<strong>{server_id}</strong><br>'
                        f'Status: {status.get("status", "Unknown")}<br>'
                        f'Tools: {tools_count}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                
                # System Metrics
                st.subheader("System Metrics")
                total_servers = len(st.session_state.server_status)
                active_servers = len([s for s in st.session_state.server_status.values() if s.get('status') == 'active'])
                total_tools = sum(s.get('tools_count', 0) for s in st.session_state.server_status.values())
                
                st.metric("Active Servers", f"{active_servers}/{total_servers}")
                st.metric("Available Tools", total_tools)
                st.metric("Success Rate", f"{(active_servers/total_servers*100):.1f}%" if total_servers > 0 else "0%")
                
                # Quick Actions
                st.subheader("Quick Actions")
                if st.button("🔄 Refresh Servers", use_container_width=True):
                    self.refresh_server_status()
                    st.rerun()
                
                if st.button("📊 View Capabilities", use_container_width=True):
                    self.show_capabilities_modal()
    
    def render_workflow_interface(self):
        """Render the enhanced workflow interface."""
        if not st.session_state.initialized:
            st.warning("Please initialize the system using the sidebar control panel.")
            return
        
        st.header("🧠 Intelligent Workflow Designer")
        
        # Workflow Configuration
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Query Input
            user_query = st.text_area(
                "Describe your research or analysis goal:",
                placeholder="Example: Analyze the competitive landscape for sustainable energy companies, including their recent developments, market positioning, and technical innovations.",
                height=100
            )
            
            # Advanced Options
            with st.expander("🔧 Advanced Workflow Options"):
                workflow_type = st.selectbox(
                    "Workflow Type",
                    [
                        "comprehensive_research",
                        "data_intelligence", 
                        "web_research",
                        "content_analysis",
                        "multi_source_fusion",
                        "temporal_analysis"
                    ],
                    help="Select the type of workflow that best matches your goal"
                )
                
                col1a, col1b = st.columns(2)
                with col1a:
                    confidence_threshold = st.slider("Confidence Threshold", 0.1, 1.0, 0.7, 0.1)
                    max_steps = st.number_input("Max Steps", 1, 20, 10)
                
                with col1b:
                    include_fallbacks = st.checkbox("Enable Fallback Strategies", True)
                    stream_results = st.checkbox("Stream Real-time Updates", True)
        
        with col2:
            # Execution Controls
            st.subheader("Execution")
            
            execute_button = st.button(
                "🚀 Execute Workflow",
                type="primary",
                disabled=not user_query.strip(),
                use_container_width=True
            )
            
            if st.button("📋 Generate Plan Only", use_container_width=True):
                if user_query.strip():
                    self.generate_plan_preview(user_query, workflow_type)
            
            # Current Execution Status
            if st.session_state.current_execution:
                exec_data = st.session_state.current_execution
                st.subheader("Current Execution")
                st.write(f"**Status:** {exec_data.get('status', 'Unknown')}")
                st.write(f"**Progress:** {exec_data.get('progress', 0):.1f}%")
                
                if exec_data.get('status') == 'running':
                    st.button("⏹️ Cancel", use_container_width=True, key="cancel_exec")
        
        # Execute workflow if requested
        if execute_button and user_query.strip():
            self.execute_enhanced_workflow(
                user_query, 
                workflow_type, 
                confidence_threshold,
                max_steps,
                include_fallbacks,
                stream_results
            )
    
    def render_results_section(self):
        """Render enhanced results section with multi-server insights."""
        st.header("📊 Execution Results & Analysis")
        
        # Results tabs
        tab1, tab2, tab3, tab4 = st.tabs(["📈 Current Results", "🔍 Detailed Analysis", "📋 Execution History", "🛠️ Debug Info"])
        
        with tab1:
            self.render_current_results()
        
        with tab2:
            self.render_detailed_analysis()
        
        with tab3:
            self.render_execution_history()
        
        with tab4:
            self.render_debug_information()
    
    def render_current_results(self):
        """Render current execution results."""
        if st.session_state.current_execution:
            exec_data = st.session_state.current_execution
            
            # Execution Summary
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Status", exec_data.get('status', 'Unknown'))
            with col2:
                st.metric("Progress", f"{exec_data.get('progress', 0):.1f}%")
            with col3:
                duration = exec_data.get('duration', 0)
                st.metric("Duration", f"{duration:.1f}s")
            
            # Live Updates
            if exec_data.get('status') == 'running':
                st.info("🔄 Workflow executing... Real-time updates will appear here.")
                
                # Progress bar
                progress = exec_data.get('progress', 0) / 100
                st.progress(progress)
                
                # Latest step info
                if 'current_step' in exec_data:
                    step_info = exec_data['current_step']
                    st.markdown(
                        f'<div class="workflow-step">'
                        f'<strong>Current Step:</strong> {step_info.get("purpose", "Processing...")}<br>'
                        f'<strong>Server:</strong> {step_info.get("server", "Unknown")}<br>'
                        f'<strong>Tool:</strong> {step_info.get("tool", "Unknown")}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
            
            # Final Results
            elif exec_data.get('status') == 'completed' and 'final_result' in exec_data:
                result = exec_data['final_result']
                
                # Executive Summary
                if 'synthesis' in result and 'executive_summary' in result['synthesis']:
                    st.markdown(
                        f'<div class="insight-box">'
                        f'<h3>📋 Executive Summary</h3>'
                        f'{result["synthesis"]["executive_summary"]}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                
                # Key Findings
                if 'synthesis' in result and 'key_findings' in result['synthesis']:
                    st.subheader("🔍 Key Findings")
                    findings = result['synthesis']['key_findings']
                    if isinstance(findings, list):
                        for i, finding in enumerate(findings, 1):
                            st.write(f"{i}. {finding}")
                    else:
                        st.write(findings)
                
                # Confidence and Quality Metrics
                col1, col2 = st.columns(2)
                with col1:
                    confidence = result.get('synthesis', {}).get('confidence_score', 0)
                    st.metric("Confidence Score", f"{confidence:.2f}")
                
                with col2:
                    success_rate = exec_data.get('execution_metadata', {}).get('success_rate', 0)
                    st.metric("Success Rate", f"{success_rate:.1%}")
        
        else:
            st.info("No active execution. Start a workflow to see results here.")
    
    def render_detailed_analysis(self):
        """Render detailed analysis of results."""
        if st.session_state.current_execution and st.session_state.current_execution.get('status') == 'completed':
            exec_data = st.session_state.current_execution
            result = exec_data.get('final_result', {})
            
            # Data Quality Assessment
            if 'synthesis' in result and 'data_quality_assessment' in result['synthesis']:
                st.subheader("📊 Data Quality Assessment")
                quality_data = result['synthesis']['data_quality_assessment']
                
                # Create quality metrics visualization
                if isinstance(quality_data, dict):
                    metrics_df = pd.DataFrame([
                        {"Metric": k, "Score": v} for k, v in quality_data.items() 
                        if isinstance(v, (int, float))
                    ])
                    
                    if not metrics_df.empty:
                        fig = px.bar(metrics_df, x="Metric", y="Score", title="Data Quality Metrics")
                        st.plotly_chart(fig, use_container_width=True)
            
            # Server Contribution Analysis
            st.subheader("🖥️ Server Contribution Analysis")
            metadata = exec_data.get('execution_metadata', {})
            
            if 'raw_results' in result:
                server_usage = {}
                for step_id, step_data in result['raw_results'].items():
                    server = step_data.get('server', 'unknown')
                    server_usage[server] = server_usage.get(server, 0) + 1
                
                if server_usage:
                    usage_df = pd.DataFrame([
                        {"Server": k, "Steps": v} for k, v in server_usage.items()
                    ])
                    
                    fig = px.pie(usage_df, values="Steps", names="Server", 
                               title="Server Usage Distribution")
                    st.plotly_chart(fig, use_container_width=True)
            
            # Detailed Step Results
            st.subheader("🔍 Step-by-Step Results")
            if 'raw_results' in result:
                for step_id, step_data in result['raw_results'].items():
                    with st.expander(f"Step {step_id.split('_')[-1]}: {step_data.get('purpose', 'Unknown')}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Server:** {step_data.get('server', 'Unknown')}")
                            st.write(f"**Tool:** {step_data.get('tool', 'Unknown')}")
                            st.write(f"**Timestamp:** {step_data.get('timestamp', 'Unknown')}")
                        
                        with col2:
                            if 'result' in step_data:
                                st.write("**Result:**")
                                if isinstance(step_data['result'], dict):
                                    st.json(step_data['result'])
                                else:
                                    st.write(step_data['result'])
        else:
            st.info("Complete a workflow to see detailed analysis.")
    
    def render_execution_history(self):
        """Render execution history."""
        if st.session_state.execution_history:
            st.subheader("📋 Recent Executions")
            
            history_df = pd.DataFrame([
                {
                    "Timestamp": exec_data.get('start_time', ''),
                    "Query": exec_data.get('query', '')[:50] + "..." if len(exec_data.get('query', '')) > 50 else exec_data.get('query', ''),
                    "Status": exec_data.get('status', 'Unknown'),
                    "Duration": f"{exec_data.get('duration', 0):.1f}s",
                    "Success Rate": f"{exec_data.get('execution_metadata', {}).get('success_rate', 0):.1%}"
                }
                for exec_data in st.session_state.execution_history[-10:]  # Last 10 executions
            ])
            
            st.dataframe(history_df, use_container_width=True)
            
            # Execution trends
            if len(st.session_state.execution_history) > 1:
                st.subheader("📈 Performance Trends")
                
                trend_data = []
                for i, exec_data in enumerate(st.session_state.execution_history[-20:]):
                    trend_data.append({
                        "Execution": i + 1,
                        "Duration": exec_data.get('duration', 0),
                        "Success Rate": exec_data.get('execution_metadata', {}).get('success_rate', 0) * 100
                    })
                
                trend_df = pd.DataFrame(trend_data)
                fig = px.line(trend_df, x="Execution", y=["Duration", "Success Rate"],
                            title="Execution Performance Over Time")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No execution history available.")
    
    def render_debug_information(self):
        """Render debug and technical information."""
        st.subheader("🛠️ System Debug Information")
        
        # System State
        with st.expander("System State"):
            debug_info = {
                "Initialized": st.session_state.initialized,
                "Active Servers": len([s for s in st.session_state.server_status.values() if s.get('status') == 'active']),
                "Total Servers": len(st.session_state.server_status),
                "Current Execution": st.session_state.current_execution is not None,
                "History Count": len(st.session_state.execution_history)
            }
            st.json(debug_info)
        
        # Server Details
        with st.expander("Server Status Details"):
            st.json(st.session_state.server_status)
        
        # Configuration
        with st.expander("Configuration"):
            config_dict = {
                "LLM Backend": config.llm_backend,
                "Log Level": config.log_level,
                "Environment": getattr(config, 'environment', 'development')
            }
            st.json(config_dict)
        
        # Logs (if available)
        with st.expander("Recent Logs"):
            st.text("Log integration would show recent system logs here")
    
    def initialize_system(self) -> bool:
        """Initialize the orchestrator and servers."""
        try:
            # Create orchestrator instance
            orchestrator = SmartDataScoutOrchestrator()
            
            # Initialize servers
            success = asyncio.run(orchestrator.initialize())
            
            if success:
                st.session_state.orchestrator = orchestrator
                st.session_state.initialized = True
                
                # Get server status
                self.refresh_server_status()
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            st.error(f"Initialization error: {str(e)}")
            return False
    
    def refresh_server_status(self):
        """Refresh server status information."""
        if st.session_state.orchestrator:
            # Get server status from MCP client
            servers = st.session_state.orchestrator.mcp_client.servers
            
            status_dict = {}
            for server_id, server_info in servers.items():
                # server_info is an MCPServer object, not a dict
                status_dict[server_id] = {
                    'status': 'active',
                    'tools_count': len(getattr(server_info, 'tools', [])),
                    'description': getattr(server_info, 'name', server_id),
                    'last_updated': datetime.now().isoformat()
                }
            
            st.session_state.server_status = status_dict
    
    def execute_enhanced_workflow(self, query, workflow_type, confidence_threshold, max_steps, include_fallbacks, stream_results):
        """Execute an enhanced workflow with the given parameters."""
        if not st.session_state.orchestrator:
            st.error("System not initialized")
            return
        
        # Create execution record
        execution_data = {
            'query': query,
            'workflow_type': workflow_type,
            'status': 'running',
            'progress': 0,
            'start_time': datetime.now().isoformat(),
            'current_step': None,
            'execution_metadata': {
                'confidence_threshold': confidence_threshold,
                'max_steps': max_steps,
                'include_fallbacks': include_fallbacks,
                'stream_results': stream_results
            }
        }
        
        st.session_state.current_execution = execution_data
        
        # Show execution start
        st.success(f"🚀 Starting {workflow_type} workflow...")
        
        # Create progress placeholder
        progress_placeholder = st.empty()
        status_placeholder = st.empty()
        
        try:
            # Execute workflow (simplified for demo)
            with st.spinner("Executing workflow..."):
                result = asyncio.run(
                    st.session_state.orchestrator.execute_workflow(
                        goal=query,
                        stream_updates=stream_results
                    )
                )
                
                # Update execution data
                execution_data.update({
                    'status': 'completed',
                    'progress': 100,
                    'duration': (datetime.now() - datetime.fromisoformat(execution_data['start_time'])).total_seconds(),
                    'final_result': result.to_dict() if hasattr(result, 'to_dict') else {'result': str(result)}
                })
                
                st.session_state.current_execution = execution_data
                st.session_state.execution_history.append(execution_data.copy())
                
                st.success("✅ Workflow completed successfully!")
                st.rerun()
                
        except Exception as e:
            execution_data.update({
                'status': 'failed',
                'error': str(e),
                'duration': (datetime.now() - datetime.fromisoformat(execution_data['start_time'])).total_seconds()
            })
            st.session_state.current_execution = execution_data
            st.error(f"❌ Workflow failed: {str(e)}")
    
    def generate_plan_preview(self, query, workflow_type):
        """Generate and display a workflow plan preview."""
        st.subheader("📋 Generated Workflow Plan")
        
        # Mock plan generation for demo
        plan_steps = [
            {"step": 1, "server": "data_intelligence", "tool": "web_intelligence_scraper", "purpose": "Gather initial data"},
            {"step": 2, "server": "web_fetch", "tool": "fetch_content", "purpose": "Fetch additional content"},
            {"step": 3, "server": "data_intelligence", "tool": "multi_source_data_fusion", "purpose": "Combine and analyze data"},
            {"step": 4, "server": "insights", "tool": "generate_insights", "purpose": "Generate final insights"}
        ]
        
        st.write(f"**Query:** {query}")
        st.write(f"**Workflow Type:** {workflow_type}")
        st.write("**Planned Steps:**")
        
        for step in plan_steps:
            st.markdown(
                f'<div class="workflow-step">'
                f'<strong>Step {step["step"]}:</strong> {step["purpose"]}<br>'
                f'<strong>Server:</strong> {step["server"]} | <strong>Tool:</strong> {step["tool"]}'
                f'</div>',
                unsafe_allow_html=True
            )
    
    def show_capabilities_modal(self):
        """Show system capabilities information."""
        st.subheader("🚀 System Capabilities")
        
        capabilities = {
            "Data Intelligence Server": [
                "Advanced web intelligence scraping",
                "Multi-source data fusion",
                "Content analysis and insights"
            ],
            "Web Fetch Server": [
                "HTTP content fetching",
                "URL validation",
                "Content extraction"
            ],
            "Filesystem Server": [
                "File operations",
                "Directory management",
                "File analysis"
            ],
            "Time Server": [
                "Temporal analysis",
                "Time-based calculations",
                "Scheduling operations"
            ],
            "Git Server": [
                "Repository analysis",
                "Version control operations",
                "Code insights"
            ],
            "Memory Server": [
                "Context management",
                "Data persistence",
                "Session storage"
            ]
        }
        
        for server, caps in capabilities.items():
            with st.expander(f"📡 {server}"):
                for cap in caps:
                    st.write(f"• {cap}")


def main():
    """Main application entry point."""
    try:
        # Initialize UI controller
        ui = EnhancedDataScoutUI()
        
        # Render UI components
        ui.render_header()
        ui.render_sidebar()
        
        # Main content area
        ui.render_workflow_interface()
        ui.render_results_section()
        
        # Footer
        st.markdown("---")
        st.markdown(
            "**Smart Data Scout v2.0** | Part 2 Enhanced Multi-Server MCP Integration | "
            f"Powered by {config.llm_backend.upper()} | "
            f"Session: {st.session_state.get('session_id', 'unknown')[:8]}..."
        )
        
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logger.error(f"Application error: {e}")


if __name__ == "__main__":
    main()
