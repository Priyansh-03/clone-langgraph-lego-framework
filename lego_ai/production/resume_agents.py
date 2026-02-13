from typing import List, Type, Dict, Optional, Any
import os
import json
import re
from pydantic import BaseModel, Field
from lego_ai.core.base_agent import AgentContract
from lego_ai.core.context import Context

# --- Schemas ---

class ResumeParserInput(BaseModel):
    resume_text: str
    schema_path: str = "latex_schema.json"

class ResumeParserOutput(BaseModel):
    resume_json: Dict[str, Any]
    master_schema_version: str

class ResumeViewModelInput(BaseModel):
    resume_json: Dict[str, Any]
    template_id: int

class ResumeViewModelOutput(BaseModel):
    view_model: Dict[str, Any] # Flat dict of formatted LaTeX strings

class LatexMapperInput(BaseModel):
    view_model: Dict[str, Any]
    template_id: int
    templates_dir: str = "final_resume_templates"

class TemplateRepairInput(BaseModel):
    templates_dir: str = "final_resume_templates"

class TemplateRepairOutput(BaseModel):
    success: bool
    repaired_count: int

class LatexMapperOutput(BaseModel):
    latex_content: str
    template_used: int

class PdfCompilerInput(BaseModel):
    latex_content: str
    output_path: str
    template_id: int

class PdfCompilerOutput(BaseModel):
    pdf_path: str
    success: bool
    error_log: Optional[str] = None

class DocumentIngestionInput(BaseModel):
    file_path: str

class DocumentIngestionOutput(BaseModel):
    text_content: str
    resume_text: str

class ResumeTailorInput(BaseModel):
    resume_json: Dict[str, Any]
    job_description: str
    match_percent: float = 0.0

class ResumeTailorOutput(BaseModel):
    tailored_json: Dict[str, Any]

class ResumeDiffInput(BaseModel):
    original_json: Dict[str, Any]
    tailored_json: Dict[str, Any]

class ResumeDiffOutput(BaseModel):
    diff_md: str
    diff_file_path: Optional[str] = None

# --- Agents ---

class ResumeParserAgent(AgentContract[ResumeParserInput, ResumeParserOutput]):
    """
    LLM Agent: Raw text -> Structured Canonical JSON (Master Schema)
    """
    @property
    def name(self) -> str:
        return "resume-parser-v1"

    @property
    def input_schema(self) -> Type[ResumeParserInput]:
        return ResumeParserInput

    @property
    def output_schema(self) -> Type[ResumeParserOutput]:
        return ResumeParserOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: ResumeParserInput) -> ResumeParserOutput:
        llm = context.get_capability("llm_provider")
        
        # Load schema
        with open(payload.schema_path, "r") as f:
            schema_dict = json.load(f)
        
        system_prompt = (
            "You are an expert resume parser.\n"
            "Your task is to extract EVERYTHING from the raw text into the provided JSON schema.\n"
            "MASTER SCHEMA RULES:\n"
            "1. NO TAILORING. NO OPTIMIZATION. NO SUMMARIZATION.\n"
            "2. Preserve descriptions VERBATIM. If the resume has bullets, extract them as a LIST OF STRINGS.\n"
            "3. Extract ALL Skills, Certifications, and Awards found.\n"
            "4. If a field is missing, use empty string \"\" or empty list [].\n"
            "5. Return ONLY valid JSON.\n"
        )
        
        user_prompt = (
            f"SCHEMA:\n{json.dumps(schema_dict, indent=2)}\n\n"
            f"RAW RESUME TEXT:\n{payload.resume_text}\n\n"
            "Extract everything into the schema format above."
        )
        
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Cleanup JSON
        clean_json = response.strip()
        if "```json" in clean_json:
            clean_json = clean_json.split("```json")[1].split("```")[0]
        elif "```" in clean_json:
            clean_json = clean_json.split("```")[1].split("```")[0]
        
        parsed = json.loads(clean_json)
        
        return ResumeParserOutput(
            resume_json=parsed,
            master_schema_version="1.0"
        )

class TemplateRepairAgent(AgentContract[TemplateRepairInput, TemplateRepairOutput]):
    """
    Expert Agent: Scans and repairs LaTeX templates for common syntax errors.
    """
    @property
    def name(self) -> str:
        return "template-repair-v1"

    @property
    def input_schema(self) -> Type[TemplateRepairInput]:
        return TemplateRepairInput

    @property
    def output_schema(self) -> Type[TemplateRepairOutput]:
        return TemplateRepairOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["latex_renderer"]

    def run(self, context: Context, payload: TemplateRepairInput) -> TemplateRepairOutput:
        renderer = context.get_capability("latex_renderer")
        # Assuming the renderer has a repair_templates method (which we just added)
        # However, the capability instance might need to be pointed to a specific dir
        # In our case, the capability already has the dir from initialization.
        print(f"  [Repair] Scanning templates for errors...")
        renderer.repair_templates()
        return TemplateRepairOutput(success=True, repaired_count=0) # Count estimation is hard without return from capability

class ResumeViewModelAgent(AgentContract[ResumeViewModelInput, ResumeViewModelOutput]):
    """
    Expert Agent: Converts raw JSON into a FLAT 'View Model' dictionary for LaTeX.
    """
    @property
    def name(self) -> str:
        return "resume-view-model-v1"

    @property
    def input_schema(self) -> Type[ResumeViewModelInput]:
        return ResumeViewModelInput

    @property
    def output_schema(self) -> Type[ResumeViewModelOutput]:
        return ResumeViewModelOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: ResumeViewModelInput) -> ResumeViewModelOutput:
        resume_json = payload.resume_json
        template_id = payload.template_id

        # Formatting Helpers
        def _latex_escape(text: Any) -> str:
            if text is None: return ""
            text = str(text)
            if '\\&' in text or '\\%' in text: return text
            conv = {
                '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
                '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
                '\\': r'\textbackslash{}', '\u2013': '--', '\u2014': '---',
            }
            regex = re.compile('|'.join(re.escape(str(key)) for key in sorted(conv.keys(), key=lambda item: -len(item))))
            return regex.sub(lambda match: conv[match.group()], text)

        def get_val(keys: List[str], default: Any = "") -> Any:
            all_keys = []
            for k in keys:
                all_keys.extend([k, k.lower(), k.upper(), k.replace('_', ' '), k.replace('_', '')])
            
            def deep_search(data: Any) -> Any:
                if isinstance(data, dict):
                    # Check current level
                    for k in all_keys:
                        if k in data:
                            val = data[k]
                            if val not in [None, "", [], {}]: return val
                    
                    # Search children
                    for k, v in data.items():
                        if isinstance(v, (dict, list)) and k not in ["properties"]:
                            res = deep_search(v)
                            if res not in [None, ""]: return res
                elif isinstance(data, list):
                    for item in data:
                        res = deep_search(item)
                        if res not in [None, ""]: return res
                return None

            result = deep_search(resume_json)
            return result if result is not None else default

        # 1. Extraction & Formatting Logic
        # We try multiple aliases for each field to ensure robustness
        full_name = get_val(["FULL_NAME", "name", "full_name"], "Your Name")
        if isinstance(full_name, dict):
            full_name = full_name.get("FULL_NAME", full_name.get("name", "Your Name"))
            
        first_name = get_val(["FIRST_NAME", "first_name"], full_name.split()[0] if isinstance(full_name, str) and full_name.split() else "")
        last_name = get_val(["LAST_NAME", "last_name"], full_name.split()[-1] if isinstance(full_name, str) and len(full_name.split()) > 1 else "")
        
        email = get_val(["EMAIL", "email", "email_address"], "example@email.com")
        if isinstance(email, dict): email = email.get("EMAIL", "example@email.com")
        phone = get_val(["PHONE", "phone", "mobile"], "")
        if isinstance(phone, dict): phone = phone.get("PHONE", "")
        location = get_val(["LOCATION", "ADDRESS", "address", "city"], "")
        website = get_val(["WEBSITE", "portfolio", "url"], "")
        linkedin = get_val(["LINKEDIN_ID", "linkedin", "linkedin_url"], "")
        github = get_val(["GITHUB_ID", "github", "github_url"], "")
        
        summary = get_val(["SUMMARY", "ABOUT_ME", "objective", "profile"], "")
        if isinstance(summary, dict): summary = summary.get("SUMMARY", summary.get("ABOUT_ME", ""))
        if isinstance(summary, list): summary = " ".join(str(s) for s in summary)

        # 2. Complex Formatters
        def format_exp(exp_list):
            if not exp_list: return ""
            # If it's a list containing a dict with EXPERIENCE_ENTRIES, dig deeper
            if isinstance(exp_list, list) and len(exp_list) == 1 and isinstance(exp_list[0], dict) and "EXPERIENCE_ENTRIES" in exp_list[0]:
                exp_list = exp_list[0]["EXPERIENCE_ENTRIES"]
            
            if not isinstance(exp_list, list): return ""
                
            items = []
            for entry in exp_list:
                if isinstance(entry, dict):
                    title = _latex_escape(entry.get("role", entry.get("title", entry.get("position", "Role"))))
                    company = _latex_escape(entry.get("company", entry.get("organization", "")))
                    duration = _latex_escape(entry.get("duration", entry.get("period", entry.get("date", ""))))
                    loc = _latex_escape(entry.get("location", ""))
                    
                    desc_raw = entry.get("description", entry.get("bullets", ""))
                    if isinstance(desc_raw, list):
                        bullets = "\n".join([f"\\resumeItem{{{_latex_escape(d)}}}" for d in desc_raw])
                        desc = f"\\resumeItemListStart\n{bullets}\n\\resumeItemListEnd"
                    elif desc_raw:
                        # If it's a multiline string, turn it into bullets if it looks like it
                        if "\n" in str(desc_raw):
                            lines = [l.strip().lstrip('*-•').strip() for l in str(desc_raw).split('\n') if l.strip()]
                            bullets = "\n".join([f"\\resumeItem{{{_latex_escape(d)}}}" for d in lines])
                            desc = f"\\resumeItemListStart\n{bullets}\n\\resumeItemListEnd"
                        else:
                            desc = _latex_escape(desc_raw)
                    else:
                        desc = ""

                    if template_id in [4, 6, 9]:
                        items.append(f"\\resumeSubheading{{{company}}}{{{duration}}}{{{title}}}{{{loc}}}\n{desc}")
                    else:
                        header = f"\\textbf{{{title}}} at {company}"
                        if loc: header += f" ({loc})"
                        items.append(f"{header} $|$ {duration}\n{desc}")
            return "\n".join(items)

        def format_edu(edu_data):
            if not edu_data: return ""
            # Handle nested EDUCATION_ENTRIES
            if isinstance(edu_data, list) and len(edu_data) == 1 and isinstance(edu_data[0], dict) and "EDUCATION_ENTRIES" in edu_data[0]:
                edu_data = edu_data[0]["EDUCATION_ENTRIES"]

            if isinstance(edu_data, list):
                return "\n".join([format_edu(e) for e in edu_data])
            if isinstance(edu_data, dict):
                degree = _latex_escape(edu_data.get("degree", edu_data.get("course", "")))
                university = _latex_escape(edu_data.get("university", edu_data.get("institution", edu_data.get("school", ""))))
                duration = _latex_escape(edu_data.get("duration", edu_data.get("period", edu_data.get("year", ""))))
                loc = _latex_escape(edu_data.get("location", ""))
                gpa = _latex_escape(edu_data.get("gpa", edu_data.get("grade", "")))
                
                if template_id in [4, 6, 9]:
                    return f"\\resumeSubheading{{{university}}}{{{duration}}}{{{degree}}}{{{gpa}}}"
                
                res = f"\\textbf{{{degree}}} from {university}"
                if duration: res += f" ({duration})"
                if gpa: res += f" - GPA: {gpa}"
                return res
            return _latex_escape(str(edu_data))

        def format_proj(proj_list):
            if not proj_list: return ""
            # Handle nested PROJECT_ENTRIES
            if isinstance(proj_list, list) and len(proj_list) == 1 and isinstance(proj_list[0], dict) and "PROJECT_ENTRIES" in proj_list[0]:
                proj_list = proj_list[0]["PROJECT_ENTRIES"]

            if not isinstance(proj_list, list): return ""

            items = []
            for p in proj_list:
                if isinstance(p, dict):
                    name = _latex_escape(p.get("name", p.get("title", "Project")))
                    desc_raw = p.get("description", p.get("bullets", ""))
                    url = _latex_escape(p.get("url", p.get("link", "")))
                    tech = _latex_escape(p.get("tech", p.get("technologies", "")))
                    
                    if isinstance(desc_raw, list):
                        bullets = "\n".join([f"\\resumeItem{{{_latex_escape(d)}}}" for d in desc_raw])
                        desc = f"\\resumeItemListStart\n{bullets}\n\\resumeItemListEnd"
                    else:
                        desc = _latex_escape(desc_raw)

                    if template_id in [4, 6, 9]:
                        header = f"\\textbf{{{name}}}"
                        if tech: header += f" $|$ \\emph{{{tech}}}"
                        if url: header += f" $|$ \\href{{{url}}}{{Link}}"
                        items.append(f"\\resumeProjectHeading{{{header}}}{{}}\n{desc}")
                    else:
                        items.append(f"\\textbf{{{name}}}: {desc}")
            return "\n".join(items)

        def format_certs(certs):
            if not certs: return ""
            # Handle nested CERTIFICATION_ENTRIES
            if isinstance(certs, list) and len(certs) == 1 and isinstance(certs[0], dict) and "CERTIFICATION_ENTRIES" in certs[0]:
                certs = certs[0]["CERTIFICATION_ENTRIES"]

            if not isinstance(certs, list): return ""

            items = []
            for c in certs:
                if isinstance(c, dict):
                    name = c.get("name", "")
                    issuer = c.get("issuer", "")
                    date = c.get("date", "")
                    val = f"{name} ({issuer})" if issuer else name
                    if date: val += f" - {date}"
                    items.append(f"\\resumeItem{{{_latex_escape(val)}}}")
                else:
                    items.append(f"\\resumeItem{{{_latex_escape(str(c))}}}")
            
            if not items: return ""
            return "\\resumeItemListStart\n" + "\n".join(items) + "\n\\resumeItemListEnd"

        # 3. Skills
        # Get raw value first
        skills_raw = get_val(["TECHNICAL_SKILLS_TAGS", "SKILLS_LIST", "skills"], [])
        
        # Dig deep into list if needed
        if isinstance(skills_raw, list) and len(skills_raw) == 1 and isinstance(skills_raw[0], dict) and "TECHNICAL_SKILLS_TAGS" in skills_raw[0]:
            skills_raw = skills_raw[0]["TECHNICAL_SKILLS_TAGS"]
        
        if isinstance(skills_raw, list):
            flat_skills = []
            for s in skills_raw:
                if isinstance(s, dict):
                    for v in s.values():
                        if isinstance(v, list): flat_skills.extend(v)
                        else: flat_skills.append(v)
                else:
                    flat_skills.append(s)
            skills_str = ", ".join(str(s) for s in flat_skills)
        else:
            skills_str = str(skills_raw)
        
        languages = get_val(["LANGUAGES", "languages"], "")
        if isinstance(languages, list): languages = ", ".join(str(l) for l in languages)

        # Bubble skills for Templates that have individual skill slots
        bubble = {}
        s_list = [s.strip() for s in skills_str.replace('\n', ', ').split(",") if s.strip()]
        for i in range(10): # Increased to 10
            bubble[f"SKILL_{i+1}"] = _latex_escape(s_list[i]) if i < len(s_list) else ""

        # Assemble View Model (Superset for all templates)
        view_model = {
            "FULL_NAME": _latex_escape(full_name),
            "FIRST_NAME": _latex_escape(first_name),
            "LAST_NAME": _latex_escape(last_name),
            "TAGLINE": _latex_escape(get_val(["TAGLINE", "JOB_TITLE", "title"], "")),
            "EMAIL": _latex_escape(email),
            "PHONE": _latex_escape(phone),
            "LOCATION": _latex_escape(location),
            "WEBSITE": _latex_escape(website),
            "LINKEDIN_ID": _latex_escape(linkedin),
            "GITHUB_ID": _latex_escape(github),
            "SUMMARY": _latex_escape(summary),
            "ABOUT_ME": _latex_escape(summary),
            "EXPERIENCE_ENTRIES": format_exp(get_val(["EXPERIENCE_ENTRIES", "experience"], [])),
            "POSITION_ENTRIES": format_exp(get_val(["EXPERIENCE_ENTRIES", "experience"], [])),
            "EDUCATION_ENTRIES": format_edu(get_val(["EDUCATION_ENTRIES", "education"], [])),
            "PROJECT_ENTRIES": format_proj(get_val(["PROJECT_ENTRIES", "projects"], [])),
            "CERTIFICATION_ENTRIES": format_certs(get_val(["CERTIFICATION_ENTRIES", "certifications"], [])),
            "TECHNICAL_SKILLS_TAGS": _latex_escape(skills_str),
            "SKILLS_LIST": _latex_escape(skills_str),
            "LANGUAGES": _latex_escape(languages),
            **bubble
        }
        
        return ResumeViewModelOutput(view_model=view_model)

class LatexMapperAgent(AgentContract[LatexMapperInput, LatexMapperOutput]):
    """
    Expert Agent: Maps Variables to Template.
    """
    @property
    def name(self) -> str:
        return "latex-mapper-v1"

    @property
    def input_schema(self) -> Type[LatexMapperInput]:
        return LatexMapperInput

    @property
    def output_schema(self) -> Type[LatexMapperOutput]:
        return LatexMapperOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["latex_renderer"]

    def run(self, context: Context, payload: LatexMapperInput) -> LatexMapperOutput:
        renderer = context.get_capability("latex_renderer")
        latex_content = renderer.map_json_to_template(
            resume_json=payload.view_model,
            template_id=payload.template_id
        )
        return LatexMapperOutput(
            latex_content=latex_content,
            template_used=payload.template_id
        )

class PdfCompilerAgent(AgentContract[PdfCompilerInput, PdfCompilerOutput]):
    """
    Expert Agent: Compiles LaTeX into PDF.
    """
    @property
    def name(self) -> str:
        return "pdf-compiler-v1"

    @property
    def input_schema(self) -> Type[PdfCompilerInput]:
        return PdfCompilerInput

    @property
    def output_schema(self) -> Type[PdfCompilerOutput]:
        return PdfCompilerOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["latex_compiler"]

    def run(self, context: Context, payload: PdfCompilerInput) -> PdfCompilerOutput:
        compiler = context.get_capability("latex_compiler")
        support_dir = "final_resume_templates"
        
        success = compiler.compile_to_pdf(
            tex_content=payload.latex_content,
            output_path=payload.output_path,
            support_dir=support_dir
        )
        
        return PdfCompilerOutput(
            pdf_path=payload.output_path,
            success=success,
            error_log=None if success else "Check terminal output for details"
        )

class DocumentIngestionAgent(AgentContract[DocumentIngestionInput, DocumentIngestionOutput]):
    """
    Universal Agent: Reads a PDF and extracts text.
    """
    @property
    def name(self) -> str:
        return "document-extract-v1"

    @property
    def input_schema(self) -> Type[DocumentIngestionInput]:
        return DocumentIngestionInput

    @property
    def output_schema(self) -> Type[DocumentIngestionOutput]:
        return DocumentIngestionOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["pdf_reader"]

    def run(self, context: Context, payload: DocumentIngestionInput) -> DocumentIngestionOutput:
        reader = context.get_capability("pdf_reader")
        if not os.path.exists(payload.file_path):
            raise FileNotFoundError(f"File not found: {payload.file_path}")
            
        print(f"  [Extract] Reading: {payload.file_path}")
        text = reader.extract_text(payload.file_path)
        
        return DocumentIngestionOutput(
            text_content=text,
            resume_text=text
        )

class ResumeTailorAgent(AgentContract[ResumeTailorInput, ResumeTailorOutput]):
    """
    LLM Agent: Rewrites resume JSON content to align with a job description.
    """
    @property
    def name(self) -> str:
        return "resume-tailor-v1"

    @property
    def input_schema(self) -> Type[ResumeTailorInput]:
        return ResumeTailorInput

    @property
    def output_schema(self) -> Type[ResumeTailorOutput]:
        return ResumeTailorOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: ResumeTailorInput) -> ResumeTailorOutput:
        if payload.match_percent >= 95:
            print(f"  [Tailor] Match percent {payload.match_percent}% is very high. Skipping tailoring.")
            return ResumeTailorOutput(tailored_json=payload.resume_json)

        llm = context.get_capability("llm_provider")
        
        system_prompt = (
            "You are an expert resume tailoring assistant.\n"
            "Your goal is to enhance the resume to align with the job description by adding relevant keywords.\n"
            "CRITICAL RULES (NON-NEGOTIABLE):\n"
            "1. Output JSON structure MUST be IDENTICAL to input JSON structure (keys, nesting, order).\n"
            "2. ALL input keys MUST be present in output. DO NOT skip or remove ANY fields.\n"
            "3. NO new sections, NO key renaming, NO key deletion.\n"
            "4. PRESERVE ALL FACTUAL DATA - DO NOT CHANGE:\n"
            "   - Job titles (e.g., 'AI Engineer Intern' stays 'AI Engineer Intern')\n"
            "   - Company names\n"
            "   - Dates/durations\n"
            "   - Education degrees\n"
            "   - University names\n"
            "   - Certification names\n"
            "   - Project names\n"
            "   - Contact information (name, email, phone)\n"
            "5. PRESERVE ORIGINAL CONTEXT IN DESCRIPTIONS:\n"
            "   - Keep the CORE FACTS and ORIGINAL ACTIVITIES mentioned\n"
            "   - DO NOT completely rewrite or change the meaning\n"
            "   - ONLY enhance by adding relevant keywords from the job description\n"
            "   - Example: 'Engineered automated Meta Ads tool' → 'Engineered automated Meta Ads campaign tool using Python and AI frameworks'\n"
            "   - DO NOT change it to something unrelated like 'Built ML models'\n"
            "6. INTELLIGENT SKILL ENHANCEMENT:\n"
            "   - FIRST: Analyze the user's existing skills, projects, and job experience\n"
            "   - SECOND: Identify which job requirements are PROVABLY supported by their experience\n"
            "   - THIRD: Only add skills/keywords that are LOGICALLY IMPLIED by their actual work\n"
            "   - Example: If user built 'LLM applications' and 'AI assistant', they likely know frameworks like LangChain → OK to add\n"
            "   - Example: If user only has 'Frontend React', DO NOT add 'Kubernetes' or 'DevOps' → NOT implied\n"
            "   - YOU MAY add technical terms that describe what they already did (e.g., 'RAG' if they built retrieval systems)\n"
            "   - YOU MAY NOT add unrelated skills just because they're in the job description\n"
            "7. YOU MAY:\n"
            "   - Add relevant technical keywords to existing descriptions if supported by the work\n"
            "   - Slightly rephrase for better keyword matching (while keeping facts)\n"
            "   - Update summary/about sections to emphasize relevant skills they already have\n"
            "   - Reorder skills list to prioritize job-relevant ones (without adding fake skills)\n"
            "   - Add inferred skills that are clearly implied by their projects/experience\n"
            "8. Return ONLY valid JSON with EXACT same structure as input.\n"
        )
        
        user_prompt = (
            f"JOB DESCRIPTION:\n{payload.job_description}\n\n"
            f"RESUME (ANALYZE THEIR ACTUAL SKILLS AND EXPERIENCE):\n{json.dumps(payload.resume_json, indent=2)}\n\n"
            "INSTRUCTIONS:\n"
            "1. First, carefully read what the candidate has actually done in their experience and projects.\n"
            "2. Identify which job requirements they can demonstrably fulfill based on their work.\n"
            "3. Enhance descriptions by adding technical keywords ONLY if their experience supports it.\n"
            "4. You may add skills that are clearly implied (e.g., if they built LLM apps, 'LangChain' or 'RAG' are reasonable).\n"
            "5. Do NOT add skills that have no basis in their actual experience.\n"
            "6. Keep all original context and facts - just enhance with evidence-based keywords.\n"
        )
        
        print(f"  [Tailor] Rewriting resume for job alignment...")
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Cleanup JSON
        clean_json = response.strip()
        if "```json" in clean_json:
            clean_json = clean_json.split("```json")[1].split("```")[0]
        elif "```" in clean_json:
            clean_json = clean_json.split("```")[1].split("```")[0]
            
        try:
            tailored = json.loads(clean_json)
            
            # Validation: Check if all input keys are present in output
            def validate_structure(original: Any, tailored_dict: Any, path: str = "root") -> None:
                """Recursively validate and fix structure mismatches."""
                if isinstance(original, dict) and isinstance(tailored_dict, dict):
                    for key in original.keys():
                        if key not in tailored_dict:
                            print(f"  [Tailor] WARNING: Missing key '{key}' at {path}. Restoring original value.")
                            tailored_dict[key] = original[key]
                        else:
                            validate_structure(original[key], tailored_dict[key], f"{path}.{key}")
                elif isinstance(original, list) and isinstance(tailored_dict, list):
                    # Lists can change content but should maintain structure consistency
                    # For now, we allow list length changes as tailoring might add/remove skills
                    pass
                elif type(original) != type(tailored_dict):
                    # Type mismatch - this should never happen, log warning but don't crash
                    print(f"  [Tailor] WARNING: Type mismatch at {path}. Expected {type(original).__name__}, got {type(tailored_dict).__name__}.")
            
            validate_structure(payload.resume_json, tailored)
            return ResumeTailorOutput(tailored_json=tailored)
            
        except json.JSONDecodeError:
            print("  [Tailor] Error: LLM returned invalid JSON. Falling back to original.")
            return ResumeTailorOutput(tailored_json=payload.resume_json)

class ResumeDiffAgent(AgentContract[ResumeDiffInput, ResumeDiffOutput]):
    """
    Utility Agent: Compares two JSON objects and generates a Markdown diff report.
    """
    @property
    def name(self) -> str:
        return "resume-diff-v1"

    @property
    def input_schema(self) -> Type[ResumeDiffInput]:
        return ResumeDiffInput

    @property
    def output_schema(self) -> Type[ResumeDiffOutput]:
        return ResumeDiffOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: ResumeDiffInput) -> ResumeDiffOutput:
        print(f"  [Diff] Generating tailoring report...")
        
        def generate_diff(orig: Any, tail: Any, path: str = "") -> List[str]:
            diffs = []
            if isinstance(orig, dict) and isinstance(tail, dict):
                # Check all keys in original
                for k in orig.keys():
                    sub_path = f"{path}.{k}" if path else k
                    if k in tail:
                        diffs.extend(generate_diff(orig[k], tail[k], sub_path))
                    else:
                        diffs.append(f"### Removed: `{sub_path}`")
                # Check for extra keys in tailored (shouldn't happen with strict rules)
                for k in tail.keys():
                    if k not in orig:
                        sub_path = f"{path}.{k}" if path else k
                        diffs.append(f"### Added: `{sub_path}`")
            elif isinstance(orig, list) and isinstance(tail, list):
                # Compare lists (element by element or summary)
                if len(orig) != len(tail):
                    diffs.append(f"### List Size Change at `{path}`: {len(orig)} -> {len(tail)}")
                
                for i in range(min(len(orig), len(tail))):
                    diffs.extend(generate_diff(orig[i], tail[i], f"{path}[{i}]"))
            else:
                if str(orig).strip() != str(tail).strip():
                    diffs.append(f"#### `{path}`\n**Old:** {orig}\n\n**New:** {tail}\n---")
            return diffs

        diff_list = generate_diff(payload.original_json, payload.tailored_json)
        
        if not diff_list:
            report = "# Tailoring Report\n\nNo changes detected. The resume was already highly aligned."
        else:
            report = "# Tailoring Report\n\n" + "\n".join(diff_list)

        return ResumeDiffOutput(diff_md=report)
