from typing import Protocol, runtime_checkable, Type, TypeVar, Generic, Any, List
from abc import ABC, abstractmethod
from pydantic import BaseModel, Field

InT = TypeVar("InT", bound=BaseModel)
OutT = TypeVar("OutT", bound=BaseModel)

class ToolPolicy(BaseModel):
    retries: int = Field(default=3, description="Number of retry attempts")
    retry_on: List[str] = Field(
        default=["TransientError"], 
        description="List of exception names to retry on"
    )
    backoff_factor: float = Field(default=2.0, description="Exponential backoff factor")
    timeout_ms: int = Field(default=30000, description="Static timeout in milliseconds")
    use_circuit_breaker: bool = Field(default=True, description="Whether to use a circuit breaker for this tool")

@runtime_checkable
class ICapability(Protocol):
    @property
    def name(self) -> str:
        ...

    def health_check(self) -> bool:
        ...

class BaseCapability(ABC, Generic[InT, OutT]):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def input_schema(self) -> Type[InT]:
        pass

    @property
    @abstractmethod
    def output_schema(self) -> Type[OutT]:
        pass

    @property
    def tool_policy(self) -> ToolPolicy:
        """Default policy for the tool. Can be overridden in subclasses."""
        return ToolPolicy()

    def health_check(self) -> bool:
        return True

    @abstractmethod
    def invoke(self, payload: InT) -> OutT:
        """Standard entry point for capability execution."""
        pass
