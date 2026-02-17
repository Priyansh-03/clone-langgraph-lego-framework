"""
Context managers for trace and span lifecycle management.
"""

import logging
import time
from typing import Optional, Dict, Any, Callable
from contextlib import contextmanager

from lego_framework.observability.langfuse_client import get_langfuse_client

logger = logging.getLogger(__name__)


class TraceContext:
    """
    Context manager for trace lifecycle.
    
    Automatically creates and ends a trace, ensuring proper cleanup.
    
    Usage:
        with TraceContext("User Request", session_id="123") as trace:
            # Your code here
            pass
    """
    
    def __init__(
        self,
        name: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[list] = None,
        input: Optional[Any] = None,
    ):
        self.name = name
        self.user_id = user_id
        self.session_id = session_id
        self.metadata = metadata or {}
        self.tags = tags or ["source:api"]
        self.input = input
        self.trace = None
        self.client = get_langfuse_client()
    
    def __enter__(self):
        """Start the trace."""
        self.trace = self.client.start_trace(
            name=self.name,
            user_id=self.user_id,
            session_id=self.session_id,
            metadata=self.metadata,
            tags=self.tags,
            input=self.input,
        )
        return self.trace
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End the trace, capturing any errors."""
        if self.trace:
            try:
                if exc_type is not None:
                    # Error occurred
                    error_metadata = {
                        "error_type": exc_type.__name__,
                        "error_message": str(exc_val),
                    }
                    self.trace.update(
                        metadata={**self.metadata, **error_metadata},
                        level="ERROR",
                    )
                else:
                    # Success
                    self.trace.update(level="DEFAULT")
            except Exception as e:
                logger.error(f"Failed to update trace on exit: {e}")
        
        # Don't suppress exceptions
        return False


class SpanContext:
    """
    Context manager for span lifecycle.
    
    Automatically creates and ends a span, ensuring proper cleanup and error handling.
    
    Usage:
        with SpanContext("Agent Name", input={"key": "value"}) as span:
            # Your code here
            result = do_work()
            span.output = result
    """
    
    def __init__(
        self,
        name: str,
        input: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
        parent_span: Optional[Any] = None,
    ):
        self.name = name
        self.input = input
        self.metadata = metadata or {}
        self.parent_span = parent_span
        self.span = None
        self.output = None
        self.start_time = None
        self.client = get_langfuse_client()
    
    def __enter__(self):
        """Start the span."""
        self.start_time = time.perf_counter()
        
        # Capture parent before starting new span (to restore on exit)
        self.previous_span = self.client.get_current_span()
        
        self.span = self.client.start_span(
            name=self.name,
            input=self.input,
            metadata=self.metadata,
            parent_span=self.parent_span,
        )
        
        # Set new span as current
        if self.span:
            self.client.set_current_span(self.span)
            
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End the span, capturing output and any errors."""
        try:
            if self.span:
                try:
                    duration_ms = int((time.perf_counter() - self.start_time) * 1000)
                    
                    # Add duration to metadata
                    final_metadata = {
                        **self.metadata,
                        "duration_ms": duration_ms,
                    }
                    
                    if exc_type is not None:
                        # Error occurred
                        final_metadata["error_type"] = exc_type.__name__
                        final_metadata["error_message"] = str(exc_val)
                        
                        self.client.end_span(
                            self.span,
                            output={"error": str(exc_val)},
                            metadata=final_metadata,
                            level="ERROR",
                            status_message=f"Failed: {exc_val}",
                        )
                    else:
                        # Success
                        self.client.end_span(
                            self.span,
                            output=self.output,
                            metadata=final_metadata,
                            level="DEFAULT",
                        )
                except Exception as e:
                    logger.error(f"Failed to end span: {e}")
        finally:
            # RESTORE PREVIOUS SPAN
            # CRITICAL: Even if error occurs, we must restore context
            self.client.set_current_span(self.previous_span)
        
        # Don't suppress exceptions
        return False
    
    def set_output(self, output: Any):
        """Set the output for this span."""
        self.output = output
    
    def add_metadata(self, key: str, value: Any):
        """Add metadata to the span."""
        self.metadata[key] = value


@contextmanager
def trace_context(
    name: str,
    session_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    input: Optional[Any] = None,
):
    """
    Context manager for creating a trace.
    
    Args:
        name: Name of the trace
        session_id: Optional session identifier
        metadata: Optional metadata dictionary
        input: Optional input data
        
    Yields:
        Trace object
    """
    with TraceContext(name, session_id=session_id, metadata=metadata, input=input) as trace:
        yield trace


@contextmanager
def span_context(
    name: str,
    input: Optional[Any] = None,
    metadata: Optional[Dict[str, Any]] = None,
    parent_span: Optional[Any] = None,
):
    """
    Context manager for creating a span.
    
    Args:
        name: Name of the span
        input: Optional input data
        metadata: Optional metadata dictionary
        parent_span: Optional parent span
        
    Yields:
        SpanContext object
    """
    with SpanContext(name, input=input, metadata=metadata, parent_span=parent_span) as span:
        yield span
def traceable_agent(cls):
    """
    Class decorator that automatically wraps an agent's run method in a SpanContext.
    """
    original_run = cls.run
    
    def wrapped_run(self, context, payload, *args, **kwargs):
        # Use a SpanContext to automatically handle tracing
        # We use the agent's name as the span name
        with SpanContext(
            name=self.name,
            input=payload.model_dump() if hasattr(payload, "model_dump") else str(payload),
            metadata={"agent_class": cls.__name__}
        ) as span:
            try:
                result = original_run(self, context, payload, *args, **kwargs)
                # Set the output for the span
                if hasattr(result, "model_dump"):
                    span.set_output(result.model_dump())
                else:
                    span.set_output(str(result))
                return result
            except Exception as e:
                # SpanContext.__exit__ will handle the error level
                raise e
                
    cls.run = wrapped_run
    return cls
