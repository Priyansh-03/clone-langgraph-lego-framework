import json
from typing import List, Dict, Any, Optional

from lego_framework.planner.specs import AgentSpec, AVAILABLE_AGENTS
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider # Using the provider from production pipeline

class PlanningError(Exception):
    pass

class Planner:
    def __init__(self):
        # We use the same provider as the production pipeline for consistency
        self.llm = OutsparkOpenAIStagingProvider() 
        
    def generate_plan(self, user_request: str) -> List[Dict[str, Any]]:
        """
        Generates a JSON execution plan based on user request and available agent specs.
        """
        if not self.llm.health_check():
             raise PlanningError("LLM Provider is not healthy. Check environment variables.")

        # Serialize specs for the prompt
        specs_json = json.dumps([spec.model_dump() for spec in AVAILABLE_AGENTS], indent=2)
        
        system_prompt = (
            "You are an expert AI Planner for the Lego Framework.\n"
            "Your goal is to construct a linear execution plan to satisfy the USER REQUEST.\n"
            "You have access to a set of AGENTS, each with defined 'provides' (outputs) and 'requires' (inputs).\n"
            "\n"
            "RULES:\n"
            "1. Return a JSON list of steps. Each step must be an object with:\n"
            "   - 'agent': Name of the agent to run (MUST match exact name from specs).\n"
            "   - 'inputs': A dictionary mapping the agent's 'requires' fields to available data keys.\n"
            "   - 'reasoning': Brief explanation of why this step is needed.\n"
            "2. Data availability:\n"
            "   - Initial Context provides: 'resume_text' (if extraction done), 'resume_path', 'job_json', 'job_description'.\n"
            "   - Agent outputs are added to the global context with keys matching their 'provides' list.\n"
            "3. Dependency Chain:\n"
            "   - An agent can only run if ALL its 'requires' are satisfied by Initial Context or Previous Steps.\n"
            "   - MANDATORY: If 'resume_json' is required but NOT in Initial Context, you MUST include 'ResumeParserAgent' as the FIRST step.\n"
            "   - SEARCH SELECTION: Use 'WebSearchAgent' for live facts (weather, current info, simple person bios). Use 'DeepResearchAgent' for complex synthesis, deep analysis, or multifaceted reports.\n"
            "4. Do NOT invent new agents. Use ONLY the provided list.\n"
            "5. The output must be valid JSON only. No markdown formatting.\n"
            "6. INPUTS GUIDELINE: The 'inputs' field in the JSON step is for adding new literal values (e.g. specific strings, search queries, topics) that are NOT already in the context. If an agent requires a key (like 'query' or 'topic') that isn't in context, provide it as a literal in 'inputs'.\n"
            "7. ERROR PREVENTION: Never map 'initial' to a dictionary field like 'resume_json' if the initial context only contains 'resume_text'. Always run the parser first.\n"
        )
        
        user_prompt = (
            f"AVAILABLE AGENTS:\n{specs_json}\n\n"
            f"USER REQUEST: \"{user_request}\"\n\n"
            "Generate the execution plan JSON."
        )
        
        try:
            response = self.llm.generate(prompt=user_prompt, system_message=system_prompt)
            clean_json = response.strip()
            if "```json" in clean_json:
                clean_json = clean_json.split("```json")[1].split("```")[0]
            elif "```" in clean_json:
                 clean_json = clean_json.split("```")[1].split("```")[0]
            
            plan = json.loads(clean_json)
            if not isinstance(plan, list):
                raise PlanningError("LLM returned valid JSON but not a list.")
            return plan
            
        except Exception as e:
            raise PlanningError(f"Failed to generate plan: {e}")
