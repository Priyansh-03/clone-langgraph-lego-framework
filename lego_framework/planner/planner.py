import json
from typing import List, Dict, Any, Optional

from lego_framework.planner.specs import AgentSpec, AVAILABLE_AGENTS
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider # Using the provider from production pipeline

class PlanningError(Exception):
    pass

class Planner:
    def __init__(self, llm_provider: Optional[Any] = None):
        # Use provided LLM (for tracing) or fallback to default
        self.llm = llm_provider or OutsparkOpenAIStagingProvider() 
        
    def generate_plan(self, user_request: str) -> List[Dict[str, Any]]:
        """
        Generates a JSON execution plan based on user request and available agent specs.
        """
        if not self.llm.health_check():
             raise PlanningError("LLM Provider is not healthy. Check environment variables.")

        # Serialize specs for the prompt
        specs_json = json.dumps([spec.model_dump() for spec in AVAILABLE_AGENTS], indent=2)
        
        from datetime import datetime
        now = datetime.now().strftime("%A, %B %d, %Y %I:%M %p")
        
        system_prompt = (
            f"Current Datetime: {now}\n\n"
            "You are an expert AI Planner for the Lego Framework.\n"
            "Your goal is to construct a linear execution plan to satisfy the USER REQUEST.\n"
            "You have access to a set of AGENTS, each with defined 'provides' (outputs) and 'requires' (inputs).\n"
            "CRITICAL: You MUST select agents to perform the actual work. However, if you already have a value in context (like the current time) and an agent needs it as input, you can pass it directly. Use 'DateTimeAgent' if you need a fresh timestamp or if the user explicitly asks for time as a separate step in a plan.\n"
            "\n"
            "RULES:\n"
            "1. Return a JSON list of steps. Each step must be an object with:\n"
            "   - 'agent': Name of the agent to run (MUST match exact name from specs).\n"
            "   - 'inputs': A dictionary mapping the agent's 'requires' fields to available data keys or literal values (e.g. search queries).\n"
            "   - 'reasoning': Brief explanation of why this step is needed.\n"
            "2. DECOMPOSITION (CRITICAL):\n"
            "   - If a request has multiple parts (e.g., 'Do A and then B' or 'Give me news and time'), you MUST create a step for EACH part.\n"
            "   - Example: For 'Find news and tell me the time', Step 1 = WebSearchAgent (query='latest news'), Step 2 = DateTimeAgent.\n"
            "3. STRICTURE REGARDING AGENT SCOPE:\n"
            "   - Do NOT use an agent if its description does not match the task context.\n"
            "   - ResumeParserAgent: Use ONLY for extracting structural data from RESUMES.\n"
            "4. Data availability:\n"
            "   - Initial Context provides: 'resume_text', 'resume_path', 'job_json', 'job_description', 'file_path'.\n"
            "   - Agent outputs are added to the global context with keys matching their 'provides' list.\n"
            "5. FILE CONVERSIONS:\n"
            "   - If the user asks for a 'PDF', use 'JsonToFileAgent' (to format) -> 'TextToPdfAgent' (to generate PDF).\n"
            "6. SEARCH SELECTION:\n"
            "   - Use 'WebSearchAgent' for live facts (weather, current info, simple news).\n"
            "   - Use 'DeepResearchAgent' for complex synthesis or multifaceted reports.\n"
            "7. The output must be valid JSON only. No markdown formatting.\n"
            "8. MANDATORY: You MUST produce at least one step if the request asks for an action covered by an agent.\n"
        )
        
        user_prompt = (
            f"AVAILABLE AGENTS:\n{specs_json}\n\n"
            f"USER REQUEST: \"{user_request}\"\n"
            f"CURRENT TIME: {now}\n\n"
            "Generate the execution plan JSON."
        )
        
        try:
            response = self.llm.generate(prompt=user_prompt, system_message=system_prompt, langfuse_name="LLM")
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
