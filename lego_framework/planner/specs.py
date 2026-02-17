from typing import List, Optional
from pydantic import BaseModel

class AgentSpec(BaseModel):
    name: str
    description: str
    provides: List[str]
    requires: List[str]
    deterministic: bool
    cost: str # "low", "medium", "high"
    
AVAILABLE_AGENTS = [
    AgentSpec(
        name="IRCleanerAgent",
        description="Cleans and validates output directories, hashes inputs.",
        provides=["clean_environment", "input_hashes"],
        requires=["input_resume_dir", "jobs_dir"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="ResumeParserAgent",
        description="Extracts structured JSON from raw resume text.",
        provides=["resume_json"],
        requires=["resume_text"],
        deterministic=False,
        cost="medium" 
    ),
    AgentSpec(
        name="JobMatchEvaluator",
        description="Calculates match percentage between resume and job description.",
        provides=["match_percent", "matched_keywords"],
        requires=["resume_json", "job_json"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="ResumeTailorAgent",
        description="Tailors resume JSON content to better match job description.",
        provides=["tailored_json"],
        requires=["resume_json", "job_json", "match_percent"],
        deterministic=False,
        cost="medium"
    ),
    AgentSpec(
        name="JsonStructureGuardAgent",
        description="Validates that tailored JSON matches original structure.",
        provides=["validation_result"],
        requires=["resume_json", "tailored_json"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="ResumeViewModelAgent",
        description="Converts structured JSON into flat View Model for LaTeX.",
        provides=["view_model"],
        requires=["resume_json", "template_id"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="TextFileSaverAgent",
        description="Saves any raw text content to a .txt file. Useful for document conversion.",
        provides=["file_path"],
        requires=["text_content"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="LinkedInFormatterAgent",
        description="Converts resume JSON into an engaging LinkedIn post/summary.",
        provides=["text_content"],
        requires=["resume_json"],
        deterministic=False,
        cost="medium"
    ),
    AgentSpec(
        name="DeepResearchAgent",
        description="Complex topic synthesis. Performs iterative web searches to generate a comprehensive report on multifaceted topics.",
        provides=["report_content"],
        requires=["topic"],
        deterministic=False,
        cost="high"
    ),
    AgentSpec(
        name="WebSearchAgent",
        description="Quick factual search. Finds live data, weather, dates, or specific facts using a simple web search.",
        provides=["search_summary"],
        requires=["query"],
        deterministic=False,
        cost="low"
    ),
    AgentSpec(
        name="ProfileToResumeAgent",
        description="Converts unstructured profile text (e.g. from LinkedInFormatter) into structured Resume JSON for PDF generation.",
        provides=["resume_json", "master_schema_version"],
        requires=["text_content"],
        deterministic=False,
        cost="medium"
    ),
    AgentSpec(
        name="JsonToFileAgent",
        description="Converts resume JSON to formatted text file (TXT, MD, CSV). Ensures all data is preserved.",
        provides=["text_content", "file_path"],
        requires=["resume_json"],
        deterministic=False,
        cost="low"
    ),
    AgentSpec(
        name="TextToPdfAgent",
        description="Converts plain text content to PDF file.",
        provides=["pdf_path"],
        requires=["text_content"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="DocumentExtractAgent",
        description="Extracts raw text content from a PDF file.",
        provides=["text_content", "resume_text"],
        requires=["file_path"],
        deterministic=True,
        cost="low"
    ),
    AgentSpec(
        name="DateTimeAgent",
        description="Retrieves the current date and time. Useful when the user asks for the current time or a timestamp.",
        provides=["current_time", "date_context"],
        requires=[],
        deterministic=True,
        cost="low"
    ),
]
