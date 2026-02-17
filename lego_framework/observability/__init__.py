"""
Observability module for Lego Framework.

Provides tracing, monitoring, and observability capabilities using Langfuse.
"""

from lego_framework.observability.langfuse_client import LangfuseClient, get_langfuse_client
from lego_framework.observability.trace_context import TraceContext, SpanContext
from lego_framework.observability.decorators import trace_agent, trace_tool, trace_llm

__all__ = [
    "LangfuseClient",
    "get_langfuse_client",
    "TraceContext",
    "SpanContext",
    "trace_agent",
    "trace_tool",
    "trace_llm",
]
