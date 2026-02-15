from typing import List, Type, Any, Dict, Optional
import json
from pydantic import BaseModel, Field
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.context import Context
# Importing the Existing Lego Block we validated earlier
from lego_framework.examples.resume_tailor.agents import DocumentParseAgent, DocumentArtifact, DocumentParseInput

# --- 1. Schemas ---

class ParsedResumeInput(BaseModel):
    document_id: str
    text: str
    metadata: Dict[str, Any]

class JobDescriptionSchema(BaseModel):
    job_id: str
    title: str
    description: str
    required_skills: List[str]
    optional_skills: List[str] = []

class JobFitInput(BaseModel):
    resume: ParsedResumeInput
    job: JobDescriptionSchema

class JobFitResult(BaseModel):
    job_id: str
    document_id: str
    is_potential_fit: bool
    matched_skills: List[str]
    missing_skills: List[str]
    reasoning: str

# --- 2. The New Agent ---

class JobFitAnalyzerAgent(AgentContract[JobFitInput, JobFitResult]):
    @property
    def name(self) -> str:
        return "job-fit-analyzer-v1"

    @property
    def input_schema(self) -> Type[JobFitInput]:
        return JobFitInput

    @property
    def output_schema(self) -> Type[JobFitResult]:
        return JobFitResult

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm"]

    def run(self, context: Context, payload: JobFitInput) -> JobFitResult:
        llm = context.get_capability("llm")
        
        # Construct Prompt
        prompt = f"""
        You are a hiring assistant. Analyze the fit between the resume and the job.
        
        JOB DETAILS:
        Title: {payload.job.title}
        Requirements: {', '.join(payload.job.required_skills)}
        
        RESUME CONTENT:
        {payload.resume.text}
        
        INSTRUCTIONS:
        1. Compare resume skills/experience vs job requirements.
        2. Decide if this is a 'Potential Fit' (Yes/No).
           - Criteria: Has 50%+ of required skills OR strong relevant experience.
        3. List matched skills and missing skills.
        
        OUTPUT FORMAT:
        Return ONLY valid JSON:
        {{
            "is_potential_fit": bool,
            "matched_skills": [list of strings],
            "missing_skills": [list of strings],
            "reasoning": "string explanation"
        }}
        """
        
        try:
            raw_response = llm.generate(prompt)
            # Basic cleanup for JSON parsing if LLM is chatty
            clean_json = raw_response.strip()
            if "```json" in clean_json:
                clean_json = clean_json.split("```json")[1].split("```")[0]
            elif "{" not in clean_json:
                 raise ValueError("LLM did not return JSON")
            
            data = json.loads(clean_json)
            
            return JobFitResult(
                job_id=payload.job.job_id,
                document_id=payload.resume.document_id,
                is_potential_fit=data.get("is_potential_fit", False),
                matched_skills=data.get("matched_skills", []),
                missing_skills=data.get("missing_skills", []),
                reasoning=data.get("reasoning", "No reasoning provided.")
            )
            
        except Exception as e:
            # Fallback / Error Handling
            return JobFitResult(
                job_id=payload.job.job_id,
                document_id=payload.resume.document_id,
                is_potential_fit=False,
                matched_skills=[],
                missing_skills=[],
                reasoning=f"Analysis Failed: {str(e)}"
            )
