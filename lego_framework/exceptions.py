class LegoAIError(Exception):
    pass

class ConfigurationError(LegoAIError):
    pass

class CompatibilityError(LegoAIError):
    pass

class RegistryError(LegoAIError):
    pass

class InjectionError(LegoAIError):
    pass

class SchemaMismatchError(LegoAIError):
    pass

class ValidationError(LegoAIError):
    pass

# --- Phase 2: Reliability & Survivability ---

class TransientError(LegoAIError):
    """Errors that might succeed if retried (e.g. Rate Limit, Timeout, Network)."""
    pass

class DeterministicError(LegoAIError):
    """Errors that will always fail with the same input (e.g. Invalid Schema, Logic Bug)."""
    pass

class UserError(LegoAIError):
    """Errors caused by invalid user input or configuration."""
    pass

class ActionStatus:
    SUCCESS = "success"
    ERROR = "error"
    TOOL_FAILED = "tool_failed"
    TOOL_TIMEOUT = "tool_timeout"
    TOOL_SKIPPED = "tool_skipped"
    AGENT_ABORTED = "agent_aborted"
    PLAN_INVALID = "plan_invalid"
    CIRCUIT_OPEN = "circuit_open"
