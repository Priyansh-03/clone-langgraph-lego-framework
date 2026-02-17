"""
Decorators for tracing agents, tools, and LLM calls.
"""

import logging
import time
import functools
from typing import Callable, Any, Optional, Dict
import datetime
import inspect

from lego_framework.observability.langfuse_client import get_langfuse_client
from lego_framework.observability.trace_context import SpanContext

logger = logging.getLogger(__name__)


def trace_agent(func: Callable) -> Callable:
    """
    Decorator to trace agent execution.
    
    Creates a span for the agent execution, capturing inputs, outputs, and errors.
    
    Usage:
        @trace_agent
        def run(self, context, payload):
            # Agent logic
            return output
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        client = get_langfuse_client()
        
        if not client.enabled:
            return func(*args, **kwargs)
        
        # Extract agent name from self if available
        agent_name = "Unknown Agent"
        if args and hasattr(args[0], 'name'):
            agent_name = args[0].name
        elif args and hasattr(args[0], '__class__'):
            agent_name = args[0].__class__.__name__
        
        # Extract input payload
        input_data = None
        if len(args) > 2:  # self, context, payload
            payload = args[2]
            if hasattr(payload, 'model_dump'):
                input_data = payload.model_dump()
            else:
                input_data = str(payload)
        
        with SpanContext(
            name=agent_name,
            input=input_data,
            metadata={"function": func.__name__}
        ) as span_ctx:
            result = func(*args, **kwargs)
            
            # Capture output
            if hasattr(result, 'model_dump'):
                span_ctx.set_output(result.model_dump())
            else:
                span_ctx.set_output(str(result))
            
            return result
    
    return wrapper


def trace_tool(tool_name: Optional[str] = None):
    """
    Decorator to trace tool calls.
    
    Creates a span for the tool execution, capturing inputs, outputs, and errors.
    
    Usage:
        @trace_tool("PDF Extraction")
        def extract_pdf(file_path: str) -> str:
            # Tool logic
            return text
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            client = get_langfuse_client()
            
            if not client.enabled:
                return func(*args, **kwargs)
            
            # Determine tool name
            name = tool_name or func.__name__
            
            # Capture input arguments
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            input_data = dict(bound_args.arguments)
            
            # Remove 'self' if present
            input_data.pop('self', None)
            
            with SpanContext(
                name=f"Tool: {name}",
                input=input_data,
                metadata={"tool_type": "function", "function_name": func.__name__}
            ) as span_ctx:
                result = func(*args, **kwargs)
                span_ctx.set_output(result)
                return result
        
        return wrapper
    return decorator


def trace_llm(
    model_name: Optional[str] = None,
    extract_usage: Optional[Callable] = None,
):
    """
    Decorator to trace LLM calls.
    
    Creates a generation object for the LLM call, capturing prompt, completion,
    tokens, and model information.
    
    Args:
        model_name: Optional model name (will try to extract from response if not provided)
        extract_usage: Optional function to extract usage from response
    
    Usage:
        @trace_llm(model_name="gpt-4")
        def call_llm(prompt: str) -> str:
            # LLM call logic
            return response
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            client = get_langfuse_client()
            
            if not client.enabled:
                return func(*args, **kwargs)
            
            # Capture input (prompt)
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            input_data = dict(bound_args.arguments)
            input_data.pop('self', None)
            
            start_time = datetime.datetime.now()
            result = func(*args, **kwargs)
            end_time = datetime.datetime.now()
            latency_ms = int((end_time - start_time).total_seconds() * 1000)
            
            # Extract model name
            model = model_name
            if not model and hasattr(result, 'model'):
                model = result.model
            elif not model:
                model = "unknown"
            
            # Extract usage
            usage = None
            if extract_usage and callable(extract_usage):
                usage = extract_usage(result)
            elif hasattr(result, 'usage'):
                # OpenAI-style usage
                usage_obj = result.usage
                usage = {
                    "prompt_tokens": getattr(usage_obj, 'prompt_tokens', 0),
                    "completion_tokens": getattr(usage_obj, 'completion_tokens', 0),
                    "total_tokens": getattr(usage_obj, 'total_tokens', 0),
                }
            
            # Extract output
            output_data = None
            if hasattr(result, 'choices') and len(result.choices) > 0:
                # OpenAI-style response
                choice = result.choices[0]
                if hasattr(choice, 'message'):
                    output_data = choice.message.content
                elif hasattr(choice, 'text'):
                    output_data = choice.text
            else:
                output_data = str(result)
            
            # Track generation
            client.track_generation(
                name=f"LLM Call: {func.__name__}",
                model=model,
                input=input_data,
                output=output_data,
                start_time=start_time,
                end_time=end_time,
                usage=usage,
                metadata={
                    "latency_ms": latency_ms,
                    "function": func.__name__,
                }
            )
            
            return result
        
        return wrapper
    return decorator


def trace_async_agent(func: Callable) -> Callable:
    """
    Async version of trace_agent decorator.
    
    Usage:
        @trace_async_agent
        async def run(self, context, payload):
            # Async agent logic
            return output
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        client = get_langfuse_client()
        
        if not client.enabled:
            return await func(*args, **kwargs)
        
        # Extract agent name
        agent_name = "Unknown Agent"
        if args and hasattr(args[0], 'name'):
            agent_name = args[0].name
        elif args and hasattr(args[0], '__class__'):
            agent_name = args[0].__class__.__name__
        
        # Extract input payload
        input_data = None
        if len(args) > 2:
            payload = args[2]
            if hasattr(payload, 'model_dump'):
                input_data = payload.model_dump()
            else:
                input_data = str(payload)
        
        with SpanContext(
            name=agent_name,
            input=input_data,
            metadata={"function": func.__name__, "async": True}
        ) as span_ctx:
            result = await func(*args, **kwargs)
            
            if hasattr(result, 'model_dump'):
                span_ctx.set_output(result.model_dump())
            else:
                span_ctx.set_output(str(result))
            
            return result
    
    return wrapper
