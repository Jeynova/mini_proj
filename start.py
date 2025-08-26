#!/usr/bin/env python3
"""
Quick start script for Smart Data Scout.

Provides easy commands for common operations.
"""

import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent


def setup_environment():
    """Setup the project environment."""
    print("🔧 Setting up Smart Data Scout environment...")
    
    # Run setup script
    setup_script = PROJECT_ROOT / "setup.py"
    subprocess.run([sys.executable, str(setup_script)], check=True)


def start_app():
    """Start the Streamlit application."""
    print("🚀 Starting Smart Data Scout...")
    
    # Activate virtual environment and run app
    if os.name == 'nt':  # Windows
        python_path = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
        streamlit_path = PROJECT_ROOT / ".venv" / "Scripts" / "streamlit.exe"
    else:  # Unix-like
        python_path = PROJECT_ROOT / ".venv" / "bin" / "python"
        streamlit_path = PROJECT_ROOT / ".venv" / "bin" / "streamlit"
    
    app_path = PROJECT_ROOT / "src" / "smart_data_scout" / "ui" / "app.py"
    
    try:
        subprocess.run([
            str(streamlit_path), "run", str(app_path),
            "--server.port", "8501",
            "--server.address", "localhost"
        ], check=True)
    except FileNotFoundError:
        # Fallback to system streamlit
        subprocess.run([
            "streamlit", "run", str(app_path),
            "--server.port", "8501",
            "--server.address", "localhost"
        ], check=True)


def run_tests():
    """Run the test suite."""
    print("🧪 Running tests...")
    
    if os.name == 'nt':  # Windows
        python_path = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    else:  # Unix-like
        python_path = PROJECT_ROOT / ".venv" / "bin" / "python"
    
    test_path = PROJECT_ROOT / "tests"
    
    subprocess.run([
        str(python_path), "-m", "pytest", str(test_path), "-v"
    ], check=True)


def check_status():
    """Check system status."""
    print("📊 Checking Smart Data Scout status...")
    
    # Check virtual environment
    venv_path = PROJECT_ROOT / ".venv"
    if venv_path.exists():
        print("✅ Virtual environment: Ready")
    else:
        print("❌ Virtual environment: Not found")
    
    # Check configuration
    config_path = PROJECT_ROOT / "config" / ".env"
    if config_path.exists():
        print("✅ Configuration: Found")
        
        # Check for API keys
        config_content = config_path.read_text()
        if "your_groq_api_key_here" in config_content:
            print("⚠️  API Keys: Not configured")
        else:
            print("✅ API Keys: Configured")
    else:
        print("❌ Configuration: Not found")
    
    # Check dependencies
    try:
        if os.name == 'nt':  # Windows
            pip_path = PROJECT_ROOT / ".venv" / "Scripts" / "pip.exe"
        else:  # Unix-like
            pip_path = PROJECT_ROOT / ".venv" / "bin" / "pip"
        
        result = subprocess.run([
            str(pip_path), "list", "--format=freeze"
        ], capture_output=True, text=True, check=True)
        
        packages = len(result.stdout.strip().split('\n'))
        print(f"✅ Dependencies: {packages} packages installed")
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Dependencies: Not installed")
    
    # Check logs directory
    logs_path = PROJECT_ROOT / "logs"
    if logs_path.exists():
        log_files = list(logs_path.glob("*.log"))
        print(f"✅ Logs: {len(log_files)} log files")
    else:
        print("📝 Logs: No log directory")


def clean():
    """Clean up temporary files and caches."""
    print("🧹 Cleaning up...")
    
    import shutil
    
    # Clean Python cache
    for cache_dir in PROJECT_ROOT.rglob("__pycache__"):
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir)
            print(f"Removed {cache_dir}")
    
    # Clean .pyc files
    for pyc_file in PROJECT_ROOT.rglob("*.pyc"):
        pyc_file.unlink()
        print(f"Removed {pyc_file}")
    
    print("✅ Cleanup completed")


def main():
    """Main command line interface."""
    parser = argparse.ArgumentParser(
        description="Smart Data Scout - Quick Start Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start.py setup     # Initial setup
  python start.py run       # Start the application
  python start.py test      # Run tests
  python start.py status    # Check status
  python start.py clean     # Clean temporary files
        """
    )
    
    parser.add_argument(
        "command",
        choices=["setup", "run", "test", "status", "clean"],
        help="Command to execute"
    )
    
    if len(sys.argv) == 1:
        # No arguments provided, show help and run status
        parser.print_help()
        print("\n" + "="*50)
        check_status()
        return
    
    args = parser.parse_args()
    
    try:
        if args.command == "setup":
            setup_environment()
        elif args.command == "run":
            start_app()
        elif args.command == "test":
            run_tests()
        elif args.command == "status":
            check_status()
        elif args.command == "clean":
            clean()
            
    except KeyboardInterrupt:
        print("\n⏹️  Operation cancelled by user")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Command failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
