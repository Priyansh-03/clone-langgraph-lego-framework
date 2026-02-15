from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Type, Any
from pydantic import BaseModel
from lego_framework.exceptions import CompatibilityError

InT = TypeVar("InT", bound=BaseModel)
OutT = TypeVar("OutT", bound=BaseModel)

class AgentContract(ABC, Generic[InT, OutT]):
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
    def required_capabilities(self) -> List[str]:
        return []

    @abstractmethod
    def run(self, context: Any, payload: InT) -> OutT:
        pass

    def validate_handshake(self, incoming_schema: Type[BaseModel]) -> bool:
        required_fields = self.input_schema.model_fields.keys()
        incoming_fields = incoming_schema.model_fields.keys()
        
        missing = [f for f in required_fields if f not in incoming_fields]
        
        if missing:
            raise CompatibilityError(
                f"Handshake failed for Agent '{self.name}'. "
                f"Input schema '{self.input_schema.__name__}' requires fields {missing}, "
                f"but incoming schema '{incoming_schema.__name__}' only provides {list(incoming_fields)}."
            )
        return True
