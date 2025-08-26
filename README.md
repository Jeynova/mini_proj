# Smart Data Scout

A sophisticated agentic application that integrates multiple Model Context Protocol (MCP) servers to build powerful AI-driven data discovery and analysis workflows.

## 🚀 Features

- **Multi-Server Integration**: Seamlessly connects to multiple third-party MCP servers
- **Intelligent Orchestration**: LLM-driven planning and execution of tool chains
- **Flexible LLM Backend**: Supports both GroqCloud (hosted) and Ollama (local) models
- **Web Interface**: Clean Streamlit-based UI for interactive data exploration
- **Robust Error Handling**: Comprehensive retry mechanisms and fallback strategies
- **Enterprise Observability**: Structured logging and execution monitoring
- **Environment-Based Configuration**: Easy deployment across different environments

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Streamlit UI  │────│  Orchestrator    │────│   MCP Servers   │
│                 │    │                  │    │                 │
│ • User Input    │    │ • Planning       │    │ • Web Search    │
│ • Results       │    │ • Execution      │    │ • File Analysis │
│ • Progress      │    │ • Error Handling │    │ • Custom Tools  │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                       ┌──────────────────┐
                       │   LLM Backend    │
                       │                  │
                       │ • GroqCloud      │
                       │ • Ollama         │
                       └──────────────────┘
```

## � Quick Start

### Automated Setup (Recommended)

```powershell
# Run the automated setup script
python setup.py

# Or use the quick start interface
python start.py setup
```

### Manual Setup

1. **Create virtual environment**:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```powershell
   copy config\.env.example config\.env
   # Edit config\.env with your API keys and settings
   ```

4. **Start the application**:
   ```powershell
   # Using the quick start script
   python start.py run
   
   # Or directly with Streamlit
   streamlit run src/smart_data_scout/ui/app.py
   ```

## 🚀 Usage

### Quick Commands

```powershell
# Check system status
python start.py status

# Start the application
python start.py run

# Run tests
python start.py test

# Clean temporary files
python start.py clean
```

### Web Interface

1. **Start the application** (opens at http://localhost:8501)
2. **Enter your data discovery goal** in the text input
3. **Select your preferred LLM backend** (GroqCloud or Ollama)
4. **Click "Start Analysis"** to begin the agentic workflow
5. **Monitor progress** through real-time status updates
6. **Review results** in the generated insights section

### Example Workflows

- **Market Research**: "Find recent trends in renewable energy stocks and analyze the data"
- **Competitive Analysis**: "Search for competitor pricing data and create comparison insights"
- **Technical Research**: "Gather information on latest AI model architectures and summarize findings"

## 🔧 Development

### Project Structure

```
mini_proj/
├── src/smart_data_scout/          # Main application package
│   ├── core/                      # Core orchestration logic
│   │   ├── __init__.py            # Package initialization
│   │   ├── orchestrator.py        # Main orchestration engine
│   │   ├── mcp_client.py          # MCP client implementation
│   │   └── llm_backend.py         # LLM integration layer
│   ├── servers/                   # Custom MCP server implementations
│   │   ├── __init__.py            # Package initialization
│   │   └── insights_server.py     # Custom insights generation server
│   ├── ui/                        # Streamlit user interface
│   │   ├── __init__.py            # Package initialization
│   │   └── app.py                 # Main Streamlit application
│   ├── utils/                     # Utility functions and helpers
│   │   ├── __init__.py            # Utilities and structured logging
│   │   └── logging_config.py      # Advanced logging configuration
│   └── __init__.py                # Main package initialization
├── config/                        # Configuration management
│   ├── .env.example               # Environment configuration template
│   └── settings.py                # Configuration classes and validation
├── logs/                          # Application logs (auto-created)
├── tests/                         # Comprehensive test suites
│   └── test_core.py               # Core functionality tests
├── .github/                       # GitHub integration
│   └── copilot-instructions.md    # Development guidelines
├── requirements.txt               # Python dependencies
├── setup.py                       # Automated setup script
├── start.py                       # Quick start command interface
├── main.py                        # Application entry point
├── README.md                      # Project documentation
├── DEPLOYMENT.md                  # Deployment guide
├── API_DOCS.md                    # API documentation
└── LICENSE                        # MIT License
```

### Running Tests

```powershell
python -m pytest tests/ -v
```

### Code Quality

```powershell
# Type checking
mypy src/

# Code formatting
black src/

# Linting
flake8 src/
```

## 📊 Monitoring and Observability

The application provides comprehensive logging and monitoring:

- **Execution Logs**: All tool calls and responses are logged
- **Performance Metrics**: Timing and success rates for each operation
- **Error Tracking**: Detailed error logs with stack traces
- **User Interactions**: Streamlit session tracking

Logs are stored in the `logs/` directory with rotation and retention policies.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Model Context Protocol (MCP) community for the excellent server ecosystem
- Streamlit team for the intuitive web framework
- OpenAI and Anthropic for advancing the field of AI agents

---

**Built with ❤️ by an expert AI engineering team**
