from typing import Dict, Type
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.base_capability import ICapability
from lego_framework.exceptions import RegistryError

class Registry:
    def __init__(self):
        self._agents: Dict[str, Type[AgentContract]] = {}
        self._capabilities: Dict[str, Type[ICapability]] = {}

    def register_agent(self, name: str, agent_cls: Type[AgentContract]):
        """Register an agent class by name. Use PascalCase for Agent names (e.g. ResumeParserAgent)."""
        self._agents[name] = agent_cls

    def register_capability(self, interface_name: str, impl_cls: Type[ICapability]):
        """Register a capability implementation or factory. use snake_case for interfaces."""
        self._capabilities[interface_name] = impl_cls

    def resolve_agent(self, name: str) -> Type[AgentContract]:
        if name not in self._agents:
            raise RegistryError(f"Agent '{name}' is not registered.")
        return self._agents[name]

    def resolve_capability(self, interface_name: str) -> Type[ICapability]:
        if interface_name not in self._capabilities:
            raise RegistryError(f"Capability interface '{interface_name}' is not registered.")
        return self._capabilities[interface_name]
