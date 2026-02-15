import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv

from lego_framework.core.registry import Registry
from lego_framework.core.context import Context

# Production Agents
from lego_framework.agents import (
    IRCleanerAgent, JobMatchEvaluator, ResumeParserAgent,
    ResumeTailorAgent, JsonStructureGuardAgent, LatexMapperAgent,
    PdfCompilerAgent, ResumeViewModelAgent, HtmlMapperAgent, ProfileManagerAgent,
    ProfileManagerInput
)

# Capabilities
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.lib.pdf_reader import PyPDFReader
from lego_framework.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler
from lego_framework.lib.html_capabilities import HtmlTemplateMapper
import shutil

def run_production_pipeline():
    print("=" * 80)
    print("LEGO-AGENT PRODUCTION PIPELINE")
    print("=" * 80)

    # 1. Setup Environment and Registry
    load_dotenv()
    registry = Registry()
    
    # Register Agents
    registry.register_agent("IRCleanerAgent", IRCleanerAgent)
    registry.register_agent("ResumeParserAgent", ResumeParserAgent)
    registry.register_agent("JobMatchEvaluator", JobMatchEvaluator)
    registry.register_agent("ResumeTailorAgent", ResumeTailorAgent)
    registry.register_agent("JsonStructureGuardAgent", JsonStructureGuardAgent)
    registry.register_agent("LatexMapperAgent", LatexMapperAgent)
    registry.register_agent("PdfCompilerAgent", PdfCompilerAgent)
    registry.register_agent("ResumeViewModelAgent", ResumeViewModelAgent)
    registry.register_agent("HtmlMapperAgent", HtmlMapperAgent)
    registry.register_agent("ProfileManagerAgent", ProfileManagerAgent)
    
    # Register Capabilities
    registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("latex_renderer", lambda: LatexTemplateMapper("templates/latex"))
    registry.register_capability("latex_compiler", LatexCompiler)
    registry.register_capability("html_renderer", lambda: HtmlTemplateMapper("templates/html"))

    # 2. Initial Setup
    cleaner = IRCleanerAgent()
    # Ensure results dir
    results_dir = Path("data/output/results")
    results_dir.mkdir(exist_ok=True, parents=True)
    
    ctx = Context(run_id="setup", config={}, registry=registry)

    # 3. Load Resumes
    resumes_dir = Path("data/input/resumes")
    jobs_dir = Path("data/input/jobs")
    
    # User request: "run for two input_user"
    resumes_count = int(os.getenv("RESUMES_TO_PROCESS", "2"))
    all_resumes = list(resumes_dir.glob("*.pdf"))
    resumes = all_resumes[:resumes_count] 
    
    jobs = list(jobs_dir.glob("custom.json"))
    
    if not resumes:
        print("Missing resumes in input_resume/. Exiting.")
        return
    if not jobs:
        print("Missing jobs/custom.json. Exiting.")
        return
        
    target_job_path = jobs[0]
    
    # 4. Pipeline Execution
    
    # Initialize Outspark Provider
    try:
        llm_provider = OutsparkOpenAIStagingProvider() 
        if not llm_provider.health_check():
             print("LLM Health Check Failed. Check .env for OUTSPARK_OPENAI_STAGING_API_KEY")
             return
    except Exception as e:
        print(f"LLM Init Error: {e}")
        return

    pdf_reader = PyPDFReader()
    latex_renderer = LatexTemplateMapper("templates/latex")
    latex_compiler = LatexCompiler()
    html_renderer = HtmlTemplateMapper("templates/html")

    # Agent Instances
    parser_agent = ResumeParserAgent()
    profile_manager = ProfileManagerAgent()
    tailor_agent = ResumeTailorAgent()
    view_model_agent = ResumeViewModelAgent()
    mapper_agent = LatexMapperAgent()
    html_mapper_agent = HtmlMapperAgent()
    compiler_agent = PdfCompilerAgent()

    # Shared Context
    ctx = Context(run_id="production-run", config={}, registry=registry)
    ctx._capability_instances["llm_provider"] = llm_provider
    ctx._capability_instances["pdf_reader"] = pdf_reader
    ctx._capability_instances["latex_renderer"] = latex_renderer
    ctx._capability_instances["latex_compiler"] = latex_compiler
    ctx._capability_instances["html_renderer"] = html_renderer

    # Load Job Data
    with open(target_job_path, "r") as f:
        job_raw = json.load(f)
    if isinstance(job_raw, dict) and "results" in job_raw:
        job_data = job_raw["results"][0]
    elif isinstance(job_raw, list):
        job_data = job_raw[0]
    else:
        job_data = job_raw
    
    job_payload = job_data.get("payload", job_data)
    job_essential = {
        "job_title": job_payload.get("job_title", "General Role"),
        "company_name": job_payload.get("company_name", "General Company"),
        "job_description": job_payload.get("job_description", "General Description")[:5000]
    }

    print(f"\n[INFO] Targeting Job: {job_essential['job_title']} at {job_essential['company_name']}")

    # Setup Output Directories
    dirs = {
        "parsed": results_dir / "01_parsed_json",
        "tailored": results_dir / "02_tailored_json",
        "tex": results_dir / "03_latex_files",
        "pdf": results_dir / "04_pdfs",
        "html": results_dir / "05_html_resumes"
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    templates_to_use = [int(t.strip()) for t in os.getenv("RESUME_TEMPLATES", "9, 4, 10").split(",")]

    for resume_path in resumes:
        print(f"\n[PHASE] Processing Resume: {resume_path.name}")
        
        # 1. Extraction (PDF -> Text)
        try:
            text = pdf_reader.extract_text(str(resume_path))
        except Exception as e:
            print(f"  ✗ Extraction Failed: {e}")
            continue

        # 2. Parsing (Text -> Master JSON)
        print(f"  -> Parsing Resume...")
        master_json = None
        try:
            parse_output = parser_agent.run(ctx, ResumeParserAgent().input_schema(resume_text=text))
            master_json = parse_output.resume_json
            
            # Save Parsed JSON
            with open(dirs["parsed"] / f"{resume_path.stem}.json", "w") as f:
                json.dump(master_json, f, indent=2)
                
        except Exception as e:
            print(f"  ✗ Parsing Failed: {e}")
            continue

        if not master_json:
            print("  ✗ No JSON parsed. Skipping.")
            continue
        
        # 2.5 Profile Merge (User Override)
        print(f"  -> Merging User Profile...")
        try:
            # Dynamic Profile Loading
            profile_name = f"{resume_path.stem}.json"
            profile_path = Path("data/input/profiles") / profile_name
            if not profile_path.exists():
                # Fallback to default
                profile_path = Path("data/input/profiles") / "user_profile.json"
            
            pm_input = ProfileManagerInput(
                resume_json=master_json,
                profile_path=str(profile_path)
            )
            profile_output = profile_manager.run(ctx, pm_input)
            master_json = profile_output.merged_json
        except Exception as e:
            print(f"  Warning: Profile Merge Failed: {e}")

        # 3. Tailoring (One-shot)
        print(f"  -> Tailoring Resume...")
        tailored_json = None
        try:
            tailor_output = tailor_agent.run(ctx, ResumeTailorAgent().input_schema(
                resume_json=master_json,
                job_json=job_essential,
                match_percent=85
            ))
            tailored_json = tailor_output.tailored_json
            
            # Save Tailored JSON
            with open(dirs["tailored"] / f"{resume_path.stem}_tailored.json", "w") as f:
                json.dump(tailored_json, f, indent=2)
                
        except Exception as e:
            print(f"  Warning: Tailoring Failed: {e}")
            print("  Falling back to master JSON.")
            tailored_json = master_json

        # 4. Loop Templates (Generation)
        for template_id in templates_to_use:
            try:
                # 4.1 Create View Model
                print(f"  -> Creating View Model for Template {template_id}...")
                view_model_output = view_model_agent.run(ctx, ResumeViewModelAgent().input_schema(
                    resume_json=tailored_json,
                    template_id=template_id
                ))
                view_model = view_model_output.view_model

                if template_id == 10:
                     # HTML Generation
                    print(f"  -> Mapping to HTML...")
                    html_output = html_mapper_agent.run(ctx, HtmlMapperAgent().input_schema(
                        view_model=view_model,
                        template_id=template_id
                    ))
                    
                    # Save HTML
                    html_filename = f"{resume_path.stem}_tmpl{template_id}.html"
                    html_path = dirs["html"] / html_filename
                    with open(html_path, "w", encoding="utf-8") as f:
                        f.write(html_output.html_content)
                    print(f"    ✓ HTML Success: {html_path}")

                    # Copy Assets
                    assets_path = html_renderer.get_assets_path(template_id)
                    if assets_path:
                        dest_assets = dirs["html"] / assets_path.name
                        if dest_assets.exists():
                            shutil.rmtree(dest_assets)
                        shutil.copytree(assets_path, dest_assets)
                        print(f"    ✓ Assets copied to: {dest_assets}")

                else:
                    # PDF Generation
                    # 4.2 Map to LaTeX
                    print(f"  -> Mapping to LaTeX...")
                    mapper_output = mapper_agent.run(ctx, LatexMapperAgent().input_schema(
                        view_model=view_model,
                        template_id=template_id
                    ))
                    
                    # Save TeX
                    tex_filename = f"{resume_path.stem}_tmpl{template_id}.tex"
                    with open(dirs["tex"] / tex_filename, "w") as f:
                        f.write(mapper_output.latex_content)

                    # 5. PDF Compilation
                    pdf_filename = f"{resume_path.stem}_tmpl{template_id}.pdf"
                    pdf_path = dirs["pdf"] / pdf_filename
                    
                    print(f"  -> Compiling PDF (Template {template_id})...")
                    compiler_output = compiler_agent.run(ctx, PdfCompilerAgent().input_schema(
                        latex_content=mapper_output.latex_content,
                        output_path=str(pdf_path),
                        template_id=template_id
                    ))

                    if compiler_output.success:
                        print(f"    ✓ PDF Success: {pdf_path}")
                    else:
                        print(f"    ✗ PDF Failed.")
                    
            except Exception as e:
                 print(f"    ✗ Generation Failed for Template {template_id}: {e}")

        # Rate Limit
        print(f"  [Wait] Sleeping 5s before next candidate...")
        time.sleep(5)

    print("\n" + "=" * 80)
    print("PIPELINE COMPLETE")
    print(f"Check outputs in {results_dir}")
    print("=" * 80)

if __name__ == "__main__":
    run_production_pipeline()
