from typing import Dict, Any, Optional
from lego_framework.lib.llm_provider import LLMProvider
import json

class QueryRouter:
    """
    Routes user queries to either direct agent execution or multi-step planning.
    """
    def __init__(self, llm_provider: LLMProvider, available_agents: list, datetime_provider: Any = None):
        self.llm = llm_provider
        self.available_agents = available_agents
        self.datetime_provider = datetime_provider
    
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
        
        
        if self.datetime_provider:
            now = self.datetime_provider.get_now()
        else:
            from datetime import datetime
            now = datetime.now().strftime("%A, %B %d, %Y %I:%M %p")
        
        system_prompt = (
            f"Current Datetime: {now}\n\n"
            "You are 'The Face' - the intelligent entry point and gatekeeper for the Lego Framework.\n"
            "Your goal is to handle user requests with speed, safety, and precision.\n\n"
            "SAFETY & PRIVACY RULES (CRITICAL):\n"
            "- If the request is harmful, toxic, or asks for illegal actions, use type='response' and politely decline.\n"
            "- NEVER pass sensitive personal identifiers (SSNs, full addresses) to the Planner. Sanitze them (e.g., replace with '[PII]').\n\n"
            "ROUTING CATEGORIES:\n"
            "1. 'response': Use this for CHATBOT MODE or IMMEDIATE ANSWERS. If the request is a greeting, a simple question you can answer yourself (including the 'Current Datetime' provided below), or a small task you can perform directly (like a simple calculation or formatting), answer it directly.\n"
            "2. 'direct_call': A SINGLE tool operation. If the user request maps perfectly to ONE agent AND you can extract the required inputs. DO NOT use this if you can answer it yourself using the information in this prompt (like the current time).\n"
            "3. 'multi_step': Use this for any task that requires more than one step, or contains MULTIPLE distinct questions (e.g., 'What is the news and what is the time?'). REWRITE the user request into a 'refined_query' that is clear and sequential.\n\n"
            "IMMEDIATE RESPONSE RULE:\n"
            "- If the user asks for the current time, date, or day, you MUST answer it directly in the 'response' field and set type='response'. Do NOT route to DateTimeAgent for these simple cases.\n\n"
            "COMPOUND QUERY RULE:\n"
            "- If the user asks for two things (e.g., 'search for X and Y' or 'do A and then B'), you MUST use 'multi_step'.\n\n"
            "REFINEMENT RULES (PATH PRESERVATION):\n"
            "- CRITICAL: When rewriting a query into 'refined_query', you MUST preserve all file paths and filenames EXACTLY as provided. Do NOT shorten 'data/input/resumes/my.pdf' to 'resumes/my.pdf'.\n"
            "- Preserve all version numbers, specific dates, and technical identifiers.\n\n"
            "SEARCH RULES:\n"
            "- Use 'WebSearchAgent' for LIVE DATA. If the user asks for news or facts, this is usually a 'direct_call' where you provide the 'query' input.\n\n"
            "Available Agents & Requirements:\n"
            f"{agent_list}\n\n"
            "Respond ONLY with JSON:\n"
            "{\n"
            '  "type": "response" | "direct_call" | "multi_step",\n'
            '  "response": "Your direct chat response (only if type=response)",\n'
            '  "agent": "AgentName" (only if direct_call),\n'
            '  "inputs": {"arg_name": "value"} (only if direct_call),\n'
            '  "refined_query": "A sanitized, optimized version of the request for the Planner (only if multi_step)",\n'
            '  "detected_intent": "CHAT" | "PIPELINE" | "FACT_SEARCH",\n'
            '  "reasoning": "brief explanation"\n'
            "}"
        )
        
        user_prompt = (
            f"User Request: {user_request}\n"
            f"Available context: {', '.join(context_keys) if context_keys and isinstance(context_keys, list) else 'None'}\n"
            f"Current Time: {now}\n\n"
            "Decide the best route and response."
        )
        
        response = self.llm.generate(prompt=user_prompt, system_message=system_prompt, langfuse_name="LLM")
        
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
                    # Check if ALL requirements are in context_keys OR provided in routing_decision["inputs"]
                    provided_inputs = routing_decision.get("inputs", {})
                    missing = [
                        req for req in spec.requires 
                        if req not in context_keys and req not in provided_inputs
                    ]
                    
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
