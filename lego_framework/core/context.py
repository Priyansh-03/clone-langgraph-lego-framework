from typing import Any, Dict, Optional, List
from lego_framework.core.base_capability import ICapability
from lego_framework.core.tool_api import ToolApi
from lego_framework.exceptions import InjectionError

class Context:
    def __init__(self, run_id: str, config: Dict[str, Any], registry: Any):
        self.run_id = run_id
        self._config = config
        self._registry = registry
        self._state: Dict[str, Any] = {} 
        self._capability_instances: Dict[str, ICapability] = {}
        self._tool_logs: List[Dict[str, Any]] = []

    def get_capability(self, interface_name: str) -> Any:
        if interface_name in self._capability_instances:
            return self._capability_instances[interface_name]

        try:
            impl_cls = self._registry.resolve_capability(interface_name)
        except Exception as e:
            raise InjectionError(f"Could not resolve capability '{interface_name}': {e}") from e

        try:
            instance = impl_cls()
        except Exception as e:
             raise InjectionError(f"Failed to instantiate capability '{interface_name}': {e}") from e

        # Wrap in ToolApi for schema enforcement and logging
        wrapped_instance = ToolApi(instance, self)
        self._capability_instances[interface_name] = wrapped_instance
        return wrapped_instance

    def log_tool_call(self, entry: Dict[str, Any]):
        """Callback for ToolApi to log calls."""
        self._tool_logs.append(entry)
        # In a real scenario, we might also push this to SessionManager
        print(f"    [ContextLog] {entry['tool']}.{entry['method']} -> {entry['status']}")

    def get_state(self, key: str) -> Optional[Any]:
        return self._state.get(key)

    def set_state(self, key: str, value: Any):
        self._state[key] = value

    def get_state_keys(self) -> list:
        """Returns a list of all keys currently in the context state."""
        return list(self._state.keys())

    @property
    def config(self) -> Dict[str, Any]:
        return self._config.copy()
    
    @classmethod
    def recover(cls, state: Dict[str, Any], registry: Any) -> 'Context':
        meta = state.get("__meta__", {})
        run_id = meta.get("run_id", "unknown_run")
        config = meta.get("config", {})
        
        ctx = cls(run_id, config, registry)
        ctx._state = state.get("shared_memory", {}).copy()
        return ctx
