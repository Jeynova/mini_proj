#!/usr/bin/env python3
"""
Setup and initialization script for Smart Data Scout.

Automates the initial setup process including environment configuration,
dependency installation, and MCP server setup.
"""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

import requests


class SmartDataScoutSetup:
    """Setup automation for Smart Data Scout."""
    
    def __init__(self):
        """Initialize setup."""
        self.project_root = Path(__file__).parent
        self.config_dir = self.project_root / "config"
        self.venv_path = self.project_root / ".venv"
        
        print("🔍 Smart Data Scout Setup")
        print("=" * 50)
    
    def run_setup(self):
        """Run the complete setup process."""
        try:
            print("\n1. Checking system requirements...")
            self.check_requirements()
            
            print("\n2. Setting up Python environment...")
            self.setup_python_environment()
            
            print("\n3. Installing dependencies...")
            self.install_dependencies()
            
            print("\n4. Creating configuration...")
            self.create_configuration()
            
            print("\n5. Setting up MCP servers...")
            self.setup_mcp_servers()
            
            print("\n6. Running initial tests...")
            self.run_tests()
            
            print("\n✅ Setup completed successfully!")
            self.print_next_steps()
            
        except Exception as e:
            print(f"\n❌ Setup failed: {e}")
            sys.exit(1)
    
    def check_requirements(self):
        """Check system requirements."""
        # Check Python version
        if sys.version_info < (3, 9):
            raise RuntimeError("Python 3.9 or higher is required")
        print(f"✓ Python {sys.version.split()[0]}")
        
        # Check Git
        try:
            subprocess.run(["git", "--version"], check=True, capture_output=True)
            print("✓ Git installed")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("⚠ Git not found (optional)")
        
        # Check available space
        import shutil
        free_space = shutil.disk_usage(self.project_root).free / (1024**3)  # GB
        if free_space < 2:
            print(f"⚠ Low disk space: {free_space:.1f}GB (2GB recommended)")
        else:
            print(f"✓ Available disk space: {free_space:.1f}GB")
    
    def setup_python_environment(self):
        """Set up Python virtual environment."""
        if self.venv_path.exists():
            print("✓ Virtual environment already exists")
            return
        
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", str(self.venv_path)], check=True)
        
        # Get pip executable path
        if os.name == 'nt':  # Windows
            pip_path = self.venv_path / "Scripts" / "pip.exe"
        else:  # Unix-like
            pip_path = self.venv_path / "bin" / "pip"
        
        # Upgrade pip
        subprocess.run([str(pip_path), "install", "--upgrade", "pip"], check=True)
        print("✓ Virtual environment created")
    
    def install_dependencies(self):
        """Install Python dependencies."""
        if os.name == 'nt':  # Windows
            pip_path = self.venv_path / "Scripts" / "pip.exe"
        else:  # Unix-like
            pip_path = self.venv_path / "bin" / "pip"
        
        requirements_file = self.project_root / "requirements.txt"
        
        print("Installing dependencies...")
        subprocess.run([
            str(pip_path), "install", "-r", str(requirements_file)
        ], check=True)
        print("✓ Dependencies installed")
    
    def create_configuration(self):
        """Create configuration files."""
        env_example = self.config_dir / ".env.example"
        env_file = self.config_dir / ".env"
        
        if env_file.exists():
            print("✓ Configuration file already exists")
            return
        
        # Copy example configuration
        if env_example.exists():
            import shutil
            shutil.copy2(env_example, env_file)
            print("✓ Configuration file created from template")
        else:
            self.create_default_config(env_file)
            print("✓ Default configuration created")
        
        print("\n📝 Please edit config/.env with your API keys and settings")
    
    def create_default_config(self, config_path: Path):
        """Create default configuration file."""
        default_config = """# Smart Data Scout Configuration
# LLM Backend ('groq' or 'ollama')
LLM_BACKEND=groq

# GroqCloud Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# MCP Server Configuration
WEB_SEARCH_SERVER_URL=stdio://./mcp-servers/brave-search/server.py
FILE_SERVER_URL=stdio://./mcp-servers/filesystem/server.py
INSIGHTS_SERVER_URL=stdio://./src/smart_data_scout/servers/insights_server.py

# API Keys
BRAVE_API_KEY=your_brave_search_api_key

# Application Settings
MAX_RETRIES=3
RETRY_DELAY=1.0
LOG_LEVEL=INFO
"""
        config_path.write_text(default_config)
    
    def setup_mcp_servers(self):
        """Set up third-party MCP servers."""
        servers_dir = self.project_root / "mcp-servers"
        
        if servers_dir.exists():
            print("✓ MCP servers directory already exists")
            return
        
        print("Cloning MCP servers repository...")
        try:
            subprocess.run([
                "git", "clone", 
                "https://github.com/modelcontextprotocol/servers.git",
                str(servers_dir)
            ], check=True)
            print("✓ MCP servers cloned")
        except subprocess.CalledProcessError:
            print("⚠ Failed to clone MCP servers (manual setup required)")
            return
        
        # Set up specific servers
        self.setup_brave_search_server(servers_dir)
        self.setup_filesystem_server(servers_dir)
    
    def setup_brave_search_server(self, servers_dir: Path):
        """Set up Brave Search MCP server."""
        brave_server_dir = servers_dir / "src" / "brave-search"
        
        if not brave_server_dir.exists():
            print("⚠ Brave Search server not found")
            return
        
        # Install server dependencies
        requirements_file = brave_server_dir / "requirements.txt"
        if requirements_file.exists():
            if os.name == 'nt':
                pip_path = self.venv_path / "Scripts" / "pip.exe"
            else:
                pip_path = self.venv_path / "bin" / "pip"
            
            subprocess.run([
                str(pip_path), "install", "-r", str(requirements_file)
            ], check=True)
            print("✓ Brave Search server dependencies installed")
    
    def setup_filesystem_server(self, servers_dir: Path):
        """Set up Filesystem MCP server."""
        fs_server_dir = servers_dir / "src" / "filesystem"
        
        if not fs_server_dir.exists():
            print("⚠ Filesystem server not found")
            return
        
        # Install server dependencies
        requirements_file = fs_server_dir / "requirements.txt"
        if requirements_file.exists():
            if os.name == 'nt':
                pip_path = self.venv_path / "Scripts" / "pip.exe"
            else:
                pip_path = self.venv_path / "bin" / "pip"
            
            subprocess.run([
                str(pip_path), "install", "-r", str(requirements_file)
            ], check=True)
            print("✓ Filesystem server dependencies installed")
    
    def run_tests(self):
        """Run basic tests to verify setup."""
        print("Running configuration validation...")
        
        # Test Python imports
        try:
            sys.path.insert(0, str(self.project_root / "src"))
            from smart_data_scout.core.orchestrator import SmartDataScoutOrchestrator
            print("✓ Core modules import successfully")
        except ImportError as e:
            print(f"⚠ Import issue: {e}")
        
        # Test configuration loading
        try:
            from config.settings import config
            print(f"✓ Configuration loaded (backend: {config.llm_backend})")
        except Exception as e:
            print(f"⚠ Configuration issue: {e}")
    
    def print_next_steps(self):
        """Print next steps for the user."""
        print("\n🚀 Next Steps:")
        print("-" * 30)
        print("1. Edit config/.env with your API keys:")
        print("   - GROQ_API_KEY (get from https://console.groq.com/)")
        print("   - BRAVE_API_KEY (get from https://api.search.brave.com/)")
        print()
        print("2. Activate the virtual environment:")
        if os.name == 'nt':  # Windows
            print("   .venv\\Scripts\\activate")
        else:  # Unix-like
            print("   source .venv/bin/activate")
        print()
        print("3. Start the application:")
        print("   streamlit run src/smart_data_scout/ui/app.py")
        print()
        print("4. Open your browser to: http://localhost:8501")
        print()
        print("📚 For detailed documentation, see README.md and DEPLOYMENT.md")


def main():
    """Main entry point."""
    setup = SmartDataScoutSetup()
    setup.run_setup()


if __name__ == "__main__":
    main()
