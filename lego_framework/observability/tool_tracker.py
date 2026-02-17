"""
Tool call tracking utilities.
"""

import logging
import time
from typing import Any, Optional, Dict, Callable
import functools

from lego_framework.observability.trace_context import SpanContext

logger = logging.getLogger(__name__)


def track_tool_call(
    tool_name: str,
    tool_func: Callable,
    *args,
    **kwargs
) -> Any:
    """
    Track a tool call execution.
    
    Creates a span for the tool call, capturing inputs, outputs, and duration.
    
    Args:
        tool_name: Name of the tool
        tool_func: Tool function to execute
        *args: Positional arguments for the tool
        **kwargs: Keyword arguments for the tool
        
    Returns:
        Tool execution result
        
    Usage:
        result = track_tool_call(
            "PDF Extraction",
            extract_pdf,
            file_path="/path/to/file.pdf"
        )
    """
    # Prepare input data
    input_data = {
        "args": args,
        "kwargs": kwargs,
    }
    
    with SpanContext(
        name=f"Tool: {tool_name}",
        input=input_data,
        metadata={"tool_name": tool_name, "function": tool_func.__name__}
    ) as span_ctx:
        result = tool_func(*args, **kwargs)
        span_ctx.set_output(result)
        return result


def tool_tracker(tool_name: Optional[str] = None):
    """
    Decorator for tracking tool calls.
    
    Args:
        tool_name: Optional tool name (defaults to function name)
        
    Returns:
        Decorator function
        
    Usage:
        @tool_tracker("PDF Reader")
        def read_pdf(file_path: str) -> str:
            # Tool implementation
            return text
    """
    def decorator(func: Callable) -> Callable:
        name = tool_name or func.__name__
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return track_tool_call(name, func, *args, **kwargs)
        
        return wrapper
    return decorator


class ToolTracker:
    """
    Context-aware tool tracker for manual tool tracking.
    
    Usage:
        tracker = ToolTracker("PDF Extraction")
        tracker.start(input={"file_path": "/path/to/file.pdf"})
        try:
            result = extract_pdf(file_path)
            tracker.end(output=result)
        except Exception as e:
            tracker.error(e)
            raise
    """
    
    def __init__(self, tool_name: str):
        self.tool_name = tool_name
        self.span_ctx = None
        self.start_time = None
    
    def start(self, input: Optional[Any] = None, metadata: Optional[Dict[str, Any]] = None):
        """Start tracking the tool call."""
        self.start_time = time.perf_counter()
        self.span_ctx = SpanContext(
            name=f"Tool: {self.tool_name}",
            input=input,
            metadata=metadata or {}
        )
        self.span_ctx.__enter__()
    
    def end(self, output: Optional[Any] = None):
        """End tracking with successful output."""
        if self.span_ctx:
            self.span_ctx.set_output(output)
            self.span_ctx.__exit__(None, None, None)
    
    def error(self, exception: Exception):
        """End tracking with error."""
        if self.span_ctx:
            self.span_ctx.__exit__(type(exception), exception, None)
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is not None:
            self.error(exc_val)
        else:
            self.end()
        return False
