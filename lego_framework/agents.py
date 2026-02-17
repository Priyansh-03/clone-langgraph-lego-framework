from typing import List, Type, Dict, Optional, Any
import os
import json
import hashlib
import time
import re
from pydantic import BaseModel, Field
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.context import Context
from lego_framework.utils.helpers import extract_json_from_text
from lego_framework.observability.trace_context import traceable_agent

# --- Schemas ---

class IRCleanerInput(BaseModel):
    input_resume_dir: str = "input_resume"
    input_jobs_dir: str = "jobs"
    output_dirs: List[str] = [
        "intermediate_json",
        "tailored_json",
        "output_tex",
        "output_pdf"
    ]

class IRCleanerOutput(BaseModel):
    status: str
    validated_dirs: List[str]
    input_hashes: Dict[str, str]

class ResumeParserInput(BaseModel):
    resume_text: str
    schema_path: str = "data/schemas/latex_schema.json"

class ResumeParserOutput(BaseModel):
    resume_json: Dict[str, Any] # Was parsed_json
    master_schema_version: str

class JobMatchEvaluatorInput(BaseModel):
    resume_json: Dict[str, Any]
    job_json: Dict[str, Any]

class JobMatchEvaluatorOutput(BaseModel):
    match_percent: float
    matched_keywords: List[str]

class ProfileToResumeInput(BaseModel):
    text_content: str

class DateTimeInput(BaseModel):
    timezone: str = "local"

class DateTimeOutput(BaseModel):
    current_time: str
    date_context: Dict[str, Any]

@traceable_agent
class ProfileToResumeAgent(AgentContract[ProfileToResumeInput, ResumeParserOutput]):
    """
    LLM Agent: Converts unstructured profile text (e.g. LinkedIn) into structured Resume JSON.
    """
    @property
    def name(self) -> str:
        return "profile-to-resume-v1"

    @property
    def input_schema(self) -> Type[ProfileToResumeInput]:
        return ProfileToResumeInput

    @property
    def output_schema(self) -> Type[ResumeParserOutput]:
        return ResumeParserOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: ProfileToResumeInput) -> ResumeParserOutput:
        llm = context.get_capability("llm_provider")
        
        system_prompt = (
            "You are an expert Data Structuring Agent.\n"
            "Your goal is to extract a structured Resume JSON from the provided text.\n"
            "RULES:\n"
            "1. Map the text to the standard schema: name, email, phone, skills, experience (company, role, duration, description), education.\n"
            "2. Preserve facts exactly. Do not invent dates or companies.\n"
            "3. If sections are missing, leave them empty.\n"
            "4. Return ONLY valid JSON.\n"
        )
        
        user_prompt = (
            f"PROFILE TEXT:\n{payload.text_content}\n\n"
            "Extract the Resume JSON."
        )
        
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Point 2: Robust JSON extraction
        resume_data = extract_json_from_text(response)
        if resume_data:
            return ResumeParserOutput(resume_json=resume_data, master_schema_version="1.0")
        else:
             raise RuntimeError("Failed to parse resume JSON from profile text.")


class JsonToFileInput(BaseModel):
    resume_json: dict
    output_format: str = "txt"  # txt, md, csv, etc.

class JsonToFileOutput(BaseModel):
    text_content: str
    file_path: str

@traceable_agent
class JsonToFileAgent(AgentContract[JsonToFileInput, JsonToFileOutput]):
    """
    LLM Agent: Converts JSON to formatted text file.
    """
    @property
    def name(self) -> str:
        return "json-to-file-v1"

    @property
    def input_schema(self) -> Type[JsonToFileInput]:
        return JsonToFileInput

    @property
    def output_schema(self) -> Type[JsonToFileOutput]:
        return JsonToFileOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: JsonToFileInput) -> JsonToFileOutput:
        llm = context.get_capability("llm_provider")
        
        format_instructions = {
            "txt": "Format as clean, human-readable plain text with proper sections and spacing.",
            "md": "Format as Markdown with headers, bullet points, and bold/italic emphasis where appropriate.",
            "csv": "Format as CSV with appropriate columns."
        }
        
        instruction = format_instructions.get(payload.output_format, format_instructions["txt"])
        
        system_prompt = (
            f"You are a document formatting agent. Convert the JSON data to {payload.output_format.upper()} format.\n"
            f"{instruction}\n"
            "RULES:\n"
            "1. Preserve ALL information from the JSON.\n"
            "2. Use professional formatting.\n"
            "3. Return ONLY the formatted content, no explanations.\n"
        )
        
        user_prompt = f"JSON DATA:\n{json.dumps(payload.resume_json, indent=2)}\n\nConvert to {payload.output_format}."
        
        text_content = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Save to results/text/ folder
        os.makedirs("results/text", exist_ok=True)
        file_path = f"results/text/resume.{payload.output_format}"
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(text_content)
        
        print(f"Saved {payload.output_format.upper()} to {file_path}")
        return JsonToFileOutput(text_content=text_content, file_path=file_path)


class TextToPdfInput(BaseModel):
    text_content: str
    output_filename: str = "resume.pdf"

class TextToPdfOutput(BaseModel):
    pdf_path: str

@traceable_agent
class TextToPdfAgent(AgentContract[TextToPdfInput, TextToPdfOutput]):
    """
    Simple Agent: Converts plain text to PDF using fpdf2.
    """
    @property
    def name(self) -> str:
        return "text-to-pdf-v1"

    @property
    def input_schema(self) -> Type[TextToPdfInput]:
        return TextToPdfInput

    @property
    def output_schema(self) -> Type[TextToPdfOutput]:
        return TextToPdfOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: TextToPdfInput) -> TextToPdfOutput:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.units import inch
        except ImportError:
            raise RuntimeError("reportlab not installed. Run: pip install reportlab")
        
        # Save to results/pdf/ folder
        os.makedirs("results/pdf", exist_ok=True)
        pdf_path = f"results/pdf/{payload.output_filename}"
        
        # Create PDF document
        doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                               rightMargin=72, leftMargin=72,
                               topMargin=72, bottomMargin=18)
        
        # Container for PDF elements
        story = []
        styles = getSampleStyleSheet()
        
        # Process text content
        for line in payload.text_content.split('\n'):
            if line.strip():
                # Clean text for reportlab (escape special chars)
                clean_line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                para = Paragraph(clean_line, styles['Normal'])
                story.append(para)
            else:
                story.append(Spacer(1, 0.2*inch))
        
        # Build PDF
        doc.build(story)
        print(f"Saved PDF to {pdf_path}")
        
        return TextToPdfOutput(pdf_path=pdf_path)

class TextFileSaverInput(BaseModel):
    text_content: str
    output_filename: str = "converted_document.txt"

class TextFileSaverOutput(BaseModel):
    file_path: str

class LinkedInFormatterInput(BaseModel):
    resume_json: Dict[str, Any]

class LinkedInFormatterOutput(BaseModel):
    text_content: str

class DocumentIngestionInput(BaseModel):
    file_path: str

class DocumentIngestionOutput(BaseModel):
    text_content: str
    resume_text: str = Field(..., description="Alias for text_content to satisfy some agents")




# --- Agents ---

@traceable_agent
class JobMatchEvaluator(AgentContract[JobMatchEvaluatorInput, JobMatchEvaluatorOutput]):
    """
    Non-LLM Agent (0 LLM calls)
    - Heuristic-based keyword overlap to calculate match_percent.
    """
    @property
    def name(self) -> str:
        return "job-match-evaluator-v1"

    @property
    def input_schema(self) -> Type[JobMatchEvaluatorInput]:
        return JobMatchEvaluatorInput

    @property
    def output_schema(self) -> Type[JobMatchEvaluatorOutput]:
        return JobMatchEvaluatorOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: JobMatchEvaluatorInput) -> JobMatchEvaluatorOutput:
        # Simple keyword extraction from JD
        jd_text = str(payload.job_json).lower()
        resume_text = str(payload.resume_json).lower()
        
        # Mock keyword extraction (improved in a real scenario)
        keywords = ["python", "java", "ai", "ml", "devops", "aws", "docker", "kubernetes", "sql", "react", "node"]
        matched = [k for k in keywords if k in jd_text and k in resume_text]
        
        # Simple heuristic
        jd_keywords = [k for k in keywords if k in jd_text]
        if not jd_keywords:
            score = 100.0 # No keywords to match against
        else:
            score = (len(matched) / len(jd_keywords)) * 100.0
            
        return JobMatchEvaluatorOutput(
            match_percent=round(score, 2),
            matched_keywords=matched
        )

@traceable_agent
class IRCleanerAgent(AgentContract[IRCleanerInput, IRCleanerOutput]):
    """
    Non-LLM Agent for filesystem hygiene and deterministic setup.
    - Removes old outputs.
    - Validates folder structure.
    - Hashes inputs to avoid duplicate work.
    """
    @property
    def name(self) -> str:
        return "ir-cleaner-v1"

    @property
    def input_schema(self) -> Type[IRCleanerInput]:
        return IRCleanerInput

    @property
    def output_schema(self) -> Type[IRCleanerOutput]:
        return IRCleanerOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: IRCleanerInput) -> IRCleanerOutput:
        # 1. Clean and Validate Directories
        validated = []
        for d in payload.output_dirs:
            if os.path.exists(d):
                # Clean contents but keep dir
                for f in os.listdir(d):
                    fp = os.path.join(d, f)
                    if os.path.isfile(fp):
                        os.remove(fp)
                print(f"Cleaned {d}")
            else:
                os.makedirs(d, exist_ok=True)
                print(f"Created {d}")
            validated.append(d)

        # 2. Hash Inputs
        hashes = {}
        # Hash resumes
        if os.path.exists(payload.input_resume_dir):
            for f in os.listdir(payload.input_resume_dir):
                if f.endswith(".pdf"):
                    fp = os.path.join(payload.input_resume_dir, f)
                    with open(fp, "rb") as rb:
                        hashes[f] = hashlib.md5(rb.read()).hexdigest()
        
        # Hash jobs
        if os.path.exists(payload.input_jobs_dir):
            for f in os.listdir(payload.input_jobs_dir):
                if f.endswith(".json"):
                    fp = os.path.join(payload.input_jobs_dir, f)
                    with open(fp, "rb") as rb:
                        hashes[f] = hashlib.md5(rb.read()).hexdigest()

        return IRCleanerOutput(
            status="Success",
            validated_dirs=validated,
            input_hashes=hashes
        )

@traceable_agent
class ResumeParserAgent(AgentContract[ResumeParserInput, ResumeParserOutput]):
    """
    LLM Agent (1 call per resume)
    - Raw text -> Structured Canonical JSON (Master Schema)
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
            "2. Preserve descriptions VERBATIM. If the resume has bullets, extract them as a LIST OF STRINGS in the description field (or use \\n separators if schema requires string).\n"
            "3. Extract ALL Skills, Certifications, and Awards found.\n"
            "4. If a field is missing, use empty string \"\" or empty list [].\n"
            "5. Return ONLY valid JSON.\n"
            "6. For Experience/Projects: If multiple bullets exist, return them as a list if the schema allows, or join with newlines.\n"
        )
        
        user_prompt = (
            f"SCHEMA:\n{json.dumps(schema_dict, indent=2)}\n\n"
            f"RAW RESUME TEXT:\n{payload.resume_text}\n\n"
            "Extract everything into the schema format above."
        )
        
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Point 2: Robust JSON extraction
        parsed = extract_json_from_text(response)
        if not parsed:
            raise RuntimeError("Failed to parse LLM response into schema JSON.")
        
        return ResumeParserOutput(
            resume_json=parsed,
            master_schema_version="1.0"
        )

class ResumeTailorInput(BaseModel):
    resume_json: Dict[str, Any]
    job_json: Dict[str, Any]
    match_percent: float

class ResumeTailorOutput(BaseModel):
    tailored_json: Dict[str, Any]

class JsonStructureGuardInput(BaseModel):
    resume_json: Dict[str, Any] # Was original_json
    tailored_json: Dict[str, Any]

class JsonStructureGuardOutput(BaseModel):
    is_valid: bool
    errors: List[str]

class ProfileManagerInput(BaseModel):
    resume_json: Dict[str, Any]
    profile_path: str = "input_profile/user_profile.json"

class ProfileManagerOutput(BaseModel):
    merged_json: Dict[str, Any]

class LatexMapperInput(BaseModel):
    view_model: Dict[str, Any] # The flat dict from ResumeViewModelAgent
    template_id: int
    templates_dir: str = "final_resume_templates"

class LatexMapperOutput(BaseModel):
    latex_content: str
    template_used: int

class HtmlMapperInput(BaseModel):
    view_model: Dict[str, Any]
    template_id: int

class HtmlMapperOutput(BaseModel):
    html_content: str
    template_used: int

class PdfCompilerInput(BaseModel):
    latex_content: str
    output_path: str
    template_id: int # To know which support files to use if any

class PdfCompilerOutput(BaseModel):
    pdf_path: str
    success: bool
    error_log: Optional[str] = None

class ResumeViewModelInput(BaseModel):
    resume_json: Dict[str, Any]
    template_id: int

class ResumeViewModelOutput(BaseModel):
    view_model: Dict[str, Any] # Flat dict of formatted LaTeX strings

# --- Agents ---

@traceable_agent
class ResumeTailorAgent(AgentContract[ResumeTailorInput, ResumeTailorOutput]):
    """
    LLM Agent (1 call per resume x job)
    - Rewrites values while preserving structure (keys, order, nesting).
    - Hard constraint: If match_percent >= 80 -> output == input.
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
        if payload.match_percent >= 80:
            print(f"Match percent {payload.match_percent} >= 80. Skipping tailoring.")
            return ResumeTailorOutput(tailored_json=payload.resume_json)

        llm = context.get_capability("llm_provider")
        
        system_prompt = (
            "You are a resume tailoring engine.\n"
            "CORE INVARIANT (NON-NEGOTIABLE):\n"
            "1. Output JSON structure MUST be IDENTICAL to input JSON structure.\n"
            "2. Keys, nesting, order MUST be identical.\n"
            "3. NO new sections, NO key renaming, NO new arrays/objects.\n"
            "4. ONLY string values may change.\n"
            "5. NO fabricated skills or projects. Reword existing content for relevance.\n"
            "6. DO NOT SUMMARIZE bullets into paragraphs. Keep them as distinct items/lines.\n"
            "7. Return ONLY valid JSON.\n"
        )
        
        user_prompt = (
            f"JOB DESCRIPTION:\n{json.dumps(payload.job_json, indent=2)}\n\n"
            f"INPUT RESUME JSON (STRUCTURE REFERENCE):\n{json.dumps(payload.resume_json, indent=2)}\n\n"
            "Tailor the string values only. Do NOT change any keys or structure."
        )
        
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # Point 2: Robust JSON extraction
        tailored = extract_json_from_text(response)
        if not tailored:
            print("Failed to parse LLM response as JSON. Returning original.")
            tailored = payload.resume_json
        
        return ResumeTailorOutput(tailored_json=tailored)

@traceable_agent
class JsonStructureGuardAgent(AgentContract[JsonStructureGuardInput, JsonStructureGuardOutput]):
    """
    Non-LLM Agent to enforce schema immutability.
    - Deep key equality.
    - Same nesting.
    - Same array sizes.
    """
    @property
    def name(self) -> str:
        return "json-structure-guard-v1"

    @property
    def input_schema(self) -> Type[JsonStructureGuardInput]:
        return JsonStructureGuardInput

    @property
    def output_schema(self) -> Type[JsonStructureGuardOutput]:
        return JsonStructureGuardOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: JsonStructureGuardInput) -> JsonStructureGuardOutput:
        errors = []
        self._check_structure(payload.resume_json, payload.tailored_json, "", errors)
        
        return JsonStructureGuardOutput(
            is_valid=len(errors) == 0,
            errors=errors
        )

    def _check_structure(self, orig: Any, tail: Any, path: str, errors: List[str]):
        if type(orig) != type(tail):
            errors.append(f"Type mismatch at {path}: {type(orig)} vs {type(tail)}")
            return

        if isinstance(orig, dict):
            orig_keys = set(orig.keys())
            tail_keys = set(tail.keys())
            
            if orig_keys != tail_keys:
                missing = orig_keys - tail_keys
                extra = tail_keys - orig_keys
                if missing: errors.append(f"Missing keys at {path}: {missing}")
                if extra: errors.append(f"Extra keys at {path}: {extra}")
            
            for k in orig_keys & tail_keys:
                self._check_structure(orig[k], tail[k], f"{path}.{k}", errors)
        
        elif isinstance(orig, list):
            # For lists, we compare matching indices
            min_len = min(len(orig), len(tail))
            if len(orig) != len(tail):
                errors.append(f"List length mismatch at {path}: {len(orig)} vs {len(tail)}")
            
            for i in range(min_len):
                self._check_structure(orig[i], tail[i], f"{path}[{i}]", errors)

@traceable_agent
class ProfileManagerAgent(AgentContract[ProfileManagerInput, ProfileManagerOutput]):
    """
    Non-LLM Agent: Merges static user profile data into the resume JSON.
    Profile data takes precedence over parsed data for specific fields.
    """
    @property
    def name(self) -> str:
        return "profile-manager-v1"

    @property
    def input_schema(self) -> Type[ProfileManagerInput]:
        return ProfileManagerInput

    @property
    def output_schema(self) -> Type[ProfileManagerOutput]:
        return ProfileManagerOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: ProfileManagerInput) -> ProfileManagerOutput:
        resume_data = payload.resume_json.copy()
        
        if os.path.exists(payload.profile_path):
            try:
                with open(payload.profile_path, 'r') as f:
                    profile_data = json.load(f)
                
                print(f"  -> Merging profile data from {payload.profile_path}")
                
                # 1. Merge Basics (Contact Info, Summary, etc.)
                basics = profile_data.get("basics", {})
                
                # Map basics to root keys or properties
                basic_map = {
                    "fullName": ["NAME", "name", "full_name"],
                    "role": ["JOB_TITLE", "role", "title"],
                    "email": ["EMAIL", "email"],
                    "phoneNumber": ["PHONE", "phone", "mobile"],
                    "location": ["LOCATION", "address", "city"],
                    "linkedInUrl": ["LINKEDIN_ID", "linkedin"],
                    "professionalSummary": ["SUMMARY", "summary", "profile", "about_me"]
                }
                
                for p_key, targets in basic_map.items():
                    val = basics.get(p_key)
                    if val:
                        self._set_value(resume_data, targets, val)
                
                # 2. Merge Complex Lists (Overwrite if present in profile)
                # Experience
                if profile_data.get("workExperience"):
                    new_exp = []
                    for item in profile_data["workExperience"]:
                        s_date = item.get("startDate", "")
                        e_date = item.get("endDate", "")
                        duration = f"{s_date} - {e_date}" if s_date or e_date else ""
                        
                        # Combine description and bullets for ViewModel
                        desc_list = []
                        if item.get("workDescription"):
                            desc_list.append(item["workDescription"])
                        
                        # Add bullets from workDone or achievements
                        highlights = item.get("workDone") or item.get("achievements") or []
                        if isinstance(highlights, list):
                            desc_list.extend(highlights)
                        
                        entry = {
                            "company": item.get("organization"),
                            "role": item.get("role"),
                            "start_date": s_date,
                            "end_date": e_date,
                            "duration": duration, 
                            "location": item.get("location", ""),
                            "description": desc_list, # List of strings for bullets
                            "highlights": highlights # Keep raw highlights just in case
                        }
                        new_exp.append(entry)
                    
                    resume_data["EXPERIENCE_ENTRIES"] = new_exp 
                    if "experience" in resume_data:
                        resume_data["experience"] = new_exp

                # Education
                if profile_data.get("education"):
                    new_edu = []
                    for item in profile_data["education"]:
                        s_date = item.get("startDate", "")
                        e_date = item.get("endDate", "")
                        duration = f"{s_date} - {e_date}" if s_date or e_date else ""

                        entry = {
                            "institution": item.get("institution"),
                            "university": item.get("institution"), 
                            "degree": item.get("degree"),
                            "start_date": s_date,
                            "end_date": e_date,
                            "duration": duration, 
                            "location": item.get("location", "")
                        }
                        new_edu.append(entry)
                    
                    resume_data["EDUCATION_ENTRIES"] = new_edu
                    if "education" in resume_data:
                         resume_data["education"] = new_edu

                # Projects
                if profile_data.get("projects"):
                    new_proj = []
                    for item in profile_data["projects"]:
                        # projects in 10.html are simple lists
                        desc_list = []
                        if item.get("projectDescription"):
                             desc_list.append(item["projectDescription"])
                        if item.get("technologiesUsed"):
                             desc_list.append(f"Technologies: {item['technologiesUsed']}")
                        
                        resps = item.get("projectResponsibilities") or []
                        if isinstance(resps, list):
                            desc_list.extend(resps)
                            
                        entry = {
                            "name": item.get("name"),
                            "role": item.get("role"), 
                            "description": desc_list # List of strings
                        }
                        new_proj.append(entry)
                        
                    resume_data["PROJECT_ENTRIES"] = new_proj
                    if "projects" in resume_data:
                        resume_data["projects"] = new_proj
                
                # Skills
                if profile_data.get("skills"):
                    # Merge technical, soft, core into one list or keep separate?
                    # View Model expects "TECHNICAL_SKILLS_TAGS" as a list of strings
                    all_skills = []
                    rt_skills = profile_data["skills"]
                    
                    for cat in ["technicalSkills", "softSkills", "coreCompetencies"]:
                        if rt_skills.get(cat):
                           for s in rt_skills[cat]:
                               if isinstance(s, dict) and "skillName" in s:
                                   all_skills.append(s["skillName"])
                               elif isinstance(s, str):
                                   all_skills.append(s)
                    
                    if all_skills:
                        resume_data["TECHNICAL_SKILLS_TAGS"] = all_skills
                        # Map to raw skills if needed
                        if "skills" in resume_data:
                             resume_data["skills"] = all_skills

            except Exception as e:
                print(f"  Warning: Failed to load profile data: {e}")
        else:
             print(f"  Warning: Profile file {payload.profile_path} not found. Skipping merge.")

        # Point 3: Final Schema Alignment Check
        # Ensure standard keys exist even if empty
        for key in ["TECHNICAL_SKILLS_TAGS", "EXPERIENCE_ENTRIES", "PROJECT_ENTRIES", "EDUCATION_ENTRIES"]:
            if key not in resume_data:
                resume_data[key] = []

        return ProfileManagerOutput(merged_json=resume_data)

    def _set_value(self, data: Dict, targets: List[str], value: Any):
        """Helper to find first matching key and set value"""
        # 1. Try root keys
        for t in targets:
            if t in data:
                data[t] = value
                return
        
        # 2. Try properties/basics
        if "properties" in data:
             for t in targets:
                if t in data["properties"]:
                    data["properties"][t] = value
                    return
        
        # 3. If not found, create at root using first target
        data[targets[0]] = value

@traceable_agent
class ResumeViewModelAgent(AgentContract[ResumeViewModelInput, ResumeViewModelOutput]):
    """
    Expert Agent: Converts raw/tailored JSON into a FLAT 'View Model' dictionary.
    This agent holds the knowledge of HOW to format data for LaTeX (bullets, escaping, etc).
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

        def _html_escape(text: Any) -> str:
            if text is None: return ""
            text = str(text)
            return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")

        def get_val(keys: List[str], default: Any = "") -> Any:
            all_keys = []
            for k in keys:
                all_keys.extend([k, k.lower(), k.upper()])
            
            def deep_find(data: Any) -> Any:
                if not isinstance(data, dict): return None
                for k in all_keys:
                    if k in data:
                        val = data[k]
                        if val is not None: return val
                for wrapper in ["properties", "Master Schema", "MasterSchema"]:
                    if wrapper in data:
                        res = deep_find(data[wrapper])
                        if res is not None: return res
                for k, v in data.items():
                    if isinstance(v, dict) and k not in ["properties"]:
                        res = deep_find(v)
                        if res is not None: return res
                return None
            result = deep_find(resume_json)
            return result if result is not None else default

        # 1. Extraction & Formatting Logic
        full_name = get_val(["FULL_NAME", "name"], "Your Name")
        if isinstance(full_name, dict):
            full_name = full_name.get("FULL_NAME", full_name.get("name", "Your Name"))
            
        first_name = get_val(["FIRST_NAME"], full_name.split()[0] if isinstance(full_name, str) and full_name.split() else "")
        last_name = get_val(["LAST_NAME"], full_name.split()[-1] if isinstance(full_name, str) and len(full_name.split()) > 1 else "")
        
        email = get_val(["EMAIL"], "example@email.com")
        if isinstance(email, dict): email = email.get("EMAIL", "example@email.com")
        phone = get_val(["PHONE"], "")
        if isinstance(phone, dict): phone = phone.get("PHONE", "")
        location = get_val(["LOCATION", "ADDRESS"], "")
        website = get_val(["WEBSITE"], "")
        linkedin = get_val(["LINKEDIN_ID"], "")
        github = get_val(["GITHUB_ID"], "")
        
        summary = get_val(["SUMMARY", "ABOUT_ME"], "")
        if isinstance(summary, dict): summary = summary.get("SUMMARY", summary.get("ABOUT_ME", ""))
        if isinstance(summary, list): summary = " ".join(str(s) for s in summary)

        # 2. Complex Formatters (Move logic from Capability to Agent)
        def format_exp(exp_list):
            if not exp_list or not isinstance(exp_list, list): return ""
            items = []
            for entry in exp_list:
                if isinstance(entry, dict):
                    # HTML Formatting
                    if template_id == 10:
                        title = _html_escape(entry.get("role", entry.get("title", "Role")))
                        company = _html_escape(entry.get("company", ""))
                        duration = _html_escape(entry.get("duration", ""))
                        desc_raw = entry.get("description", "")
                        
                        bullets = ""
                        if isinstance(desc_raw, list):
                            bullets = "\n".join([f"                            <li>{_html_escape(d)}</li>" for d in desc_raw])
                        elif desc_raw:
                            bullets = f"                            <li>{_html_escape(desc_raw)}</li>"
                            
                        item = f"""
                <div class="item">
                    <div class="org-info">
                        <div class="role-org">
                            <h4 class="job-role">{title}</h4>
                        </div>
                        <span class="session">
                            ({duration})
                        </span>
                    </div>
                    <h6 class="company">{company}<span> </span></h6>
                    
                    <div class="work-done">
                        <ul>
{bullets}
                        </ul>
                    </div>
                </div>"""
                        items.append(item)
                    
                    # LaTeX Formatting
                    else:
                        title = _latex_escape(entry.get("role", entry.get("title", "Role")))
                        company = _latex_escape(entry.get("company", ""))
                        duration = _latex_escape(entry.get("duration", ""))
                        desc_raw = entry.get("description", "")
                        if isinstance(desc_raw, list):
                            bullets = "\n".join([f"\\resumeItem{{{_latex_escape(d)}}}" for d in desc_raw])
                            desc = f"\\resumeItemListStart\n{bullets}\n\\resumeItemListEnd"
                        else:
                            desc = _latex_escape(desc_raw)
                        if template_id in [4, 6, 9]:
                            items.append(f"\\resumeSubheading{{{title}}}{{{duration}}}{{{company}}}{{}}\n{desc}")
                        else:
                            items.append(f"\\textbf{{{title}}} at {company}\n{desc}")
            return "\n".join(items)

        def format_edu(edu_data):
            if not edu_data: return ""
            if isinstance(edu_data, list):
                return "\n".join([format_edu(e) for e in edu_data])
            if isinstance(edu_data, dict):
                # HTML Formatting
                if template_id == 10:
                    degree = _html_escape(edu_data.get("degree", ""))
                    university = _html_escape(edu_data.get("university", ""))
                    duration = _html_escape(edu_data.get("duration", ""))
                    return f"""
                    <li class="list-style-none">
                        <span class="course">{degree}</span>
                        <div class="inst">
                            {university}
                        </div>
                    </li>"""

                # LaTeX Formatting
                degree = _latex_escape(edu_data.get("degree", ""))
                university = _latex_escape(edu_data.get("university", ""))
                duration = _latex_escape(edu_data.get("duration", ""))
                gpa = _latex_escape(edu_data.get("gpa", ""))
                if template_id in [4, 6, 9]:
                    return f"\\resumeSubheading{{{university}}}{{{duration}}}{{{degree}}}{{{gpa}}}"
                return f"\\textbf{{{degree}}} from {university} ({duration})"
            
            return _html_escape(str(edu_data)) if template_id == 10 else _latex_escape(str(edu_data))

        def format_proj(proj_list):
            if not proj_list or not isinstance(proj_list, list): return ""
            items = []
            for p in proj_list:
                if isinstance(p, dict):
                    # HTML Formatting
                    if template_id == 10:
                        name = _html_escape(p.get("name", "Project"))
                        desc_raw = p.get("description", "")
                        
                        bullets = ""
                        if isinstance(desc_raw, list):
                            bullets = "\n".join([f"                        <li>{_html_escape(d)}</li>" for d in desc_raw])
                        elif desc_raw:
                             bullets = f"                        <li>{_html_escape(desc_raw)}</li>"
                        
                        item = f"""
                <span class="item" style="margin-bottom: 10px; display: block;">
                    <strong>{name}</strong>
                    <ul>
{bullets}
                    </ul>
                </span>"""
                        items.append(item)

                    # LaTeX Formatting
                    else:
                        name = _latex_escape(p.get("name", "Project"))
                        desc = _latex_escape(p.get("description", ""))
                        url = _latex_escape(p.get("url", ""))
                        if template_id in [4, 6, 9]:
                            header = f"\\textbf{{{name}}}"
                            if url: header += f" $|$ \\href{{{url}}}{{Link}}"
                            items.append(f"\\resumeProjectHeading{{{header}}}{{}}\n\\resumeItemListStart\n\\resumeItem{{{desc}}}\n\\resumeItemListEnd")
                        else:
                            items.append(f"\\textbf{{{name}}}: {desc}")
            return "\n".join(items)

        def format_certs(certs):
            if not certs or not isinstance(certs, list): return ""
            if template_id == 10:
                items = [f"<li>{_html_escape(str(c))}</li>" for c in certs]
                return "\n".join(items)
            items = [f"\\resumeItem{{{_latex_escape(str(c))}}}" for c in certs]
            return "\\resumeItemListStart\n" + "\n".join(items) + "\n\\resumeItemListEnd"

        # 3. Skills
        skills_tags = get_val(["TECHNICAL_SKILLS_TAGS", "SKILLS_LIST"], [])
        if isinstance(skills_tags, list):
            skills_str = ", ".join(str(s) for s in skills_tags)
        else:
            skills_str = str(skills_tags)
        
        languages = get_val(["LANGUAGES"], "")

        # Bubble skills
        bubble = {}
        s_list = [s.strip() for s in skills_str.replace('\n', ', ').split(",") if s.strip()]
        for i in range(5):
            bubble[f"SKILL_{i+1}"] = _latex_escape(s_list[i]) if i < len(s_list) else ""

        # Assemble View Model
        esc = _html_escape if template_id == 10 else _latex_escape
        
        # HTML Specific Lists
        summary_points = ""
        if template_id == 10 and isinstance(summary, str):
            # Split summary by sentences or newlines for bullet points if it's a long text
             summary_points = f"<li>{esc(summary)}</li>"
        
        view_model = {
            "FULL_NAME": esc(full_name),
            "FIRST_NAME": esc(first_name),
            "LAST_NAME": esc(last_name),
            "EMAIL": esc(email),
            "PHONE": esc(phone),
            "LOCATION": esc(location),
            "WEBSITE": esc(website),
            "LINKEDIN_ID": esc(linkedin),
            "GITHUB_ID": esc(github),
            "SUMMARY": esc(summary),
            "SUMMARY_POINTS": summary_points, # Added for HTML
            "JOB_TITLE": esc(get_val(["JOB_TITLE", "TAGLINE"], "Professional")), # Added for HTML
            "EXPERIENCE_ENTRIES": format_exp(get_val(["EXPERIENCE_ENTRIES"], [])),
            "POSITION_ENTRIES": format_exp(get_val(["EXPERIENCE_ENTRIES"], [])),
            "EDUCATION_ENTRIES": format_edu(get_val(["EDUCATION_ENTRIES"], [])),
            "PROJECT_ENTRIES": format_proj(get_val(["PROJECT_ENTRIES"], [])),
            "CERTIFICATION_ENTRIES": format_certs(get_val(["CERTIFICATION_ENTRIES"], [])),
            "ACHIEVEMENT_ENTRIES": format_certs(get_val(["ACHIEVEMENTS", "ACHIEVEMENT_ENTRIES"], [])), # Reuse certs formatter for simple list
            "TECHNICAL_SKILLS_TAGS": esc(skills_str) if template_id != 10 else "\n".join([f"<li>{esc(s.strip())}</li>" for s in skills_str.split(',') if s.strip()]),
            "LANGUAGES": esc(languages),
            **bubble
        }
        
        return ResumeViewModelOutput(view_model=view_model)

@traceable_agent
class LatexMapperAgent(AgentContract[LatexMapperInput, LatexMapperOutput]):
    """
    Expert Agent: Maps Variables to Template using the renderer capability.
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
        
        # Pure replacement now
        latex_content = renderer.map_json_to_template(
            resume_json=payload.view_model,
            template_id=payload.template_id
        )
        
        return LatexMapperOutput(
            latex_content=latex_content,
            template_used=payload.template_id
        )

@traceable_agent
class HtmlMapperAgent(AgentContract[HtmlMapperInput, HtmlMapperOutput]):
    """
    Expert Agent: Maps Variables to HTML Template using the html_renderer capability.
    """
    @property
    def name(self) -> str:
        return "html-mapper-v1"

    @property
    def input_schema(self) -> Type[HtmlMapperInput]:
        return HtmlMapperInput

    @property
    def output_schema(self) -> Type[HtmlMapperOutput]:
        return HtmlMapperOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["html_renderer"]

    def run(self, context: Context, payload: HtmlMapperInput) -> HtmlMapperOutput:
        renderer = context.get_capability("html_renderer")
        
        html_content = renderer.map_json_to_template(
            resume_json=payload.view_model,
            template_id=payload.template_id
        )
        
        return HtmlMapperOutput(
            html_content=html_content,
            template_used=payload.template_id
        )

@traceable_agent
class PdfCompilerAgent(AgentContract[PdfCompilerInput, PdfCompilerOutput]):
    """
    Expert Agent: Compiles LaTeX into PDF using the compiler capability.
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
    
@traceable_agent
class TextFileSaverAgent(AgentContract[TextFileSaverInput, TextFileSaverOutput]):
    """
    Simple Agent: Saves text content to a file.
    """
    @property
    def name(self) -> str:
        return "text-file-saver-v1"

    @property
    def input_schema(self) -> Type[TextFileSaverInput]:
        return TextFileSaverInput

    @property
    def output_schema(self) -> Type[TextFileSaverOutput]:
        return TextFileSaverOutput

    @property
    def required_capabilities(self) -> List[str]:
        return []

    def run(self, context: Context, payload: TextFileSaverInput) -> TextFileSaverOutput:
        results_dir = "results"
        os.makedirs(results_dir, exist_ok=True)
        path = os.path.join(results_dir, payload.output_filename)
        
        with open(path, "w") as f:
            f.write(payload.text_content)
            
        print(f"Saved text to {path}")
        return TextFileSaverOutput(file_path=path)


class DeepResearchInput(BaseModel):
    topic: str

class DeepResearchOutput(BaseModel):
    report_content: str

class WebSearchInput(BaseModel):
    query: str

class WebSearchOutput(BaseModel):
    search_summary: str

@traceable_agent
class DeepResearchAgent(AgentContract[DeepResearchInput, DeepResearchOutput]):
    """
    LLM Agent: Researches a topic using web search and generates a report.
    """
    @property
    def name(self) -> str:
        return "deep-research-v1"

    @property
    def input_schema(self) -> Type[DeepResearchInput]:
        return DeepResearchInput

    @property
    def output_schema(self) -> Type[DeepResearchOutput]:
        return DeepResearchOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider", "web_search"]

    def run(self, context: Context, payload: DeepResearchInput) -> DeepResearchOutput:
        llm = context.get_capability("llm_provider")
        search = context.get_capability("web_search")
        
        # 1. Generate Search Queries
        # Using the prompt from research_task in tasks.yaml
        research_description = (
            f"Conduct a thorough research about {payload.topic}\n"
            "Make sure you find any interesting and relevant information given and with current competitors in market\n"
            "the current year is 2026."
        )
        
        query_prompt = (
            f"Based on this research goal:\n{research_description}\n\n"
            "Generate 3 diverse search queries to find this information.\n"
            "Return ONLY a JSON list of strings."
        )

        try:
            q_response = llm.generate(prompt=query_prompt, system_message="You are a research assistant.")
            queries = json.loads(q_response.strip().replace("```json", "").replace("```", ""))
            if isinstance(queries, list):
                 queries = queries[:3]
            else:
                 queries = [payload.topic]
        except:
            queries = [payload.topic]
            
        print(f"Researching: {queries}")
        
        # 2. Execute Searches
        findings = []
        for q in queries:
            results = search.search(q, max_results=2)
            for r in results:
                findings.append(f"Source: {r['title']}\nURL: {r['href']}\nContent: {r['body']}\n")
        
        context_text = "\n---\n".join(findings)
        
        # 3. Synthesize Report
        # Using the prompt from reporting_task in tasks.yaml
        reporting_description = (
            f"Based on the report on {payload.topic}, create a well written tabular structure report if possible. the report should be having atleast 10 points.\n"
            "Output Requirements:\n"
            "A fully fledged report in tabular format if possible with the main topics, each with a full section of information and key features.\n"
            "Formatted as markdown without '```'"
        )
        
        report_prompt = (
            f"{reporting_description}\n\n"
            f"SEARCH RESULTS:\n{context_text}\n"
        )
        
        report = llm.generate(prompt=report_prompt, system_message="You are a reporting analyst.")
        
        # Ensure output is text file compatible
        # The user wants all output files to be .txt (default). 
        # The planner saves this via TextFileSaverAgent, but we produce the content here.
        
        return DeepResearchOutput(report_content=report)

@traceable_agent
class WebSearchAgent(AgentContract[WebSearchInput, WebSearchOutput]):
    """
    LLM Agent: Performs a quick web search to find live facts, weather, or specific information.
    """
    @property
    def name(self) -> str:
        return "web-search-v1"

    @property
    def input_schema(self) -> Type[WebSearchInput]:
        return WebSearchInput

    @property
    def output_schema(self) -> Type[WebSearchOutput]:
        return WebSearchOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider", "web_search"]

    def run(self, context: Context, payload: WebSearchInput) -> WebSearchOutput:
        llm = context.get_capability("llm_provider")
        search = context.get_capability("web_search")
        
        print(f"Quick Search: {payload.query}")
        
        # 1. Execute Search
        raw_results = search.search(payload.query, max_results=3)
        findings = []
        for r in raw_results:
            findings.append(f"Title: {r['title']}\nSnippet: {r['body']}")
        
        context_text = "\n\n".join(findings)
        
        # 2. Summarize
        system_prompt = (
            "You are a helpful assistant providing quick, factual answers based on search results.\n"
            "Provide a concise summary answering the user's query exactly.\n"
            "If it's about weather, time, or a person's current status, highlight that."
        )
        
        user_prompt = (
            f"QUERY: {payload.query}\n\n"
            f"SEARCH RESULTS:\n{context_text}\n\n"
            "Provide a concise summary."
        )
        
        summary = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        return WebSearchOutput(search_summary=summary)

@traceable_agent
class DateTimeAgent(AgentContract[DateTimeInput, DateTimeOutput]):
    """
    Utility Agent: Retrives current date and time.
    """
    @property
    def name(self) -> str:
        return "DateTimeAgent"

    @property
    def input_schema(self) -> Type[DateTimeInput]:
        return DateTimeInput

    @property
    def output_schema(self) -> Type[DateTimeOutput]:
        return DateTimeOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["datetime_provider"]

    def run(self, context: Context, payload: DateTimeInput) -> DateTimeOutput:
        dt = context.get_capability("datetime_provider")
        return DateTimeOutput(
            current_time=dt.get_now(),
            date_context=dt.get_context()
        )

@traceable_agent
class LinkedInFormatterAgent(AgentContract[LinkedInFormatterInput, LinkedInFormatterOutput]):
    """
    LLM Agent: Converts resume JSON into an engaging LinkedIn post/summary.
    """
    @property
    def name(self) -> str:
        return "linkedin-formatter-v1"

    @property
    def input_schema(self) -> Type[LinkedInFormatterInput]:
        return LinkedInFormatterInput

    @property
    def output_schema(self) -> Type[LinkedInFormatterOutput]:
        return LinkedInFormatterOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: LinkedInFormatterInput) -> LinkedInFormatterOutput:
        llm = context.get_capability("llm_provider")
        
        # Integrating exact tasks from tasks.yaml
        
        # 1. Profile Analyzer Task
        analyzer_task = (
            "1. PROFILE STRATEGY (Analyzer):\n"
            "   Analyze the data. FOR EACH SECTION, provide a specific brief:\n"
            "   - HEADLINE BRIEF: Suggest a 'catchy' hook.\n"
            "   - ABOUT BRIEF: Define narrative and bullet points.\n"
            "   - EXPERIENCE BRIEF: Identify multiple roles at same company. Define 'Career Progression Strategy'.\n"
            "   - SKILLS BRIEF: Strategic keywords to emphasize.\n"
        )
        
        # 2. Headline Writer Task
        headline_task = (
            "2. HEADLINE (Writer):\n"
            "   Write a catchy LinkedIn headline.\n"
            "   STRICT RULES:\n"
            "   - Do NOT just list titles. Make it 'catchy' and attention-grabbing.\n"
            "   - Keep it professional but high-converting.\n"
        )
        
        # 3. About Writer Task
        about_task = (
            "3. ABOUT SECTION (Writer):\n"
            "   Write the LinkedIn About section.\n"
            "   STRICT RULES:\n"
            "   - Use a mix of professional narrative paragraphs.\n"
            "   - MANDATORY: Use bullet points (pointers) to highlight key achievements.\n"
            "   - Make it easy to scan.\n"
        )
        
        # 4. Experience Writer Task
        experience_task = (
            "4. EXPERIENCE SECTION (Writer):\n"
            "   Optimize and write experience descriptions.\n"
            "   ABSOLUTE RULES:\n"
            "   - PRESERVE ALL fields: company, role, duration, location.\n"
            "   - ACHIEVEMENTS: Optimize with power verbs/metrics.\n"
            "   - SAME COMPANY GROWTH: If multiple roles at one company, ensure descriptions are separate and distinct. Highlight promotion/growth.\n"
            "   - OPTIMIZATION: Use professional terms. Do NOT invent facts.\n"
        )
        
        # 5. Skills Writer Task
        skills_task = (
            "5. SKILLS SECTION (Writer):\n"
            "   Optimize the skills list.\n"
            "   - Identify mission-critical skills.\n"
            "   - REMOVE redundant ones.\n"
            "   - ADD up to 10 niche/high-impact skills traceable to experience.\n"
            "   - REORDER for maximum impact. 15-25 total.\n"
        )

        system_prompt = (
            "You are an expert LinkedIn Profile Crew. Your goal is to transform a raw resume into a high-impact LinkedIn profile by executing the following tasks sequentially:\n\n"
            f"{analyzer_task}\n"
            f"{headline_task}\n"
            f"{about_task}\n"
            f"{experience_task}\n"
            f"{skills_task}\n"
            "\n"
            "FINAL OUTPUT:\n"
            "Produce the final result as a clean, formatted MARKDOWN document containing the Headline, About, Experience, and Skills sections."
        )
        
        user_prompt = (
            f"RESUME DATA:\n{json.dumps(payload.resume_json, indent=2)}\n\n"
            "Execute the Crew tasks and generate the LinkedIn profile."
        )
        
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        return LinkedInFormatterOutput(text_content=response)


@traceable_agent
class DocumentIngestionAgent(AgentContract[DocumentIngestionInput, DocumentIngestionOutput]):
    """
    Universal Agent: Reads a document (PDF) and extracts text.
    Provides standard 'resume_text' and 'text_content' for downstream agents.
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
        # Ensure file exists
        if not os.path.exists(payload.file_path):
            raise FileNotFoundError(f"File not found: {payload.file_path}")
            
        print(f"  [Extract] Reading: {payload.file_path}")
        text = reader.extract_text(payload.file_path)
        
        # We return both aliases to satisfy different agent requirements
        return DocumentIngestionOutput(
            text_content=text,
            resume_text=text
        )


