#!/usr/bin/env python3
"""
Multi-User Resume Tailoring System
Processes all users in input_resume/ for all jobs in jobs/job_descriptions.json
Output structure: results/{user}/{job}/
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Core Framework
from lego_framework.core.registry import Registry
from lego_framework.core.context import Context

# Capabilities
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.lib.pdf_reader import PyPDFReader
from lego_framework.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler
from lego_framework.lib.html_capabilities import Jinja2HtmlRenderer

# Agents
from lego_framework.agents import (
    DocumentIngestionAgent, DocumentIngestionInput,
    ResumeParserAgent, ResumeParserInput,
    ResumeTailorAgent, ResumeTailorInput,
    ResumeDiffAgent, ResumeDiffInput,
    ResumeViewModelAgent, ResumeViewModelInput,
    LatexMapperAgent, LatexMapperInput,
    PdfCompilerAgent, PdfCompilerInput
)

# Template rotation
TEMPLATE_ROTATION = ["modern.html", "classic.html", "sidebar.html", "minimal.html", "timeline.html"]

class MockLLMProvider:
    """Mock LLM for testing without API calls."""
    @property
    def name(self) -> str:
        return "mock-llm"
    def health_check(self) -> bool:
        return True
    def generate(self, prompt: str, system_message: str = None, model: str = None) -> str:
        if "SCHEMA:" in prompt:
            return json.dumps({
                "identity": {"FULL_NAME": "Mock User", "FIRST_NAME": "Mock", "LAST_NAME": "User", "TAGLINE": "", "JOB_TITLE": "", "PHOTO_PATH": ""},
                "contact": {"EMAIL": "mock@example.com", "PHONE": "+1234567890", "LOCATION": "", "WEBSITE": "", "LINKEDIN_ID": "LinkedIn", "GITHUB_ID": "GitHub"},
                "summary": {"SUMMARY": "Experienced professional with expertise in relevant technologies.", "ABOUT_ME": ""},
                "experience": {"EXPERIENCE_ENTRIES": [{"title": "Engineer", "company": "Tech Co", "duration": "2020 – 2025", "description": ["Led technical initiatives.", "Improved system performance."]}], "POSITION_ENTRIES": []},
                "education": {"EDUCATION_ENTRIES": [{"degree": "B.S. Computer Science", "university": "University", "duration": "2016 – 2020", "gpa": ""}], "DEGREE": "B.S. Computer Science", "UNIVERSITY": "University"},
                "projects_research": {"PROJECT_ENTRIES": [{"name": "Sample Project", "description": "Built innovative solution.", "url": ""}]},
                "skills": {"TECHNICAL_SKILLS_TAGS": ["Python", "JavaScript", "Docker"], "SKILLS_LIST": "Python, JavaScript, Docker", "LANGUAGES": ""},
                "certifications": {"CERTIFICATION_ENTRIES": ["AWS Certified"]},
                "achievements": {"ACHIEVEMENT_ENTRIES": []}
            })
        if "Tailor the resume content" in prompt:
            return json.dumps({
                "identity": {"FULL_NAME": "Mock User", "FIRST_NAME": "Mock", "LAST_NAME": "User", "TAGLINE": "", "JOB_TITLE": "", "PHOTO_PATH": ""},
                "contact": {"EMAIL": "mock@example.com", "PHONE": "+1234567890", "LOCATION": "", "WEBSITE": "", "LINKEDIN_ID": "LinkedIn", "GITHUB_ID": "GitHub"},
                "summary": {"SUMMARY": "Experienced professional with strong background in job-relevant technologies and frameworks.", "ABOUT_ME": ""},
                "experience": {"EXPERIENCE_ENTRIES": [{"title": "Engineer", "company": "Tech Co", "duration": "2020 – 2025", "description": ["Led technical initiatives using modern frameworks and best practices.", "Improved system performance and scalability."]}], "POSITION_ENTRIES": []},
                "education": {"EDUCATION_ENTRIES": [{"degree": "B.S. Computer Science", "university": "University", "duration": "2016 – 2020", "gpa": ""}], "DEGREE": "B.S. Computer Science", "UNIVERSITY": "University"},
                "projects_research": {"PROJECT_ENTRIES": [{"name": "Sample Project", "description": "Built innovative solution using cutting-edge technology.", "url": ""}]},
                "skills": {"TECHNICAL_SKILLS_TAGS": ["Python", "JavaScript", "Docker", "Kubernetes", "React"], "SKILLS_LIST": "Python, JavaScript, Docker, Kubernetes, React", "LANGUAGES": ""},
                "certifications": {"CERTIFICATION_ENTRIES": ["AWS Certified"]},
                "achievements": {"ACHIEVEMENT_ENTRIES": []}
            })
        return "{}"

def process_user_for_all_jobs(user_id: str, resume_path: str, jobs_list: List[Dict], 
                               ctx: Context, use_mock: bool = False) -> Dict:
    """
    Process a single user's resume for all jobs.
    
    Returns metadata for dashboard.
    """
    print(f"\n{'='*80}")
    print(f"PROCESSING USER: {user_id}")
    print(f"{'='*80}")
    
    user_data = {
        "id": user_id,
        "name": user_id.replace("_", " ").title(),
        "resume_path": resume_path,
        "data/input/jobs": []
    }
    
    # STEP 1: Ingestion
    print(f"\n[1/2] Extracting text from {resume_path}...")
    ingestion_agent = DocumentIngestionAgent()
    ingest_output = ingestion_agent.run(ctx, DocumentIngestionInput(file_path=resume_path))
    resume_text = ingest_output.resume_text
    
    # STEP 2: Parsing
    print(f"[2/2] Parsing resume into structured JSON...")
    parser_agent = ResumeParserAgent()
    parse_output = parser_agent.run(ctx, ResumeParserInput(resume_text=resume_text))
    original_json = parse_output.resume_json
    
    # Save original
    user_dir = Path("data/output/results") / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    with open(user_dir / "original.json", "w") as f:
        json.dump(original_json, f, indent=2)
    
    # Process each job
    html_renderer = ctx.get_capability("html_renderer")
    
    for job_idx, job in enumerate(jobs_list, 1):
        job_id = f"job{job_idx}"
        job_title = job.get("job_title", f"Job {job_idx}")
        job_desc = job.get("job_description", "")
        
        print(f"\n  [{job_id.upper()}] Processing: {job_title}")
        
        # Create job directory
        job_dir = user_dir / job_id
        job_dir.mkdir(exist_ok=True)
        
        # Tailoring
        print(f"    → Tailoring resume...")
        tailor_agent = ResumeTailorAgent()
        tailor_output = tailor_agent.run(ctx, ResumeTailorInput(
            resume_json=original_json,
            job_description=job_desc
        ))
        tailored_json = tailor_output.tailored_json
        
        with open(job_dir / "tailored.json", "w") as f:
            json.dump(tailored_json, f, indent=2)
        
        # Diff
        print(f"    → Generating diff report...")
        diff_agent = ResumeDiffAgent()
        diff_output = diff_agent.run(ctx, ResumeDiffInput(
            original_json=original_json,
            tailored_json=tailored_json
        ))
        with open(job_dir / "diff.md", "w") as f:
            f.write(diff_output.diff_md)
        
        # HTML Resume
        template = TEMPLATE_ROTATION[job_idx % len(TEMPLATE_ROTATION)]
        print(f"    → Rendering HTML ({template.replace('.html', '')})...")
        html_content = html_renderer.render(template, tailored_json)
        with open(job_dir / "resume.html", "w") as f:
            f.write(html_content)
        
        # Add to user data
        user_data["data/input/jobs"].append({
            "id": job_id,
            "title": job_title,
            "template": template.replace(".html", ""),
            "files": {
                "html": str(job_dir / "resume.html"),
                "diff": str(job_dir / "diff.md"),
                "json": str(job_dir / "tailored.json")
            }
        })
    
    print(f"\n  ✓ Completed {len(jobs_list)} jobs for {user_id}")
    return user_data

def main(use_mock: bool = False):
    """Main entry point for multi-user processing."""
    print("="*80)
    print(f"MULTI-USER RESUME TAILORING SYSTEM {'(MOCK MODE)' if use_mock else ''}")
    print("="*80)
    
    # Setup
    load_dotenv()
    registry = Registry()
    
    # Register agents
    registry.register_agent("DocumentIngestionAgent", DocumentIngestionAgent)
    registry.register_agent("ResumeParserAgent", ResumeParserAgent)
    registry.register_agent("ResumeTailorAgent", ResumeTailorAgent)
    registry.register_agent("ResumeDiffAgent", ResumeDiffAgent)
    
    # Register capabilities
    llm_p = MockLLMProvider if use_mock else OutsparkOpenAIStagingProvider
    registry.register_capability("llm_provider", llm_p)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("html_renderer", Jinja2HtmlRenderer)
    
    ctx = Context(run_id=f"multi-user-{int(time.time())}", config={}, registry=registry)
    
    # Instantiate capabilities via context (Registry Pattern)
    ctx.get_capability("llm_provider")
    ctx.get_capability("pdf_reader")
    ctx.get_capability("html_renderer")
    
    # Load jobs
    jobs_file = Path("jobs/job_descriptions.json")
    if not jobs_file.exists():
        print(f"\nError: {jobs_file} not found!")
        print("Please create this file with job descriptions.")
        return
    
    with open(jobs_file, 'r') as f:
        jobs_data = json.load(f)
        jobs_list = jobs_data if isinstance(jobs_data, list) else [jobs_data]
    
    print(f"\nFound {len(jobs_list)} job description(s)")
    
    # Find all users
    input_dir = Path("data/input/resumes")
    if not input_dir.exists():
        print(f"\nError: {input_dir} directory not found!")
        return
    
    user_resumes = list(input_dir.glob("*.pdf"))
    if not user_resumes:
        print(f"\nError: No PDF files found in {input_dir}")
        return
    
    print(f"Found {len(user_resumes)} user resume(s)")
    
    # Process all users
    dashboard_data = {
        "users": [],
        "stats": {
            "total_users": len(user_resumes),
            "total_jobs": len(jobs_list),
            "total_resumes": len(user_resumes) * len(jobs_list)
        }
    }
    
    for resume_path in user_resumes:
        user_id = resume_path.stem
        user_data = process_user_for_all_jobs(
            user_id, str(resume_path), jobs_list, ctx, use_mock
        )
        dashboard_data["users"].append(user_data)
    
    # Save dashboard data
    with open("results/dashboard_data.json", "w") as f:
        json.dump(dashboard_data, f, indent=2)
    
    print(f"\n{'='*80}")
    print("✓ ALL USERS PROCESSED SUCCESSFULLY!")
    print(f"Total: {dashboard_data['stats']['total_users']} users × "
          f"{dashboard_data['stats']['total_jobs']} jobs = "
          f"{dashboard_data['stats']['total_resumes']} tailored resumes")
    print(f"\nDashboard data saved to: results/dashboard_data.json")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Process all users for all jobs")
    parser.add_argument("--mock", action="store_true", help="Use mock LLM")
    args = parser.parse_args()
    
    main(use_mock=args.mock)
