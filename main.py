import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv

# Core Lego Primitives
from lego_ai.core.registry import Registry
from lego_ai.core.context import Context

# Capabilities
from lego_ai.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_ai.lib.pdf_reader import PyPDFReader
from lego_ai.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler

# Agents
from lego_ai.production.resume_agents import (
    DocumentIngestionAgent,
    ResumeParserAgent,
    ResumeViewModelAgent,
    LatexMapperAgent,
    PdfCompilerAgent,
    TemplateRepairAgent
)

def run_resume_pipeline(resume_path: str, template_id: int = 9):
    print("=" * 80)
    print("LEGO RESUME PIPELINE (DIRECT MODE)")
    print("=" * 80)

    # 1. Setup Environment and Registry
    load_dotenv()
    registry = Registry()
    
    # Register Agents
    registry.register_agent("DocumentIngestionAgent", DocumentIngestionAgent)
    registry.register_agent("ResumeParserAgent", ResumeParserAgent)
    registry.register_agent("ResumeViewModelAgent", ResumeViewModelAgent)
    registry.register_agent("LatexMapperAgent", LatexMapperAgent)
    registry.register_agent("PdfCompilerAgent", PdfCompilerAgent)
    registry.register_agent("TemplateRepairAgent", TemplateRepairAgent)
    
    # Register Capabilities
    registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("latex_renderer", lambda: LatexTemplateMapper("final_resume_templates"))
    registry.register_capability("latex_compiler", LatexCompiler)

    # 2. Initialize Shared Context
    ctx = Context(run_id=f"resume-gen-{int(time.time())}", config={}, registry=registry)
    
    # Manual injection of capabilities (as done in production pipeline)
    ctx._capability_instances["llm_provider"] = OutsparkOpenAIStagingProvider()
    ctx._capability_instances["pdf_reader"] = PyPDFReader()
    ctx._capability_instances["latex_renderer"] = LatexTemplateMapper("final_resume_templates")
    ctx._capability_instances["latex_compiler"] = LatexCompiler()

    # 3. Execution Trace
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    
    output_dirs = {
        "parsed": results_dir / "01_parsed_json",
        "tex": results_dir / "03_latex_files",
        "pdf": results_dir / "04_pdfs"
    }
    for d in output_dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    resume_name = Path(resume_path).stem

    try:
        # STEP 0: Repair Templates (Optional but recommended)
        print(f"\n[STEP 0] Repairing templates in 'final_resume_templates'...")
        repair_agent = TemplateRepairAgent()
        repair_agent.run(ctx, TemplateRepairAgent().input_schema(templates_dir="final_resume_templates"))

        # STEP 1: Ingestion (PDF -> Text)
        print(f"\n[STEP 1] Extracting text from {resume_path}...")
        ingestion_agent = DocumentIngestionAgent()
        ingest_output = ingestion_agent.run(ctx, DocumentIngestionAgent().input_schema(file_path=resume_path))
        resume_text = ingest_output.resume_text

        # STEP 2: Parsing (Text -> JSON)
        print(f"[STEP 2] Parsing resume into structured JSON...")
        parser_agent = ResumeParserAgent()
        parse_output = parser_agent.run(ctx, ResumeParserAgent().input_schema(resume_text=resume_text))
        resume_json = parse_output.resume_json
        
        # Save Parsed JSON
        with open(output_dirs["parsed"] / f"{resume_name}.json", "w") as f:
            json.dump(resume_json, f, indent=2)

        # Handle Batch Mode
        templates_to_run = []
        if isinstance(template_id, str) and template_id.lower() == "all":
            # List all .tex files in final_resume_templates
            for f in os.listdir("final_resume_templates"):
                if f.endswith(".tex"):
                    templates_to_run.append(int(f.replace(".tex", "")))
            templates_to_run.sort()
        else:
            templates_to_run = [int(template_id)]

        for tid in templates_to_run:
            print(f"\n--- Processing Template {tid} ---")
            
            # STEP 3: View Model (JSON -> Flat Dict)
            print(f"[STEP 3] Creating View Model for Template {tid}...")
            vm_agent = ResumeViewModelAgent()
            vm_output = vm_agent.run(ctx, ResumeViewModelAgent().input_schema(
                resume_json=resume_json,
                template_id=tid
            ))
            view_model = vm_output.view_model

            # STEP 4: Mapping (View Model -> LaTeX)
            print(f"[STEP 4] Mapping to LaTeX content...")
            mapper_agent = LatexMapperAgent()
            mapper_output = mapper_agent.run(ctx, LatexMapperAgent().input_schema(
                view_model=view_model,
                template_id=tid
            ))
            latex_content = mapper_output.latex_content
            
            # Save .tex file
            tex_path = output_dirs["tex"] / f"{resume_name}_tmpl{tid}.tex"
            with open(tex_path, "w") as f:
                f.write(latex_content)

            # STEP 5: Compilation (LaTeX -> PDF)
            print(f"[STEP 5] Compiling PDF...")
            pdf_path = output_dirs["pdf"] / f"{resume_name}_tmpl{tid}.pdf"
            compiler_agent = PdfCompilerAgent()
            compile_output = compiler_agent.run(ctx, PdfCompilerAgent().input_schema(
                latex_content=latex_content,
                output_path=str(pdf_path),
                template_id=tid
            ))

            if compile_output.success:
                print(f"SUCCESS! Created PDF: {pdf_path}")
            else:
                print(f"FAILED! PDF compilation failed for template {tid}. Log: {compile_output.error_log}")

    except Exception as e:
        print(f"\nERROR in pipeline: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 main.py <resume_pdf_path> [template_id or 'all']")
    else:
        path = sys.argv[1]
        tmpl = sys.argv[2] if len(sys.argv) > 2 else 9
        run_resume_pipeline(path, tmpl)
