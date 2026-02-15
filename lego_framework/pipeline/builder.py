from typing import Any, Dict, TypedDict, List
from langgraph.graph import StateGraph, END
from lego_framework.core.registry import Registry
from lego_framework.pipeline.schema import PipelineConfig
from lego_framework.pipeline.wrapper import make_node_wrapper_with_id
from lego_framework.exceptions import SchemaMismatchError

class GraphState(TypedDict):
    history: Dict[str, Any]       
    latest_output: Any            
    shared_memory: Dict[str, Any] 
    __meta__: Dict[str, Any]      

def build_pipeline(config: PipelineConfig, registry: Registry) -> Any:
    workflow = StateGraph(GraphState)
    added_nodes = set()
    node_configs = {n.id: n for n in config.nodes}
    
    for node_cfg in config.nodes:
        agent_cls = registry.resolve_agent(node_cfg.agent_id)
        
        node_func = make_node_wrapper_with_id(
            node_id=node_cfg.id,
            agent_cls=agent_cls,
            inputs_map=node_cfg.inputs_map,
            registry=registry
        )
        
        workflow.add_node(node_cfg.id, node_func)
        added_nodes.add(node_cfg.id)
        
    if config.entry_point not in added_nodes:
        raise ValueError(f"Entry point '{config.entry_point}' not found in nodes.")
    workflow.set_entry_point(config.entry_point)
    
    for node_cfg in config.nodes:
        if node_cfg.next_node:
            if node_cfg.next_node not in added_nodes:
                 raise ValueError(f"Node '{node_cfg.id}' points to missing node '{node_cfg.next_node}'.")
            
            target_node_cfg = node_configs[node_cfg.next_node]
            
            source_agent_cls = registry.resolve_agent(node_cfg.agent_id)
            target_agent_cls = registry.resolve_agent(target_node_cfg.agent_id)
            
            # Properties are on instance
            out_schema = source_agent_cls().output_schema
            in_schema = target_agent_cls().input_schema

            
            # If target defines inputs_map, it implies manual wiring (Adapter Pattern)
            # So we skip strict object-level validation.
            if not target_node_cfg.inputs_map:
                if not (out_schema == in_schema or issubclass(out_schema, in_schema)):
                    raise SchemaMismatchError(
                        f"\nSchemaMismatchError:\n"
                        f"Cannot connect {node_cfg.agent_id} -> {target_node_cfg.agent_id}\n"
                        f"Output: {out_schema.__name__}\n"
                        f"Input: {in_schema.__name__}"
                    )
            
            workflow.add_edge(node_cfg.id, node_cfg.next_node)
        else:
            workflow.add_edge(node_cfg.id, END)
            
    return workflow.compile()
