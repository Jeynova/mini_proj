"""
Utility functions and helpers for Smart Data Scout.

Provides common functionality used across the application including
logging, validation, data processing, and error handling utilities.
"""

import asyncio
import functools
import json
import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

from config.settings import config

logger = logging.getLogger(__name__)

# Type variable for generic decorators
T = TypeVar('T')


class StructuredLogger:
    """
    Professional structured logging utility.
    
    Provides consistent, structured logging across the application with
    support for different output formats and log levels.
    """
    
    def __init__(self, name: str):
        """Initialize structured logger."""
        self.logger = logging.getLogger(name)
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup logging configuration based on settings."""
        # Set log level
        self.logger.setLevel(getattr(logging, config.log_level))
        
        # Prevent duplicate handlers
        if self.logger.handlers:
            return
        
        # Console handler
        if config.enable_console_logging:
            console_handler = logging.StreamHandler()
            console_formatter = self._get_formatter()
            console_handler.setFormatter(console_formatter)
            self.logger.addHandler(console_handler)
        
        # File handler
        try:
            file_handler = logging.FileHandler(config.log_file)
            file_formatter = self._get_formatter()
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
        except Exception as e:
            self.logger.warning(f"Could not setup file logging: {e}")
    
    def _get_formatter(self) -> logging.Formatter:
        """Get appropriate formatter based on configuration."""
        if config.log_format == "json":
            return logging.Formatter(
                '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
                '"logger": "%(name)s", "message": "%(message)s"}'
            )
        else:
            return logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
    
    def info(self, message: str, **kwargs):
        """Log info message with optional structured data."""
        self.logger.info(self._format_message(message, **kwargs))
    
    def warning(self, message: str, **kwargs):
        """Log warning message with optional structured data."""
        self.logger.warning(self._format_message(message, **kwargs))
    
    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error message with optional exception and structured data."""
        formatted_message = self._format_message(message, **kwargs)
        if error:
            formatted_message += f" | Error: {str(error)}"
        self.logger.error(formatted_message)
    
    def debug(self, message: str, **kwargs):
        """Log debug message with optional structured data."""
        self.logger.debug(self._format_message(message, **kwargs))
    
    def _format_message(self, message: str, **kwargs) -> str:
        """Format message with structured data."""
        if kwargs and config.log_format == "json":
            # For JSON logging, include structured data
            structured_data = json.dumps(kwargs) if kwargs else ""
            return f"{message} | Data: {structured_data}"
        elif kwargs:
            # For text logging, append key-value pairs
            extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
            return f"{message} | {extra_info}"
        return message


def retry_async(
    max_retries: int = None,
    delay: float = None,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Asynchronous retry decorator with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier for delay
        exceptions: Tuple of exceptions to catch and retry on
    """
    if max_retries is None:
        max_retries = config.max_retries
    
    if delay is None:
        delay = config.retry_delay
    
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                    
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        logger.error(f"Function {func.__name__} failed after {max_retries + 1} attempts: {e}")
                        raise e
                    
                    logger.warning(f"Function {func.__name__} attempt {attempt + 1} failed: {e}, retrying in {current_delay}s")
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff
            
            # This should never be reached, but just in case
            raise last_exception
            
        return wrapper
    return decorator


def validate_json(data: str) -> Dict[str, Any]:
    """
    Validate and parse JSON data with comprehensive error handling.
    
    Args:
        data: JSON string to validate
        
    Returns:
        Parsed JSON data as dictionary
        
    Raises:
        ValueError: If JSON is invalid
    """
    try:
        return json.loads(data)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON data: {e}")


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe file system operations.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename safe for file system operations
    """
    import re
    
    # Remove or replace invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove leading/trailing whitespace and dots
    filename = filename.strip(' .')
    
    # Ensure filename is not empty
    if not filename:
        filename = "unnamed_file"
    
    # Limit length
    if len(filename) > 255:
        filename = filename[:255]
    
    return filename


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to human-readable string.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Human-readable duration string
    """
    if seconds < 1:
        return f"{seconds:.2f}s"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.0f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def format_bytes(bytes_count: int) -> str:
    """
    Format byte count to human-readable string.
    
    Args:
        bytes_count: Number of bytes
        
    Returns:
        Human-readable bytes string
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_count < 1024.0:
            return f"{bytes_count:.1f} {unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.1f} PB"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to specified length with suffix.
    
    Args:
        text: Text to truncate
        max_length: Maximum length of truncated text
        suffix: Suffix to append if truncated
        
    Returns:
        Truncated text with suffix if needed
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


class RateLimiter:
    """
    Rate limiting utility for API calls and resource management.
    
    Implements token bucket algorithm for rate limiting with
    support for burst requests and rate recovery.
    """
    
    def __init__(self, max_calls: int, time_window: float):
        """
        Initialize rate limiter.
        
        Args:
            max_calls: Maximum number of calls allowed in time window
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
    
    async def acquire(self) -> bool:
        """
        Acquire permission to make a call.
        
        Returns:
            True if call is allowed, False if rate limited
        """
        now = time.time()
        
        # Remove old calls outside the time window
        self.calls = [call_time for call_time in self.calls if now - call_time < self.time_window]
        
        # Check if we can make another call
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True
        
        return False
    
    async def wait_if_needed(self) -> None:
        """Wait until a call can be made (blocks until rate limit allows)."""
        while not await self.acquire():
            # Calculate wait time based on oldest call
            if self.calls:
                wait_time = self.time_window - (time.time() - self.calls[0]) + 0.1
                if wait_time > 0:
                    await asyncio.sleep(wait_time)


class PerformanceTimer:
    """
    Performance timing utility for measuring execution times.
    
    Provides context manager interface for easy performance measurement
    with support for nested timers and statistical aggregation.
    """
    
    def __init__(self, name: str = "timer", logger: Optional[StructuredLogger] = None):
        """
        Initialize performance timer.
        
        Args:
            name: Name for the timer (used in logging)
            logger: Optional logger for automatic timing reports
        """
        self.name = name
        self.logger = logger or StructuredLogger(__name__)
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
    
    def __enter__(self):
        """Start timing context."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End timing context and optionally log results."""
        self.end_time = time.time()
        
        if self.logger:
            duration = self.duration
            self.logger.info(
                f"Timer '{self.name}' completed",
                duration=duration,
                duration_formatted=format_duration(duration)
            )
    
    @property
    def duration(self) -> float:
        """Get duration in seconds."""
        if self.start_time is None:
            return 0.0
        
        end_time = self.end_time or time.time()
        return end_time - self.start_time
    
    def reset(self):
        """Reset timer."""
        self.start_time = None
        self.end_time = None


def create_error_response(
    error: Union[str, Exception],
    error_code: str = "GENERAL_ERROR",
    details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create standardized error response.
    
    Args:
        error: Error message or exception
        error_code: Error code for categorization
        details: Optional additional error details
        
    Returns:
        Standardized error response dictionary
    """
    return {
        "success": False,
        "error": str(error),
        "error_code": error_code,
        "timestamp": datetime.now().isoformat(),
        "details": details or {}
    }


def create_success_response(
    result: Any,
    message: str = "Operation completed successfully",
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create standardized success response.
    
    Args:
        result: Operation result data
        message: Success message
        metadata: Optional additional metadata
        
    Returns:
        Standardized success response dictionary
    """
    return {
        "success": True,
        "result": result,
        "message": message,
        "timestamp": datetime.now().isoformat(),
        "metadata": metadata or {}
    }
