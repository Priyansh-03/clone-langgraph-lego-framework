import time
import functools
import logging
from typing import Any, Dict, Type, Optional, List
from pydantic import BaseModel, ValidationError
import tenacity
from lego_framework.core.base_capability import BaseCapability, ICapability, ToolPolicy
from lego_framework.exceptions import (
    ValidationError as LegoValidationError,
    TransientError,
    DeterministicError,
    UserError,
    ActionStatus
)

logger = logging.getLogger(__name__)

class ToolApi:
    """
    A wrapper around a Capability that provides:
    1. Schema enforcement (Pydantic).
    2. Unified entry point (invoke/run).
    3. Automatic logging (integrated with SessionManager via context).
    4. Reliability (Retries via Tenacity + Circuit Breaker).
    """
    def __init__(self, capability: Any, context: Any = None):
        self._capability = capability
        self._context = context
        self._name = capability.name if hasattr(capability, 'name') else "unknown_tool"
        
        # Phase 2: Reliability State
        self._policy = capability.tool_policy if hasattr(capability, 'tool_policy') else ToolPolicy()
        self._consecutive_failures = 0
        self._circuit_open = False
        self._last_failure_time = 0
        self._failure_threshold = 5 # Open circuit after 5 consecutive failures
        self._reset_timeout = 60 # Reset circuit after 60 seconds

    def __getattr__(self, name: str):
        attr = getattr(self._capability, name)
        if callable(attr):
            @functools.wraps(attr)
            def wrapped(*args, **kwargs):
                return self._execute_with_logging(name, attr, *args, **kwargs)
            return wrapped
        return attr

    def _execute_with_logging(self, method_name: str, func, *args, **kwargs):
        start_time = time.time()
        status = ActionStatus.SUCCESS
        error_msg = None
        result = None
        
        # 1. Circuit Breaker Check
        if self._circuit_open:
            if time.time() - self._last_failure_time > self._reset_timeout:
                logger.info(f"Circuit for tool {self._name} resetting (timeout passed).")
                self._circuit_open = False
                self._consecutive_failures = 0
            else:
                status = ActionStatus.CIRCUIT_OPEN
                error_msg = f"Circuit is OPEN for tool {self._name}."
                self._log_call(method_name, args[0] if args else kwargs, None, 0, status, error_msg)
                raise TransientError(error_msg)

        # Determine payload for logging
        payload = args[0] if args else kwargs
        
        try:
            # 2. Schema Validation (Input)
            if method_name == "invoke" and isinstance(self._capability, BaseCapability):
                input_schema = self._capability.input_schema
                if not isinstance(payload, input_schema):
                    try:
                        payload = input_schema.model_validate(payload)
                        if args:
                            args = (payload,) + args[1:]
                        else:
                            kwargs[next(iter(kwargs))] = payload
                    except ValidationError as e:
                        status = ActionStatus.PLAN_INVALID
                        error_msg = str(e)
                        raise DeterministicError(f"Input validation failed: {e}")

            # 3. Execution with Retries
            result = self._run_with_retry(func, *args, **kwargs)

            # 4. Schema Validation (Output)
            if method_name == "invoke" and isinstance(self._capability, BaseCapability):
                output_schema = self._capability.output_schema
                if not isinstance(result, output_schema):
                    try:
                        result = output_schema.model_validate(result)
                    except ValidationError as e:
                        status = ActionStatus.TOOL_FAILED
                        error_msg = f"Output validation failed: {e}"
                        raise DeterministicError(error_msg)

            # Reset circuit on success
            self._consecutive_failures = 0
            return result

        except Exception as e:
            # Error classification and status mapping
            if isinstance(e, DeterministicError):
                status = ActionStatus.PLAN_INVALID
            elif "timeout" in str(e).lower():
                status = ActionStatus.TOOL_TIMEOUT
            else:
                status = ActionStatus.TOOL_FAILED

            error_msg = str(e)
            
            # Update Circuit Breaker state
            self._consecutive_failures += 1
            if self._consecutive_failures >= self._failure_threshold:
                self._circuit_open = True
                self._last_failure_time = time.time()
                logger.warning(f"Circuit for tool {self._name} is now OPEN.")
            
            raise
        finally:
            duration_ms = (time.time() - start_time) * 1000
            self._log_call(method_name, payload, result, duration_ms, status, error_msg)

    def _run_with_retry(self, func, *args, **kwargs):
        """Internal helper to apply Tenacity retry logic to the core function call."""
        if self._policy.retries <= 0:
            return func(*args, **kwargs)

        # Map retryable exception names to actual classes
        import lego_framework.exceptions as lego_exc
        retry_classes = []
        for name in self._policy.retry_on:
            cls = getattr(lego_exc, name, None)
            if cls:
                retry_classes.append(cls)
        
        if not retry_classes:
            retry_classes = [lego_exc.TransientError]

        retryer = tenacity.Retrying(
            stop=tenacity.stop_after_attempt(self._policy.retries + 1),
            wait=tenacity.wait_exponential(multiplier=1, min=1, max=10),
            retry=tenacity.retry_if_exception_type(tuple(retry_classes)),
            reraise=True,
            before_sleep=lambda retry_state: logger.info(
                f"Retrying tool {self._name} (attempt {retry_state.attempt_number})..."
            )
        )
        return retryer(func, *args, **kwargs)

    def _log_call(self, method_name: str, input_data: Any, output_data: Any, duration_ms: float, status: str, error: Optional[str]):
        if not self._context:
            return

        log_entry = {
            "timestamp": time.time(),
            "tool": self._name,
            "method": method_name,
            "input": self._serialize(input_data),
            "output": self._serialize(output_data),
            "duration_ms": duration_ms,
            "status": status,
            "error": error
        }
        
        if hasattr(self._context, "log_tool_call"):
            self._context.log_tool_call(log_entry)
        else:
            print(f"[ToolLog] {self._name}.{method_name} | {status} | {duration_ms:.2f}ms")

    def _serialize(self, data: Any) -> Any:
        if isinstance(data, BaseModel):
            return data.model_dump()
        if isinstance(data, (dict, list, str, int, float, bool, type(None))):
            return data
        return str(data)
