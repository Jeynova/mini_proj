"""
Logging configuration for Smart Data Scout.

Provides centralized logging setup with structured output,
multiple handlers, and performance monitoring.
"""

import json
import logging
import logging.handlers
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from config.settings import config


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Add any extra fields
        for key, value in record.__dict__.items():
            if key not in ('name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'message', 'exc_info',
                          'exc_text', 'stack_info'):
                log_entry[key] = value
        
        return json.dumps(log_entry)


class TextFormatter(logging.Formatter):
    """Enhanced text formatter with color support for console output."""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def __init__(self, use_colors: bool = True):
        """Initialize text formatter."""
        super().__init__()
        self.use_colors = use_colors and sys.stderr.isatty()
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with optional colors."""
        # Base format
        formatted = (
            f"{datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')} | "
            f"{record.levelname:8} | "
            f"{record.name:20} | "
            f"{record.getMessage()}"
        )
        
        # Add colors for console output
        if self.use_colors:
            color = self.COLORS.get(record.levelname, '')
            reset = self.COLORS['RESET']
            formatted = f"{color}{formatted}{reset}"
        
        # Add exception info if present
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"
        
        return formatted


def setup_logging() -> logging.Logger:
    """
    Setup comprehensive logging configuration.
    
    Returns:
        Root logger instance
    """
    # Create logs directory
    log_dir = Path(config.log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Get root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, config.log_level))
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Console handler
    if config.enable_console_logging:
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.INFO)
        
        if config.log_format == "json":
            console_handler.setFormatter(JSONFormatter())
        else:
            console_handler.setFormatter(TextFormatter(use_colors=True))
        
        logger.addHandler(console_handler)
    
    # File handler with rotation
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            config.log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        
        if config.log_format == "json":
            file_handler.setFormatter(JSONFormatter())
        else:
            file_handler.setFormatter(TextFormatter(use_colors=False))
        
        logger.addHandler(file_handler)
        
    except Exception as e:
        # If file logging fails, at least log to console
        logger.warning(f"Could not setup file logging: {e}")
    
    # Add a null handler to prevent "no handler found" warnings
    logger.addHandler(logging.NullHandler())
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for the specified name.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def log_performance(func_name: str, duration: float, **kwargs) -> None:
    """
    Log performance metrics for function execution.
    
    Args:
        func_name: Name of the function
        duration: Execution duration in seconds
        **kwargs: Additional performance metrics
    """
    logger = get_logger("performance")
    
    perf_data = {
        "function": func_name,
        "duration_seconds": round(duration, 4),
        "duration_ms": round(duration * 1000, 2),
        **kwargs
    }
    
    logger.info("Performance metric recorded", extra=perf_data)


def log_api_call(
    method: str,
    url: str,
    status_code: int,
    duration: float,
    request_size: int = None,
    response_size: int = None
) -> None:
    """
    Log API call metrics.
    
    Args:
        method: HTTP method
        url: API endpoint URL
        status_code: HTTP response status code
        duration: Request duration in seconds
        request_size: Request size in bytes
        response_size: Response size in bytes
    """
    logger = get_logger("api")
    
    api_data = {
        "method": method,
        "url": url,
        "status_code": status_code,
        "duration_seconds": round(duration, 4),
        "success": 200 <= status_code < 300
    }
    
    if request_size is not None:
        api_data["request_bytes"] = request_size
    
    if response_size is not None:
        api_data["response_bytes"] = response_size
    
    logger.info("API call completed", extra=api_data)


def log_workflow_step(
    workflow_id: str,
    step_name: str,
    step_status: str,
    duration: float = None,
    error: str = None,
    **metadata
) -> None:
    """
    Log workflow execution step.
    
    Args:
        workflow_id: Unique workflow identifier
        step_name: Name of the workflow step
        step_status: Step status (started, completed, failed)
        duration: Step duration in seconds
        error: Error message if step failed
        **metadata: Additional step metadata
    """
    logger = get_logger("workflow")
    
    step_data = {
        "workflow_id": workflow_id,
        "step_name": step_name,
        "status": step_status,
        **metadata
    }
    
    if duration is not None:
        step_data["duration_seconds"] = round(duration, 4)
    
    if error:
        step_data["error"] = error
    
    level = logging.ERROR if step_status == "failed" else logging.INFO
    logger.log(level, f"Workflow step {step_status}: {step_name}", extra=step_data)


# Initialize logging on module import
setup_logging()
