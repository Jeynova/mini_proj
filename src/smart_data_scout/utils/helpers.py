"""
Utility functions for Smart Data Scout.

Provides helper functions, decorators, and common utilities used across the application.
"""

import asyncio
import functools
import logging
import time
from contextlib import asynccontextmanager
from typing import Any, Callable, Optional, TypeVar

from .logging_config import get_logger, log_performance

logger = get_logger(__name__)

T = TypeVar('T')


def retry_async(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Async retry decorator with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff_factor: Multiplier for delay on each retry
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        logger.error(
                            f"Function {func.__name__} failed after {max_retries + 1} attempts: {e}"
                        )
                        raise
                    
                    logger.warning(
                        f"Function {func.__name__} attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {current_delay:.1f}s..."
                    )
                    
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff_factor
            
            raise last_exception
        
        return wrapper
    return decorator


class PerformanceTimer:
    """Context manager for timing operations."""
    
    def __init__(self, name: str, auto_log: bool = True):
        """
        Initialize performance timer.
        
        Args:
            name: Name of the operation being timed
            auto_log: Whether to automatically log the result
        """
        self.name = name
        self.auto_log = auto_log
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
    
    def __enter__(self):
        """Enter the timing context."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the timing context."""
        self.end_time = time.time()
        
        if self.auto_log:
            log_performance(
                func_name=self.name,
                duration=self.duration,
                success=exc_type is None
            )
    
    @property
    def duration(self) -> float:
        """Get the duration of the timed operation."""
        if self.start_time is None:
            return 0.0
        
        end_time = self.end_time or time.time()
        return end_time - self.start_time


@asynccontextmanager
async def async_performance_timer(name: str, auto_log: bool = True):
    """Async context manager for timing operations."""
    start_time = time.time()
    
    try:
        yield
    finally:
        duration = time.time() - start_time
        
        if auto_log:
            log_performance(
                func_name=name,
                duration=duration,
                success=True  # No exception if we reach here
            )


class RateLimiter:
    """Token bucket rate limiter for API calls."""
    
    def __init__(self, max_calls: int, time_window: float):
        """
        Initialize rate limiter.
        
        Args:
            max_calls: Maximum number of calls per time window
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> bool:
        """
        Attempt to acquire a token for an API call.
        
        Returns:
            bool: True if token was acquired, False if rate limited
        """
        async with self._lock:
            now = time.time()
            
            # Remove old calls outside the time window
            self.calls = [call_time for call_time in self.calls 
                         if now - call_time < self.time_window]
            
            if len(self.calls) < self.max_calls:
                self.calls.append(now)
                return True
            
            return False
    
    async def wait_and_acquire(self) -> None:
        """Wait until a token can be acquired."""
        while not await self.acquire():
            await asyncio.sleep(0.1)


def create_success_response(result: Any, **metadata) -> dict:
    """
    Create a standardized success response.
    
    Args:
        result: The result data
        **metadata: Additional metadata to include
        
    Returns:
        dict: Standardized success response
    """
    response = {
        "success": True,
        "result": result,
        "timestamp": time.time()
    }
    response.update(metadata)
    return response


def create_error_response(error: str, error_code: str = "UNKNOWN_ERROR", **metadata) -> dict:
    """
    Create a standardized error response.
    
    Args:
        error: Error message
        error_code: Error code identifier
        **metadata: Additional metadata to include
        
    Returns:
        dict: Standardized error response
    """
    response = {
        "success": False,
        "error": error,
        "error_code": error_code,
        "timestamp": time.time()
    }
    response.update(metadata)
    return response


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing or replacing invalid characters.
    
    Args:
        filename: Original filename
        
    Returns:
        str: Sanitized filename
    """
    import re
    
    # Remove or replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove leading/trailing whitespace and dots
    sanitized = sanitized.strip('. ')
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = "unnamed_file"
    
    return sanitized


def truncate_text(text: str, max_length: int = 1000, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if text is truncated
        
    Returns:
        str: Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def format_bytes(bytes_count: int) -> str:
    """
    Format byte count in human-readable format.
    
    Args:
        bytes_count: Number of bytes
        
    Returns:
        str: Human-readable format (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_count < 1024.0:
            return f"{bytes_count:.1f} {unit}"
        bytes_count /= 1024.0
    
    return f"{bytes_count:.1f} PB"


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        str: Human-readable format (e.g., "2m 30s")
    """
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


async def safe_json_loads(data: str, default: Any = None) -> Any:
    """
    Safely parse JSON data with error handling.
    
    Args:
        data: JSON string to parse
        default: Default value to return on error
        
    Returns:
        Parsed JSON data or default value
    """
    try:
        import json
        return json.loads(data)
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning(f"JSON parsing failed: {e}")
        return default


# Export commonly used utilities
__all__ = [
    'retry_async',
    'PerformanceTimer',
    'async_performance_timer',
    'RateLimiter',
    'create_success_response',
    'create_error_response',
    'sanitize_filename',
    'truncate_text',
    'format_bytes',
    'format_duration',
    'safe_json_loads'
]
