from typing import Dict, Any, Type, Callable
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.context import Context

def extract_inputs(state: Dict[str, Any], inputs_map: Dict[str, str], context: Context) -> Dict[str, Any]:
    resolved = {}
    
    for target_field, source_path in inputs_map.items():
        value = None
        
        if source_path.startswith("context."):
            key = source_path.split(".", 1)[1]
            if key in context.config:
                value = context.config[key]
            else:
                value = context.get_state(key)
                
        elif source_path.endswith(".output"):
            node_id = source_path.rsplit(".output", 1)[0]
            history = state.get("history", {})
            value = history.get(node_id)
            
        elif ".output." in source_path:
            node_id, remainder = source_path.split(".output.", 1)
            history = state.get("history", {})
            node_output = history.get(node_id)
            
            if node_output and hasattr(node_output, remainder):
                value = getattr(node_output, remainder)
            elif node_output and isinstance(node_output, dict):
                 value = node_output.get(remainder)
        
        else:
            value = source_path
            
        if hasattr(value, "model_dump"):
            value = value.model_dump()
            
        resolved[target_field] = value
        
    return resolved

def make_node_wrapper_with_id(node_id: str, agent_cls: Type[AgentContract], inputs_map: Dict[str, str], registry: Any) -> Callable:
    
    def node_function(state: Dict[str, Any]) -> Dict[str, Any]:
        context = Context.recover(state, registry)
        raw_inputs = extract_inputs(state, inputs_map, context)
        
        agent = agent_cls()
        validated_payload = agent.input_schema(**raw_inputs)
        
        output = agent.run(context, validated_payload)

        
        history = state.get("history", {})
        history[node_id] = output
        
        return {
            "history": history,
            "latest_output": output,
            "__meta__": state.get("__meta__"),
            "shared_memory": context._state
        }
        
    return node_function
