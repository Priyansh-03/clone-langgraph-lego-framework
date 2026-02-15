from typing import List, Dict, Any, Set
from lego_framework.planner.specs import AVAILABLE_AGENTS, AgentSpec

class ValidationMessage:
    def __init__(self, step_idx: int, message: str, is_error: bool = True):
        self.step_idx = step_idx
        self.message = message
        self.is_error = is_error
    
    def __repr__(self):
        return f"{'ERROR' if self.is_error else 'WARN'} (Step {self.step_idx}): {self.message}"

class PlanValidator:
    def __init__(self):
        self.agent_map = {spec.name: spec for spec in AVAILABLE_AGENTS}

    def validate(self, plan: List[Dict[str, Any]], initial_context_keys: Set[str]) -> List[ValidationMessage]:
        """
        Validates the plan for:
        1. Agent existence.
        2. Input availability (data dependency).
        3. Capability satisfaction.
        """
        messages = []
        available_data = initial_context_keys.copy()
        
        for idx, step in enumerate(plan):
            agent_name = step.get("agent")
            
            # 1. Check Agent Existence
            if not agent_name:
                messages.append(ValidationMessage(idx, "Step missing 'agent' field."))
                continue
                
            if agent_name not in self.agent_map:
                messages.append(ValidationMessage(idx, f"Agent '{agent_name}' not found in registry."))
                continue
                
            spec = self.agent_map[agent_name]
            
            # 2. Check Requirements
            # We assume inputs are implicit based on available data for this simplified validation
            # Or explicit if the plan provides mapping.
            # Let's be strict: Does the context have what the agent needs?
            
            missing_reqs = []
            for req in spec.requires:
                # Check if requirement matches any available data key
                # Simple string matching for now
                if req not in available_data and req not in step.get("inputs", {}):
                     missing_reqs.append(req)
            
            if missing_reqs:
                messages.append(ValidationMessage(idx, f"Agent '{agent_name}' requires inputs {missing_reqs} which are not yet available."))
            
            # 3. Simulate Agent Execution (add outputs to available data)
            for prov in spec.provides:
                available_data.add(prov)
                
        return messages
