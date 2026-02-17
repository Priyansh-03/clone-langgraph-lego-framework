"""
Langfuse client wrapper with singleton pattern and context-aware trace management.

CRITICAL: Ensures exactly ONE root trace per request lifecycle.
"""

import os
import logging
from typing import Optional, Dict, Any
from contextvars import ContextVar

from lego_framework.observability.backends import LangfuseBackend, LocalBackend

logger = logging.getLogger(__name__)

# Context variables for current trace and span
# CRITICAL: These ensure proper parent-child relationships across async calls
_current_trace: ContextVar[Optional[Any]] = ContextVar("current_trace", default=None)
_current_span: ContextVar[Optional[Any]] = ContextVar("current_span", default=None)
_trace_depth: ContextVar[int] = ContextVar("trace_depth", default=0)


class LangfuseClient:
    """
    Singleton Langfuse client with context-aware trace management.
    
    CRITICAL RULES:
    1. Only ONE root trace per request lifecycle
    2. All spans must have a parent trace
    3. Context propagates correctly in async environments
    4. Spans always close (success or error)
    """
    
    _instance: Optional['LangfuseClient'] = None
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.enabled = False
        self.backend = None
        
        # Check explicit backend preference
        backend_type = os.getenv("TRACING_BACKEND", "auto").lower()
        
        if backend_type == "none" or os.getenv("LANGFUSE_ENABLED", "true").lower() == "false":
            logger.info("Tracing disabled")
            self._initialized = True
            return

        # Try Langfuse if requested or auto
        if backend_type in ["auto", "langfuse"]:
            try:
                public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
                secret_key = os.getenv("LANGFUSE_SECRET_KEY")
                host = os.getenv("LANGFUSE_HOST", "http://localhost:3000")
                
                if public_key and secret_key:
                    from langfuse import Langfuse
                    langfuse_client = Langfuse(
                        public_key=public_key,
                        secret_key=secret_key,
                        host=host,
                    )
                    self.backend = LangfuseBackend(langfuse_client)
                    self.enabled = True
                    logger.info(f"Initialized Langfuse tracing. Host: {host}")
                elif backend_type == "langfuse":
                     logger.error("CRITICAL: Langfuse requested but credentials missing. Check .env")
            except ImportError:
                 if backend_type == "langfuse":
                    logger.error("CRITICAL: Langfuse requested but 'langfuse' package not installed.")
            except Exception as e:
                logger.error(f"Failed to initialize Langfuse client: {e}")

        # Point 7: Explicit Fallback to Local if Langfuse failed or Local requested
        if not self.enabled and backend_type in ["auto", "local"]:
            try:
                logger.info("Langfuse unavailable or disabled. Falling back to Local file-based tracing.")
                self.backend = LocalBackend()
                self.enabled = True
            except Exception as e:
                logger.error(f"Failed to initialize Local tracing fallback: {e}")
        
        self._initialized = True
    
    def start_trace(
        self,
        name: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[list] = None,
        input: Optional[Any] = None,
    ) -> Optional[Any]:
        """
        Create a new root trace.
        
        CRITICAL: Only call this ONCE per request lifecycle.
        All other operations should use start_span().
        """
        if not self.enabled or not self.backend:
            return None
        
        # Check if we already have a trace
        existing_trace = _current_trace.get()
        if existing_trace is not None:
            logger.warning(
                f"Attempted to create new root trace '{name}' but trace already exists. "
                "This would create multiple root traces and break hierarchy. "
                "Use start_span() instead for nested operations."
            )
            return existing_trace
        
        try:
            trace = self.backend.start_trace(
                name=name,
                user_id=user_id,
                session_id=session_id,
                metadata=metadata or {},
                tags=tags or [],
                input=input,
            )
            _current_trace.set(trace)
            _trace_depth.set(0)
            logger.debug(f"Started root trace: {name}")
            return trace
        except Exception as e:
            logger.error(f"Failed to start trace: {e}")
            return None
    
    def start_span(
        self,
        name: str,
        input: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
        parent_span: Optional[Any] = None,
    ) -> Optional[Any]:
        """
        Create a new span under the current trace.
        
        CRITICAL: This automatically uses the current span as parent
        to maintain proper hierarchy.
        """
        if not self.enabled or not self.backend:
            return None
        
        trace = _current_trace.get()
        if not trace:
            logger.warning(
                f"No active trace for span: {name}. "
                "Span will not be created. "
                "Ensure start_trace() is called first."
            )
            return None
        
        try:
            # Use provided parent or current span
            parent = parent_span or _current_span.get()
            
            if parent:
                # Create nested span under parent
                span = parent.span(
                    name=name,
                    input=input,
                    metadata=metadata or {},
                )
                logger.debug(f"Started nested span: {name} (under parent)")
            else:
                # Create top-level span under trace
                # Assuming trace object behaves like parent for top-level spans
                span = trace.span(
                    name=name,
                    input=input,
                    metadata=metadata or {},
                )
                logger.debug(f"Started top-level span: {name}")
            
            # Increment depth
            current_depth = _trace_depth.get()
            _trace_depth.set(current_depth + 1)
            
            return span
        except Exception as e:
            logger.error(f"Failed to start span: {e}")
            return None
    
    def end_span(
        self,
        span: Optional[Any],
        output: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
        level: str = "DEFAULT",
        status_message: Optional[str] = None,
    ):
        """
        End a span with output and metadata.
        
        CRITICAL: Always called in finally block to ensure closure.
        """
        if not span:
            return
        
        try:
            # Prepare arguments for end()
            kwargs = {
                "output": output,
                "metadata": metadata,
                "level": level,
                "status_message": status_message,
            }
            # Filter out None values to let backend defaults handle if needed
            # But normally we pass them.
            
            span.end(**kwargs)
            
            # Decrement depth
            current_depth = _trace_depth.get()
            if current_depth > 0:
                _trace_depth.set(current_depth - 1)
            
            logger.debug(f"Ended span: {span.name if hasattr(span, 'name') else 'unknown'}")
        except Exception as e:
            logger.error(f"Failed to end span: {e}")
    
    def track_generation(
        self,
        name: str,
        model: str,
        input: Optional[Any] = None,
        output: Optional[Any] = None,
        start_time: Optional[Any] = None,
        end_time: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
        usage: Optional[Dict[str, int]] = None,
        model_parameters: Optional[Dict[str, Any]] = None,
    ) -> Optional[Any]:
        """
        Track an LLM generation call.
        """
        if not self.enabled or not self.backend:
            return None
        
        trace = _current_trace.get()
        if not trace:
            logger.warning(f"No active trace for generation: {name}")
            return None
        
        try:
            # Get current span as parent
            parent = _current_span.get()
            
            generation_kwargs = {
                "name": name,
                "model": model,
                "input": input,
                "output": output,
                "metadata": metadata or {},
            }
            
            if usage is not None:
                generation_kwargs["usage"] = usage
            
            if model_parameters:
                generation_kwargs["model_parameters"] = model_parameters

            if start_time:
                generation_kwargs["start_time"] = start_time
            if end_time:
                generation_kwargs["end_time"] = end_time
            
            if parent:
                generation = parent.generation(**generation_kwargs)
            else:
                generation = trace.generation(**generation_kwargs)
            
            logger.debug(f"Tracked generation: {name} (model: {model})")
            return generation
        except Exception as e:
            logger.error(f"Failed to track generation: {e}")
            return None
    
    def log_event(
        self,
        name: str,
        input: Optional[Any] = None,
        output: Optional[Any] = None,
        level: str = "DEFAULT",
        status_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[Any]:
        """
        Log an event (e.g., rate limit, warning, non-LLM error) to the current trace or span.
        """
        if not self.enabled or not self.backend:
            return None
            
        trace = _current_trace.get()
        if not trace:
            return None
            
        try:
            parent = _current_span.get()
            
            event_kwargs = {
                "name": name,
                "input": input,
                "output": output,
                "level": level,
                "status_message": status_message,
                "metadata": metadata or {},
            }
            
            if parent:
                # Use parent.event if backend supports it
                if hasattr(parent, 'event'):
                    return parent.event(**event_kwargs)
                return None
            else:
                if hasattr(trace, 'event'):
                    return trace.event(**event_kwargs)
                return None
        except Exception as e:
            logger.error(f"Failed to log event: {e}")
            return None

    def flush(self):
        """Flush all pending traces."""
        if self.enabled and self.backend:
            try:
                self.backend.flush()
                logger.debug("Flushed traces")
            except Exception as e:
                logger.error(f"Failed to flush traces: {e}")
    
    def get_current_trace(self) -> Optional[Any]:
        """Get the current trace from context."""
        return _current_trace.get()
    
    def get_current_span(self) -> Optional[Any]:
        """Get the current span from context."""
        return _current_span.get()
    
    def set_current_span(self, span: Optional[Any]):
        """
        Set the current span in context.
        
        CRITICAL: Used by SpanContext to maintain parent-child relationships.
        """
        _current_span.set(span)
    
    def clear_trace_context(self):
        """
        Clear the trace context.
        
        CRITICAL: Call this after request completes to prevent context leakage.
        """
        _current_trace.set(None)
        _current_span.set(None)
        _trace_depth.set(0)
        logger.debug("Cleared trace context")


# Singleton instance getter
_client_instance: Optional[LangfuseClient] = None

def get_langfuse_client() -> LangfuseClient:
    """Get the singleton Langfuse client instance."""
    global _client_instance
    if _client_instance is None:
        _client_instance = LangfuseClient()
    return _client_instance
