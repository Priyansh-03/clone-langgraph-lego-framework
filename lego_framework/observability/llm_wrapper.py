"""
LLM provider wrapper for automatic generation tracking.

CRITICAL: This wrapper does NOT hallucinate tokens or cost.
It only logs what the provider actually returns.
"""

import logging
import time
from typing import Any, Optional, Dict, Callable
import functools
from datetime import datetime

from lego_framework.observability.langfuse_client import get_langfuse_client

logger = logging.getLogger(__name__)


class LLMWrapper:
    """
    Production-ready LLM wrapper that tracks generations WITHOUT hallucinating data.
    
    Key principles:
    - Never fake token counts
    - Never calculate cost (let Langfuse handle it)
    - Handle streaming separately
    - Validate all extracted fields
    - Don't modify tool behavior
    """
    
    def __init__(
        self, 
        llm_provider: Any, 
        model_name: Optional[str] = None,
        debug_mode: bool = False
    ):
        """
        Initialize LLM wrapper.
        
        Args:
            llm_provider: The underlying LLM provider instance
            model_name: Optional default model name
            debug_mode: If True, logs raw responses for debugging
        """
        self.llm_provider = llm_provider
        self.default_model = model_name
        self.client = get_langfuse_client()
        self.debug_mode = debug_mode
    
    def __getattr__(self, name: str):
        """
        Proxy attribute access to the underlying provider.
        
        This allows the wrapper to be used as a drop-in replacement.
        """
        attr = getattr(self.llm_provider, name)
        
        # Only wrap known LLM call methods
        if callable(attr) and name in ['generate', 'chat', 'complete', 'invoke', 'call', '__call__']:
            return self._wrap_llm_call(attr, name)
        
        return attr
    
    def _wrap_llm_call(self, method: Callable, method_name: str) -> Callable:
        """
        Wrap an LLM call method to track generations.
        
        CRITICAL: Does not modify return value or behavior.
        """
        @functools.wraps(method)
        def wrapper(*args, **kwargs):
            if not self.client.enabled:
                return method(*args, **kwargs)
            
            # Check if this is a streaming call
            is_streaming = kwargs.get('stream', False)
            
            if is_streaming:
                logger.warning(
                    f"Streaming LLM call detected in {method_name}. "
                    "Token usage may not be available until stream completes. "
                    "Consider implementing custom streaming handler."
                )
                # Don't track streaming calls automatically - too complex
                return method(*args, **kwargs)
            
            # Extract custom name if provided, otherwise use default
            custom_name = kwargs.pop('langfuse_name', f"LLM: {method_name}")
            
            # Extract input (prompt/messages)
            input_data = self._extract_input(args, kwargs)
            
            # Extract model name
            model = kwargs.get('model', self.default_model)
            if not model:
                logger.warning(f"No model name provided for {method_name}")
                model = "unknown"
            
            # Extract model parameters
            model_params = self._extract_model_params(kwargs)
            
            # Execute LLM call
            start_dt = datetime.now()
            start_perf = time.perf_counter()
            
            try:
                result = method(*args, **kwargs)
                end_dt = datetime.now()
                latency_ms = int((time.perf_counter() - start_perf) * 1000)
                
                # Debug: Log raw response structure
                if self.debug_mode:
                    logger.debug(f"Raw LLM response type: {type(result)}")
                    logger.debug(f"Raw LLM response attributes: {dir(result)}")
                
                # Extract output - ONLY what provider returns
                output_data = self._extract_output(result)
                
                # Extract usage - ONLY if provider returns it
                usage = self._extract_usage(result)
                
                if usage is None and self.debug_mode:
                    logger.debug(
                        f"No usage data found in response from {method_name}. "
                        "This is normal for some providers or streaming calls."
                    )
                
                # Track generation with ONLY real data
                generation_kwargs = {
                    "name": custom_name,
                    "model": model,
                    "input": input_data,
                    "output": output_data,
                    "start_time": start_dt,
                    "end_time": end_dt,
                    "model_parameters": model_params,
                    "metadata": {
                        "latency_ms": latency_ms,
                        "provider_type": type(self.llm_provider).__name__,
                    }
                }
                
                # Only add usage if we actually have it
                if usage is not None:
                    generation_kwargs["usage"] = usage
                else:
                    generation_kwargs["metadata"]["usage_unavailable"] = True
                
                self.client.track_generation(**generation_kwargs)
                
                # Return UNMODIFIED result
                return result
                
            except Exception as e:
                end_dt = datetime.now()
                latency_ms = int((time.perf_counter() - start_perf) * 1000)
                
                # Track failed generation
                self.client.track_generation(
                    name=custom_name,
                    model=model,
                    input=input_data,
                    output={"error": str(e)},
                    start_time=start_dt,
                    end_time=end_dt,
                    metadata={
                        "latency_ms": latency_ms,
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "provider_type": type(self.llm_provider).__name__,
                    }
                )
                # Re-raise UNMODIFIED exception
                raise
        
        return wrapper
    
    def _extract_input(self, args: tuple, kwargs: dict) -> Any:
        """
        Extract input/prompt from arguments.
        
        Returns None if not found - never hallucinates.
        """
        # Try common parameter names
        if 'prompt' in kwargs:
            return kwargs['prompt']
        elif 'messages' in kwargs:
            return kwargs['messages']
        elif 'input' in kwargs:
            return kwargs['input']
        elif len(args) > 0:
            # First positional arg is often the prompt
            return args[0]
        
        logger.warning("Could not extract input from LLM call")
        return None
    
    def _extract_output(self, result: Any) -> Any:
        """
        Extract output/completion from result.
        
        CRITICAL: Only extracts what's actually there.
        Never constructs fake responses.
        """
        # OpenAI-style response
        if hasattr(result, 'choices'):
            try:
                if len(result.choices) > 0:
                    choice = result.choices[0]
                    if hasattr(choice, 'message') and hasattr(choice.message, 'content'):
                        return choice.message.content
                    elif hasattr(choice, 'text'):
                        return choice.text
            except (IndexError, AttributeError) as e:
                logger.warning(f"Error extracting output from choices: {e}")
        
        # Anthropic-style response
        if hasattr(result, 'content'):
            return result.content
        
        # Direct text response
        if isinstance(result, str):
            return result
        
        # Pydantic model
        if hasattr(result, 'model_dump'):
            try:
                return result.model_dump()
            except Exception as e:
                logger.warning(f"Error dumping pydantic model: {e}")
        
        # Last resort: string representation
        logger.warning(f"Using string representation for output: {type(result)}")
        return str(result)
    
    def _extract_usage(self, result: Any) -> Optional[Dict[str, int]]:
        """
        Extract token usage from result. Supports both attribute and dictionary access.
        """
        if not hasattr(result, 'usage'):
            return None
        
        usage_obj = result.usage
        if usage_obj is None:
            return None
            
        usage_dict = {}
        
        # Helper to get value from either attribute or dict key
        def get_val(obj, key):
            if isinstance(obj, dict):
                return obj.get(key)
            return getattr(obj, key, None)
        
        p_tokens = get_val(usage_obj, 'prompt_tokens')
        c_tokens = get_val(usage_obj, 'completion_tokens')
        t_tokens = get_val(usage_obj, 'total_tokens')
        
        if p_tokens is not None:
            usage_dict['prompt_tokens'] = int(p_tokens)
        
        if c_tokens is not None:
            usage_dict['completion_tokens'] = int(c_tokens)
            
        if t_tokens is not None:
            usage_dict['total_tokens'] = int(t_tokens)
        elif 'prompt_tokens' in usage_dict and 'completion_tokens' in usage_dict:
            # Fallback for total calculation if missing but components exist
            usage_dict['total_tokens'] = usage_dict['prompt_tokens'] + usage_dict['completion_tokens']
            
        return usage_dict if usage_dict else None
    
    def _extract_model_params(self, kwargs: dict) -> Dict[str, Any]:
        """
        Extract model parameters from kwargs.
        
        Only extracts known parameters that were actually provided.
        """
        param_keys = [
            'temperature', 'max_tokens', 'top_p', 'top_k',
            'frequency_penalty', 'presence_penalty', 
            'stop', 'n', 'stream'
        ]
        return {k: v for k, v in kwargs.items() if k in param_keys}


def wrap_llm_provider(
    provider: Any, 
    model_name: Optional[str] = None,
    debug_mode: bool = False
) -> LLMWrapper:
    """
    Wrap an LLM provider for automatic generation tracking.
    
    IMPORTANT: This wrapper does NOT modify the provider's behavior.
    It only observes and logs to Langfuse.
    
    Args:
        provider: LLM provider instance
        model_name: Optional default model name
        debug_mode: Enable debug logging of raw responses
        
    Returns:
        Wrapped provider (transparent proxy)
        
    Usage:
        # Development: Enable debug mode to see raw responses
        llm = wrap_llm_provider(
            OutsparkOpenAIStagingProvider(), 
            model_name="gpt-4",
            debug_mode=True  # See raw response structure
        )
        
        # Production: Disable debug mode
        llm = wrap_llm_provider(provider, model_name="gpt-4")
        
        # Use exactly as before - behavior unchanged
        response = llm.generate(prompt="Hello")
    """
    return LLMWrapper(provider, model_name, debug_mode)
