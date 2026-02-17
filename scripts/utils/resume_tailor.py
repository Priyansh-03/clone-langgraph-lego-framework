#!/usr/bin/env python3
"""
Resume Tailoring Utilities
Tailors resumes for specific jobs and computes match scores
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from lego_framework.core.registry import Registry
from lego_framework.core.context import Context
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.agents import ResumeTailorAgent, ResumeTailorInput
from lego_framework.observability.trace_context import TraceContext


def tailor_resume_for_job(
    resume_data: Dict[str, Any],
    job_description: Dict[str, Any],
    base_dir: str,
    template_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Tailor a resume for a specific job.
    
    Args:
        resume_data: Parsed resume data (in resume_json format)
        job_description: Job description dictionary
        base_dir: Base directory of the project
        template_id: Optional template ID to use
        
    Returns:
        Tailored resume data
    """
    user_id = resume_data.get("identity", {}).get("full_name", "unknown_user")
    
    with TraceContext(
        name="UI: Resume Tailoring",
        user_id=user_id,
        input={"job_title": job_description.get("job_title")}
    ):
        try:
            # Setup framework
            registry = Registry()
            ctx = Context(run_id="tailor-resume", config={}, registry=registry)
            
            # Register capabilities
            llm_provider = OutsparkOpenAIStagingProvider()
            ctx._capability_instances["llm_provider"] = llm_provider
            
            # Calculate match_percent using JobMatchEvaluator if available
            from lego_framework.agents import JobMatchEvaluator, JobMatchEvaluatorInput
            
            match_evaluator = JobMatchEvaluator()
            match_input = JobMatchEvaluatorInput(
                resume_json=resume_data,
                job_json=job_description
            )
            match_output = match_evaluator.run(ctx, match_input)
            match_percent = match_output.match_percent
            
            # Create tailor agent
            tailor_agent = ResumeTailorAgent()
            
            # Prepare input
            tailor_input = ResumeTailorInput(
                resume_json=resume_data,
                job_json=job_description,
                match_percent=match_percent
            )
            
            # Run tailoring
            output = tailor_agent.run(ctx, tailor_input)
            
            return output.tailored_json
            
        except Exception as e:
            print(f"Error tailoring resume: {e}")
            import traceback
            traceback.print_exc()
            # Return original resume data if tailoring fails
            return resume_data


def compute_dummy_score(resume_data: Dict[str, Any], job_description: Dict[str, Any]) -> float:
    """
    Compute a match score between resume and job description.
    
    This is a simplified scoring function. In production, this would
    use more sophisticated matching algorithms.
    
    Args:
        resume_data: Parsed resume data
        job_description: Job description dictionary
        
    Returns:
        Match score between 0.0 and 1.0
    """
    # Simple keyword matching
    job_text = (
        job_description.get("description", "") + " " +
        job_description.get("title", "") + " " +
        " ".join(job_description.get("requirements", []))
    ).lower()
    
    resume_text = json.dumps(resume_data).lower()
    
    # Count matching keywords (simplified)
    job_keywords = set(job_text.split())
    resume_keywords = set(resume_text.split())
    
    if not job_keywords:
        return 0.0
    
    # Compute simple overlap
    overlap = len(job_keywords.intersection(resume_keywords))
    total = len(job_keywords)
    
    score = min(overlap / total if total > 0 else 0.0, 1.0)
    
    # Add some base score to make it more realistic
    base_score = 0.3
    final_score = base_score + (score * 0.7)
    
    return min(final_score, 1.0)

