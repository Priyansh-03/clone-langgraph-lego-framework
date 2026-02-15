import os
import json
import time
from typing import List, Type, Dict, Optional, Any
from pathlib import Path
from dotenv import load_dotenv

# Core Lego Primitives
from lego_framework.core.registry import Registry
from lego_framework.core.context import Context

# Capabilities
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.lib.pdf_reader import PyPDFReader
from lego_framework.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler
from lego_framework.lib.html_capabilities import Jinja2HtmlRenderer, get_best_html_converter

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

class MockLLMProvider:
    @property
    def name(self) -> str:
        return "mock-llm"
    def health_check(self) -> bool:
        return True
    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        if "SCHEMA:" in prompt:
            # Return full realistic parsed JSON structure
            return json.dumps({
                "identity": {
                    "FULL_NAME": "PRIYANSH SRIVASTAVA",
                    "FIRST_NAME": "PRIYANSH",
                    "LAST_NAME": "SRIVASTAVA",
                    "TAGLINE": "",
                    "JOB_TITLE": "",
                    "PHOTO_PATH": ""
                },
                "contact": {
                    "EMAIL": "priyansh.sriv03@gmail.com",
                    "PHONE": "+91 8423989855",
                    "LOCATION": "",
                    "WEBSITE": "",
                    "LINKEDIN_ID": "LinkedIn",
                    "GITHUB_ID": "GitHub"
                },
                "summary": {
                    "SUMMARY": "Aspiring AI Engineer skilled in backend development and integrating LLMs.",
                    "ABOUT_ME": ""
                },
                "experience": {
                    "EXPERIENCE_ENTRIES": [
                        {
                            "title": "AI Engineer Intern",
                            "company": "Splendid Infotech",
                            "duration": "May 2025 – Nov 2025",
                            "description": ["Engineered automated Meta Ads tool.", "Designed Power BI dashboards."]
                        }
                    ],
                    "POSITION_ENTRIES": []
                },
                "education": {
                    "EDUCATION_ENTRIES": [
                        {
                            "degree": "B.Tech – Computer Science & AI/ML",
                            "university": "PSIT, Kanpur",
                            "duration": "2021 – 2025",
                            "gpa": ""
                        }
                    ],
                    "DEGREE": "B.Tech – Computer Science & AI/ML",
                    "UNIVERSITY": "PSIT, Kanpur"
                },
                "projects_research": {
                    "PROJECT_ENTRIES": [
                        {
                            "name": "R.A.D.H.A.",
                            "description": "Built AI assistant with real-time conversations.",
                            "url": ""
                        }
                    ]
                },
                "skills": {
                    "TECHNICAL_SKILLS_TAGS": ["Python", "C", "Flutter", "Docker"],
                    "SKILLS_LIST": "Python, C, Flutter, Docker",
                    "LANGUAGES": ""
                },
                "certifications": {
                    "CERTIFICATION_ENTRIES": ["Microsoft AI Engineer Certification (AI-102) – In progress, 2025"]
                },
                "achievements": {
                    "ACHIEVEMENT_ENTRIES": []
                }
            })
        if "Tailor the resume content" in prompt:
            # Return tailored version maintaining ALL fields
            return json.dumps({
                "identity": {
                    "FULL_NAME": "PRIYANSH SRIVASTAVA",
                    "FIRST_NAME": "PRIYANSH",
                    "LAST_NAME": "SRIVASTAVA",
                    "TAGLINE": "",
                    "JOB_TITLE": "",
                    "PHOTO_PATH": ""
                },
                "contact": {
                    "EMAIL": "priyansh.sriv03@gmail.com",
                    "PHONE": "+91 8423989855",
                    "LOCATION": "",
                    "WEBSITE": "",
                    "LINKEDIN_ID": "LinkedIn",
                    "GITHUB_ID": "GitHub"
                },
                "summary": {
                    "SUMMARY": "Senior AI Engineer with expertise in LLM integration and scalable ML systems.",
                    "ABOUT_ME": ""
                },
                "experience": {
                    "EXPERIENCE_ENTRIES": [
                        {
                            "title": "AI Engineer Intern",
                            "company": "Splendid Infotech",
                            "duration": "May 2025 – Nov 2025",
                            "description": ["Engineered automated Meta Ads campaign tool using Python and LLM frameworks, improving efficiency.", "Designed Power BI dashboards and integrated AI-powered calling agent with modern ML techniques."]
                        }
                    ],
                    "POSITION_ENTRIES": []
                },
                "education": {
                    "EDUCATION_ENTRIES": [
                        {
                            "degree": "B.Tech – Computer Science & AI/ML",
                            "university": "PSIT, Kanpur",
                            "duration": "2021 – 2025",
                            "gpa": ""
                        }
                    ],
                    "DEGREE": "B.Tech – Computer Science & AI/ML",
                    "UNIVERSITY": "PSIT, Kanpur"
                },
                "projects_research": {
                    "PROJECT_ENTRIES": [
                        {
                            "name": "R.A.D.H.A.",
                            "description": "Built production-grade AI assistant with LLM integration.",
                            "url": ""
                        }
                    ]
                },
                "skills": {
                    "TECHNICAL_SKILLS_TAGS": ["Python", "PyTorch", "LangChain", "RAG", "Docker", "FastAPI"],
                    "SKILLS_LIST": "Python, PyTorch, LangChain, RAG, Docker, FastAPI",
                    "LANGUAGES": ""
                },
                "certifications": {
                    "CERTIFICATION_ENTRIES": ["Microsoft AI Engineer Certification (AI-102) – In progress, 2025"]
                },
                "achievements": {
                    "ACHIEVEMENT_ENTRIES": []
                }
            })
        return "{}"

def run_tailoring_demo(resume_path: str, job_list: List[str], use_mock: bool = False, output_format: str = "latex"):
    print("=" * 80)
    print(f"RESUME BATCH TAILORING & PDF GENERATION {'(MOCK MODE)' if use_mock else ''}")
    print("=" * 80)

    # 1. Setup Environment and Registry
    load_dotenv()
    registry = Registry()
    
    # Register All Agents
    registry.register_agent("DocumentIngestionAgent", DocumentIngestionAgent)
    registry.register_agent("ResumeParserAgent", ResumeParserAgent)
    registry.register_agent("ResumeTailorAgent", ResumeTailorAgent)
    registry.register_agent("ResumeDiffAgent", ResumeDiffAgent)
    registry.register_agent("ResumeViewModelAgent", ResumeViewModelAgent)
    registry.register_agent("LatexMapperAgent", LatexMapperAgent)
    registry.register_agent("PdfCompilerAgent", PdfCompilerAgent)
    
    # Register All Capabilities
    llm_p = MockLLMProvider if use_mock else OutsparkOpenAIStagingProvider
    registry.register_capability("llm_provider", llm_p)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("latex_renderer", LatexTemplateMapper)
    registry.register_capability("latex_compiler", LatexCompiler)

    # 2. Initialize Shared Context
    ctx = Context(run_id=f"batch-tailor-{int(time.time())}", config={}, registry=registry)
    
    # Manual injection of capabilities
    ctx._capability_instances["llm_provider"] = llm_p()
    ctx._capability_instances["pdf_reader"] = PyPDFReader()
    ctx._capability_instances["latex_renderer"] = LatexTemplateMapper(templates_dir="final_resume_templates")
    ctx._capability_instances["latex_compiler"] = LatexCompiler()

    # 3. Execution Base
    results_dir = Path("results/tailoring")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    resume_name = Path(resume_path).stem

    try:
        # STEP 1: Ingestion (PDF -> Text) - RUN ONCE
        print(f"\n[STEP 1] Extracting text from {resume_path}...")
        ingestion_agent = DocumentIngestionAgent()
        ingest_output = ingestion_agent.run(ctx, DocumentIngestionInput(file_path=resume_path))
        resume_text = ingest_output.resume_text

        # STEP 2: Parsing (Text -> JSON) - RUN ONCE
        print(f"[STEP 2] Parsing resume into structured JSON...")
        parser_agent = ResumeParserAgent()
        parse_output = parser_agent.run(ctx, ResumeParserInput(resume_text=resume_text))
        original_json = parse_output.resume_json
        
        # Save Original JSON
        with open(results_dir / f"{resume_name}_original.json", "w") as f:
            json.dump(original_json, f, indent=2)

        # BATCH PROCESSING LOOP
        for i, job_desc in enumerate(job_list, 1):
            job_id = f"job{i}"
            print(f"\n--- Processing {job_id.upper()} ---")
            
            # STEP 3: Tailoring
            print(f"  [Tailor] Adapting resume for job description...")
            tailor_agent = ResumeTailorAgent()
            tailor_output = tailor_agent.run(ctx, ResumeTailorInput(
                resume_json=original_json,
                job_description=job_desc
            ))
            tailored_json = tailor_output.tailored_json
            
            # Save Tailored JSON
            with open(results_dir / f"{job_id}_tailored.json", "w") as f:
                json.dump(tailored_json, f, indent=2)

            # STEP 4: Diffing
            print(f"  [Diff] Generating report...")
            diff_agent = ResumeDiffAgent()
            diff_output = diff_agent.run(ctx, ResumeDiffInput(
                original_json=original_json,
                tailored_json=tailored_json
            ))
            with open(results_dir / f"{job_id}_diff.md", "w") as f:
                f.write(diff_output.diff_md)

            # STEP 5: View Model
            print(f"  [ViewModel] Preparing LaTeX data...")
            vm_agent = ResumeViewModelAgent()
            vm_output = vm_agent.run(ctx, ResumeViewModelInput(
                resume_json=tailored_json,
                template_id=9 # Default to Template 9
            ))
            
            # STEP 6: Mapping
            print(f"  [Mapper] Rendering LaTeX...")
            mapper_agent = LatexMapperAgent()
            mapper_output = mapper_agent.run(ctx, LatexMapperInput(
                view_model=vm_output.view_model,
                template_id=9
            ))
            
            # STEP 7: Compiling
            pdf_out_path = results_dir / f"{job_id}_resume.pdf"
            print(f"  [Compiler] Creating PDF: {pdf_out_path}")
            compiler_agent = PdfCompilerAgent()
            compiler_agent.run(ctx, PdfCompilerInput(
                latex_content=mapper_output.latex_content,
                output_path=str(pdf_out_path),
                template_id=9
            ))

        print("\n" + "=" * 80)
        print("SUCCESS! Batch tailoring and PDF generation complete.")
        print(f"Output Directory: {results_dir}")
        print("=" * 80)

    except Exception as e:
        print(f"\nERROR in batch tailoring flow: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import sys
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("resume_path", help="Path to resume PDF")
    parser.add_argument("job_file", nargs='?', help="Job description JSON file or text")
    parser.add_argument("--mock", action="store_true", help="Use mock LLM for testing")
    args = parser.parse_args()

    sample_jd = """
    We are looking for a Senior AI Engineer to join our team. 
    Key Responsibilities:
    - Designing and implementing scalable machine learning models.
    - Integrating Large Language Models (LLMs) into production environments.
    - Mentoring junior engineers and leading AI initiatives.
    - Expertise in Python, PyTorch, and cloud platforms (AWS/GCP).
    - Strong background in Natural Language Processing (NLP).
    """

    res_path = args.resume_path
    
    # Process Job File
    job_list = []
    if args.job_file:
        if os.path.exists(args.job_file):
            with open(args.job_file, "r") as f:
                content = f.read()
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    for item in data:
                        job_list.append(item.get("job_description", str(item)))
                elif isinstance(data, dict):
                    job_list.append(data.get("job_description", content))
                else:
                    job_list.append(content)
            except json.JSONDecodeError:
                job_list.append(content)
        else:
            job_list.append(args.job_file)
    else:
        job_list.append(sample_jd)
            
    run_tailoring_demo(res_path, job_list, use_mock=args.mock)
