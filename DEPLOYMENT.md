# Smart Data Scout - Deployment Guide

This guide provides detailed instructions for deploying the Smart Data Scout application in different environments.

## Prerequisites

### System Requirements
- Python 3.9 or higher
- 4GB RAM minimum (8GB recommended)
- 2GB available disk space
- Internet connection for GroqCloud API (if using)

### Third-Party MCP Servers

Before deploying, install and configure the required third-party MCP servers:

#### 1. Web Search Server (Brave Search)
```powershell
# Clone the brave-search MCP server
git clone https://github.com/modelcontextprotocol/servers.git mcp-servers
cd mcp-servers/src/brave-search

# Install dependencies
pip install -r requirements.txt

# Configure API key
$env:BRAVE_API_KEY="your_brave_search_api_key_here"
```

#### 2. File System Server
```powershell
# Navigate to filesystem server
cd ../filesystem

# Install dependencies
pip install -r requirements.txt
```

## Environment Setup

### 1. Production Environment

#### Configure Environment Variables
Create `config/.env` file:

```env
# Production Configuration
LLM_BACKEND=groq
GROQ_API_KEY=your_production_groq_api_key
GROQ_MODEL=llama-3.1-8b-instant

# MCP Server URLs (update paths to your installations)
WEB_SEARCH_SERVER_URL=stdio://C:/path/to/mcp-servers/src/brave-search/server.py
FILE_SERVER_URL=stdio://C:/path/to/mcp-servers/src/filesystem/server.py
INSIGHTS_SERVER_URL=stdio://./src/smart_data_scout/servers/insights_server.py

# API Keys
BRAVE_API_KEY=your_brave_search_api_key

# Production Settings
LOG_LEVEL=INFO
MAX_RETRIES=3
REQUEST_TIMEOUT=30.0
ENABLE_STREAMING=true

# Security
ALLOWED_HOSTS=your-domain.com,localhost
SESSION_TIMEOUT=3600
```

#### Install Production Dependencies
```powershell
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install production extras
pip install gunicorn supervisor
```

#### Run with Gunicorn (Linux/WSL)
```bash
gunicorn --workers 4 --bind 0.0.0.0:8501 "src.smart_data_scout.ui.app:main"
```

### 2. Development Environment

#### Quick Setup
```powershell
# Clone repository
git clone <repository-url>
cd mini_proj

# Setup environment
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Copy configuration
cp config\.env.example config\.env
# Edit config\.env with your settings

# Run development server
streamlit run src/smart_data_scout/ui/app.py
```

### 3. Docker Deployment

#### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY config/ ./config/
COPY logs/ ./logs/

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Run application
CMD ["streamlit", "run", "src/smart_data_scout/ui/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

#### Docker Compose
```yaml
version: '3.8'

services:
  smart-data-scout:
    build: .
    ports:
      - "8501:8501"
    environment:
      - LLM_BACKEND=groq
      - GROQ_API_KEY=${GROQ_API_KEY}
      - LOG_LEVEL=INFO
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
      - ./data:/app/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8501/_stcore/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  ollama:  # Optional: Local LLM service
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    restart: unless-stopped

volumes:
  ollama_data:
```

## Configuration Management

### Environment-Specific Configurations

#### Development (`config/.env.development`)
```env
LLM_BACKEND=ollama
OLLAMA_BASE_URL=http://localhost:11434
LOG_LEVEL=DEBUG
ENABLE_STREAMING=true
ENABLE_CONSOLE_LOGGING=true
```

#### Production (`config/.env.production`)
```env
LLM_BACKEND=groq
LOG_LEVEL=INFO
ENABLE_STREAMING=false
ENABLE_CONSOLE_LOGGING=false
LOG_FORMAT=json
```

### Load Configuration by Environment
```powershell
# Set environment
$env:ENVIRONMENT="production"

# Application will automatically load config/.env.production
streamlit run src/smart_data_scout/ui/app.py
```

## Performance Optimization

### 1. Application Tuning

#### Memory Optimization
```env
# Reduce memory usage
MAX_CONCURRENT_REQUESTS=3
MAX_RESPONSE_LENGTH=8000
REQUEST_TIMEOUT=20.0
```

#### Caching Configuration
```env
# Enable response caching
ENABLE_CACHE=true
CACHE_TTL=300
CACHE_MAX_SIZE=100
```

### 2. Infrastructure Optimization

#### Load Balancing with Nginx
```nginx
upstream smart_data_scout {
    server localhost:8501;
    server localhost:8502;
    server localhost:8503;
}

server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://smart_data_scout;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}
```

## Monitoring and Observability

### 1. Logging Configuration

#### Structured Logging with ELK Stack
```env
LOG_FORMAT=json
LOG_LEVEL=INFO
```

#### Log Rotation
```powershell
# Setup log rotation (Windows Task Scheduler)
# Or use built-in Python logging rotation
LOG_MAX_BYTES=10485760  # 10MB
LOG_BACKUP_COUNT=5
```

### 2. Metrics Collection

#### Prometheus Integration
```python
# Add to requirements.txt
prometheus-client==0.19.0

# Environment configuration
ENABLE_METRICS=true
METRICS_PORT=8000
```

### 3. Health Checks

#### Application Health Endpoint
The application includes built-in health checks:
- `GET /health` - Basic health status
- `GET /health/detailed` - Detailed system status
- `GET /health/ready` - Readiness probe

## Security Considerations

### 1. API Key Management

#### Use Environment Variables
```env
# Never commit API keys to version control
GROQ_API_KEY=gsk_...
BRAVE_API_KEY=BSA...
```

#### Azure Key Vault Integration
```python
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://your-vault.vault.azure.net/", credential=credential)

groq_key = client.get_secret("groq-api-key").value
```

### 2. Network Security

#### HTTPS Configuration
```env
ENABLE_HTTPS=true
SSL_CERT_PATH=/path/to/cert.pem
SSL_KEY_PATH=/path/to/key.pem
```

#### CORS Configuration
```env
ENABLE_CORS=true
ALLOWED_ORIGINS=https://your-domain.com,https://app.your-domain.com
```

## Troubleshooting

### Common Issues

#### 1. MCP Server Connection Issues
```powershell
# Test MCP server connectivity
python -c "import asyncio; from src.smart_data_scout.core.mcp_client import MCPClient; print('Testing...')"

# Check server processes
Get-Process python
```

#### 2. LLM Backend Issues
```powershell
# Test GroqCloud connectivity
curl -H "Authorization: Bearer $env:GROQ_API_KEY" https://api.groq.com/openai/v1/models

# Test Ollama connectivity
curl http://localhost:11434/api/tags
```

#### 3. Memory Issues
```powershell
# Monitor memory usage
Get-Process streamlit | Select-Object ProcessName, WorkingSet, VirtualMemorySize
```

### Log Analysis

#### Common Log Patterns
```bash
# Filter error logs
grep "ERROR" logs/smart_data_scout.log

# Monitor API calls
grep "API call" logs/smart_data_scout.log

# Track workflow execution
grep "workflow" logs/smart_data_scout.log
```

## Backup and Recovery

### 1. Configuration Backup
```powershell
# Backup configuration
Copy-Item config\.env config\.env.backup.$(Get-Date -Format "yyyyMMdd")

# Backup logs
Compress-Archive -Path logs\* -DestinationPath backups\logs_$(Get-Date -Format "yyyyMMdd").zip
```

### 2. Database Backup (if applicable)
```powershell
# Backup execution history
python scripts/backup_data.py --output backups/data_$(Get-Date -Format "yyyyMMdd").json
```

## Scaling Considerations

### Horizontal Scaling
- Deploy multiple instances behind load balancer
- Use external session storage (Redis)
- Implement distributed caching

### Vertical Scaling
- Increase memory allocation for LLM operations
- Optimize concurrent request limits
- Configure appropriate timeouts

## Support and Maintenance

### Regular Maintenance Tasks
1. Update dependencies monthly
2. Rotate API keys quarterly
3. Clean up old logs weekly
4. Monitor resource usage daily
5. Update MCP servers as needed

### Getting Help
- Check application logs first
- Review configuration settings
- Test individual components
- Contact support team with detailed error information
