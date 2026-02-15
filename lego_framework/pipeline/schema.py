from typing import List, Dict, Optional
from pydantic import BaseModel, Field

class PipelineNodeConfig(BaseModel):
    id: str = Field(..., description="Unique identifier for this node in the graph")
    agent_id: str = Field(..., description="ID of the Agent in the Registry")
    inputs_map: Dict[str, str] = Field(default_factory=dict)
    next_node: Optional[str] = None 

class PipelineConfig(BaseModel):
    name: str
    nodes: List[PipelineNodeConfig]
    entry_point: str
