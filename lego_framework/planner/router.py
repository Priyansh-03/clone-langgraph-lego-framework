from typing import Dict, Any, Optional
from lego_framework.lib.llm_provider import LLMProvider
import json

class QueryRouter:
    """
    Routes user queries to either direct agent execution or multi-step planning.
    """
    def __init__(self, llm_provider: LLMProvider, available_agents: list):
        self.llm = llm_provider
        self.available_agents = available_agents
    
    def route(self, user_request: str, context_keys: list) -> Dict[str, Any]:
        """
        Determines if request needs planning or can use direct agent call.
        
        Returns:
            {
                "type": "direct_call" | "multi_step",
                "agent": "AgentName" (if direct_call),
                "reasoning": "explanation"
            }
        """
        # Build agent list for prompt
        agent_list = "\n".join([
            f"- {agent.name}: {agent.description}"
            for agent in self.available_agents
        ])
        
        context_info = f"Available context: {', '.join(context_keys)}" if context_keys and isinstance(context_keys, list) else "No pre-existing context."
        
        system_prompt = (
            "You are a Query Router for an AI Agent Framework. Your goal is to classify user requests into TWO categories:\n\n"
            "1. 'direct_call': A SINGLE, unambiguous operation that maps perfectly to ONE agent AND for which the necessary context is ALREADY AVAILABLE.\n"
            "   - 'Parse my resume' handles raw text -> JSON. If 'resume_text' is in context, this is a direct_call.\n"
            "   - 'Convert this JSON to TXT' is a direct_call IF 'resume_json' is in context.\n"
            "2. 'multi_step': Any request that involves multiple actions, sequence of steps, or if required data is missing.\n"
            "   - 'Make my resume' is multi_step (Parse -> Align -> PDF).\n"
            "   - 'Convert to PDF' is multi_step if starting from raw text (must Parse first).\n"
            "   - Any query containing 'and', 'then', 'also', or multiple verbs is multi_step.\n\n"
            "SEARCH RULES:\n"
            "- Use 'WebSearchAgent' for LIVE DATA, facts, weather, dates, or simple person bios (e.g. 'current temperature in London', 'who is Amitabh Bachchan').\n"
            "- Use 'DeepResearchAgent' for complex topics, market analysis, competitor research, or when a 'comprehensive report' is needed.\n\n"
            "GENERAL RULES:\n"
            "- If the user specifies a sequence ('do X then Y'), it MUST be 'multi_step'.\n"
            "- Check the 'Available context'. If an agent requires 'resume_json' but it's not in context, you CANNOT suggest 'direct_call' for that agent; suggest 'multi_step' instead.\n"
            "- If uncertain, default to 'multi_step'.\n\n"
            "Available Agents & Requirements:\n"
            f"{agent_list}\n\n"
            "Respond ONLY with JSON:\n"
            "{\n"
            '  "type": "direct_call" or "multi_step",\n'
            '  "agent": "AgentName" (only if direct_call, otherwise null),\n'
            '  "detected_intent": "PIPELINE" | "PLANNER" | "FACT_SEARCH",\n'
            '  "normalized_query": "concise, clarified version of the user request",\n'
            '  "reasoning": "brief explanation, mentioning context if relevant"\n'
            "}"
        )
        
        user_prompt = (
            f"User Request: {user_request}\n"
            f"Available context: {', '.join(context_keys) if context_keys and isinstance(context_keys, list) else 'None'}\n\n"
            "Classify this request based on the rules."
        )
        
        response = self.llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Parse JSON response
        json_str = response.strip()
        if "```json" in json_str:
            json_str = json_str.split("```json")[1].split("```")[0]
        elif "```" in json_str:
            json_str = json_str.split("```")[1].split("```")[0]
        
        try:
            routing_decision = json.loads(json_str)
            
            # Post-Classification Validation
            if routing_decision["type"] == "direct_call":
                agent_name = routing_decision.get("agent")
                # Find the spec
                spec = next((a for a in self.available_agents if a.name == agent_name), None)
                if spec:
                    # Check if ALL requirements are in context_keys
                    missing = [req for req in spec.requires if req not in context_keys]
                    if missing:
                        print(f"[ROUTER] Override: Direct call to {agent_name} lacks requirements {missing}. Downgrading to multi_step.")
                        routing_decision["type"] = "multi_step"
                        routing_decision["agent"] = None
                        routing_decision["reasoning"] += f" (Override: Missing context {missing})"

            print(f"\n[ROUTER] Intent: {routing_decision.get('detected_intent', 'UNKNOWN')}")
            print(f"[ROUTER] Normalized Query: {routing_decision.get('normalized_query', user_request)}")
            print(f"[ROUTER] Type: {routing_decision['type']}")
            if routing_decision.get('agent'):
                print(f"[ROUTER] Direct Agent: {routing_decision['agent']}")
            print(f"[ROUTER] Reasoning: {routing_decision['reasoning']}")
            return routing_decision
        except Exception as e:
            # Fallback to multi_step if parsing fails
            print(f"[ROUTER] Routing error or failed to parse decision, defaulting to multi_step: {e}")
            return {
                "type": "multi_step",
                "agent": None,
                "detected_intent": "PLANNER",
                "normalized_query": user_request,
                "reasoning": "Internal routing logic error or parsing failed."
            }
