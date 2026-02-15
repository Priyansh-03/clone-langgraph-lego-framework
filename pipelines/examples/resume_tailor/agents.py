from typing import List, Type, Optional, Any, Dict
from pydantic import BaseModel
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.context import Context
from lego_framework.examples.resume_tailor.capabilities import PDFReader, LLMProvider, DocumentStore

# --- 1. Document Parsing Schemas ---

class DocumentParseInput(BaseModel):
    file_path: str
    document_type: str  # "resume" | "linkedin" | "generic"
    source: Optional[str] = None

class DocumentArtifact(BaseModel):
    document_id: str
    text: str
    metadata: Dict[str, Any]

# --- 2. Downstream Schemas ---

class JobInput(BaseModel):
    job_text: str

class AnalaysisOutput(BaseModel):
    requirements: List[str]

class JobFitResult(BaseModel):
    """Job fit analysis result (imported from job_fit.agents)"""
    job_id: str
    is_potential_fit: bool
    matched_skills: List[str]
    missing_skills: List[str]
    reasoning: str

class TailorInput(BaseModel):
    resume_text: str
    job_id: str
    job_title: str
    job_description: str
    matched_skills: List[str]
    missing_skills: List[str]

class TailorOutput(BaseModel):
    tailored_resume_text: str
    job_id: str
    changes_summary: str  # Summary of what was modified

# --- 3. Agents ---

class DocumentParseAgent(AgentContract[DocumentParseInput, DocumentArtifact]):
    @property
    def name(self) -> str: return "document-parser-v1"
    
    @property
    def input_schema(self) -> Type[DocumentParseInput]: return DocumentParseInput
    
    @property
    def output_schema(self) -> Type[DocumentArtifact]: return DocumentArtifact
    
    @property
    def required_capabilities(self) -> List[str]:
        return ["pdf_reader", "document_store"]

    def run(self, context: Context, payload: DocumentParseInput) -> DocumentArtifact:
        # 1. Resolve Reader
        reader: PDFReader = context.get_capability("pdf_reader")
        
        # 2. Extract
        text = reader.extract_text(payload.file_path)
        
        # 3. Resolve Store
        store: DocumentStore = context.get_capability("document_store")
        
        # 4. Persist
        meta = {
            "type": payload.document_type, 
            "source": payload.source,
            "original_path": payload.file_path
        }
        doc_id = store.save(text, meta)
        
        # 5. Return Artifact
        return DocumentArtifact(
            document_id=doc_id,
            text=text,
            metadata=meta
        )

class JobAnalyzerAgent(AgentContract[JobInput, AnalaysisOutput]):
    @property
    def name(self) -> str: return "job_analyzer_v1"
    @property
    def input_schema(self) -> Type[JobInput]: return JobInput
    @property
    def output_schema(self) -> Type[AnalaysisOutput]: return AnalaysisOutput
    @property
    def required_capabilities(self) -> List[str]: return ["llm"]

    def run(self, context: Context, payload: JobInput) -> AnalaysisOutput:
        llm: LLMProvider = context.get_capability("llm")
        llm.generate(f"Analyze: {payload.job_text}")
        return AnalaysisOutput(requirements=["Python", "Lego Architecture", "Communication"])

class ResumeTailorAgent(AgentContract[TailorInput, TailorOutput]):
    @property
    def name(self) -> str: return "resume_tailor_v1"
    @property
    def input_schema(self) -> Type[TailorInput]: return TailorInput
    @property
    def output_schema(self) -> Type[TailorOutput]: return TailorOutput
    @property
    def required_capabilities(self) -> List[str]: return ["llm"]

    def run(self, context: Context, payload: TailorInput) -> TailorOutput:
        llm: LLMProvider = context.get_capability("llm")
        
        # Construct detailed tailoring prompt with JD-specific prioritization
        prompt = f"""
        You are an expert resume writer. Tailor the following resume for this specific job.
        
        JOB DETAILS:
        Title: {payload.job_title}
        Job ID: {payload.job_id}
        Description: {payload.job_description}
        
        MATCHED SKILLS (PRIORITIZE THESE): {', '.join(payload.matched_skills)}
        MISSING SKILLS (add if relevant): {', '.join(payload.missing_skills)}
        
        ORIGINAL RESUME:
        {payload.resume_text}
        
        CRITICAL INSTRUCTIONS:
        1. Return the COMPLETE tailored resume with ALL sections (Summary, Skills, Experience, Projects, Education, Certifications)
        
        2. PRIORITIZE based on job requirements:
           - If the JD emphasizes Flutter → highlight Flutter projects and skills first
           - If the JD emphasizes Sales → emphasize sales-related achievements
           - If the JD emphasizes Backend → prioritize backend development experience
           - Reorder skills list to put MATCHED SKILLS at the top
        
        3. SKILLS SECTION:
           - Put MATCHED SKILLS first in the skills list
           - Add MISSING SKILLS only if they are genuinely relevant to the candidate's background
           - Use exact keywords from the job description
           - DO NOT invent skills the candidate doesn't have
        
        4. EXPERIENCE & PROJECTS:
           - Reword bullet points to emphasize MATCHED SKILLS
           - Use keywords from the job description naturally
           - Quantify achievements where possible
           - Keep all original bullet points but reorder/reword for relevance
        
        5. TRUTHFULNESS:
           - DO NOT fabricate experience, skills, or achievements
           - Only emphasize and reorder existing content
           - Use the candidate's actual background
        
        6. Include ALL sections and details from the original resume
        
        CRITICAL: Return the FULL, COMPLETE tailored resume text with all sections and details.
        Each job description should get a uniquely tailored resume that prioritizes what that specific job needs.
        
        Format: Plain text with clear section headers (no JSON, no markdown code blocks).
        """
        
        tailored_text = llm.generate(prompt)
        
        # Generate summary of changes
        changes_summary = f"Emphasized {len(payload.matched_skills)} matched skills, addressed {len(payload.missing_skills)} missing skills"
        
        return TailorOutput(
            tailored_resume_text=tailored_text,
            job_id=payload.job_id,
            changes_summary=changes_summary
        )

# --- 4. Resume View Model Agent (Production - LLM-based) ---

class ResumeViewModelInput(BaseModel):
    """Input: Unstructured tailored resume text"""
    tailored_resume_text: str
    job_id: str

class ResumeViewModelOutput(BaseModel):
    """Output: Structured, presentation-ready JSON"""
    header: Dict[str, Any]
    summary: str
    skills: Dict[str, List[str]]
    experience: List[Dict[str, Any]]
    projects: List[Dict[str, Any]]
    education: Dict[str, Any]
    certifications: List[str]

class ResumeViewModelAgent(AgentContract[ResumeViewModelInput, ResumeViewModelOutput]):
    """
    Production Resume View Model Generator using LLM.
    
    Converts unstructured tailored resume text into clean, normalized JSON
    that can be directly consumed by a PDF renderer.
    
    This agent:
    - ✅ Fixes encoding issues (u2022 → bullets, u2013 → dash)
    - ✅ Infers sections based on semantic meaning
    - ✅ Structures content for professional rendering
    - ❌ Does NOT rewrite or invent content
    """
    
    @property
    def name(self) -> str:
        return "resume-view-model-v2-production"
    
    @property
    def input_schema(self) -> Type[ResumeViewModelInput]:
        return ResumeViewModelInput
    
    @property
    def output_schema(self) -> Type[ResumeViewModelOutput]:
        return ResumeViewModelOutput
    
    @property
    def required_capabilities(self) -> List[str]:
        return ["llm"]  # Uses LLM for intelligent structuring
    
    def run(self, context: Context, payload: ResumeViewModelInput) -> ResumeViewModelOutput:
        llm: LLMProvider = context.get_capability("llm")
        
        # Construct detailed structuring prompt
        prompt = f"""You are a Resume View Model Generator.

Your job is NOT to rewrite content.
Your job is to STRUCTURE content for professional resume rendering.

INPUT:
- A single string containing a tailored resume text (unstructured, plain text).
- The text may contain encoding artifacts (u2022, u2013, line breaks, merged sections).

TASK:
Convert the input into a clean, normalized, presentation-ready JSON object
that can be directly consumed by a PDF renderer.

STRICT RULES:
1. Do NOT invent new content.
2. Do NOT change meaning.
3. Fix encoding issues (u2022 → bullets, u2013 → dash).
4. Infer sections based on semantic meaning.
5. Use bullet points where appropriate.
6. Maintain professional resume standards.

OUTPUT FORMAT (STRICT JSON, NO MARKDOWN, NO EXTRA TEXT):

{{
  "header": {{
    "name": "string",
    "phone": "string",
    "email": "string",
    "links": ["string"]
  }},
  "summary": "string",
  "skills": {{
    "languages": ["string"],
    "databases": ["string"],
    "tools": ["string"],
    "core_skills": ["string"],
    "other": ["string"]
  }},
  "experience": [
    {{
      "title": "string",
      "company": "string",
      "duration": "string",
      "bullets": ["string"]
    }}
  ],
  "projects": [
    {{
      "name": "string",
      "description": ["string"]
    }}
  ],
  "education": {{
    "degree": "string",
    "institution": "string",
    "duration": "string",
    "details": ["string"]
  }},
  "certifications": ["string"]
}}

IMPORTANT:
- If a section is missing, return an empty array or empty string.
- Output must be deterministic and renderer-friendly.
- This JSON is the single source of truth for PDF generation.

TAILORED RESUME TEXT:
{payload.tailored_resume_text}

Return ONLY valid JSON. No markdown, no explanations, no code blocks."""
        
        # Get structured JSON from LLM
        raw_response = llm.generate(prompt)
        
        # Clean up response (remove markdown code blocks if present)
        clean_json = raw_response.strip()
        if "```json" in clean_json:
            clean_json = clean_json.split("```json")[1].split("```")[0]
        elif "```" in clean_json:
            clean_json = clean_json.split("```")[1].split("```")[0]
        
        # Parse JSON
        try:
            import json
            structured_data = json.loads(clean_json)
            
            return ResumeViewModelOutput(
                header=structured_data.get("header", {}),
                summary=structured_data.get("summary", ""),
                skills=structured_data.get("skills", {}),
                experience=structured_data.get("experience", []),
                projects=structured_data.get("projects", []),
                education=structured_data.get("education", {}),
                certifications=structured_data.get("certifications", [])
            )
        except json.JSONDecodeError as e:
            # Fallback: Return minimal structure
            print(f"    [ResumeViewModel] JSON parsing failed: {e}")
            print(f"    [ResumeViewModel] Raw response: {raw_response[:200]}...")
            
            return ResumeViewModelOutput(
                header={"name": "Error", "phone": "", "email": "", "links": []},
                summary="Failed to parse resume structure",
                skills={},
                experience=[],
                projects=[],
                education={},
                certifications=[]
            )


# --- Resume Formatter Agent (JSON → Formatted Text) ---

class ResumeFormatterInput(BaseModel):
    """Input: Structured resume JSON"""
    viewmodel_output: ResumeViewModelOutput

class ResumeFormatterOutput(BaseModel):
    """Output: Formatted text ready for PDF"""
    formatted_text: str
    job_id: str

class ResumeFormatterAgent(AgentContract[ResumeFormatterInput, ResumeFormatterOutput]):
    """
    Converts structured resume JSON into beautifully formatted text.
    This is a pure transformation agent - no LLM needed.
    """
    
    @property
    def name(self) -> str:
        return "resume-formatter-v1"
    
    @property
    def input_schema(self) -> Type[ResumeFormatterInput]:
        return ResumeFormatterInput
    
    @property
    def output_schema(self) -> Type[ResumeFormatterOutput]:
        return ResumeFormatterOutput
    
    @property
    def required_capabilities(self) -> List[str]:
        return []  # No capabilities needed - pure logic
    
    def run(self, context: Context, payload: ResumeFormatterInput) -> ResumeFormatterOutput:
        """Format structured JSON into beautiful text"""
        vm = payload.viewmodel_output
        lines = []
        
        # HEADER
        header = vm.header
        name = header.get('name', '').upper()
        lines.append(name)
        lines.append("=" * len(name))
        
        contact_parts = []
        if header.get('phone'):
            contact_parts.append(f"M: {header['phone']}")
        if header.get('email'):
            contact_parts.append(f"E: {header['email']}")
        if contact_parts:
            lines.append(" | ".join(contact_parts))
        
        if header.get('links'):
            links_str = " | ".join(header['links'])
            lines.append(links_str)
        
        lines.append("")
        
        # SUMMARY
        if vm.summary:
            lines.append("SUMMARY")
            lines.append("-" * 80)
            lines.append(vm.summary)
            lines.append("")
        
        # TECHNICAL SKILLS
        if vm.skills:
            lines.append("TECHNICAL SKILLS")
            lines.append("-" * 80)
            
            for category, items in vm.skills.items():
                if items:
                    category_name = category.replace('_', ' ').title()
                    items_str = ", ".join(items)
                    lines.append(f"• {category_name}: {items_str}")
            lines.append("")
        
        # EXPERIENCE
        if vm.experience:
            lines.append("EXPERIENCE")
            lines.append("-" * 80)
            
            for exp in vm.experience:
                title = exp.get('title', '')
                company = exp.get('company', '')
                duration = exp.get('duration', '')
                
                lines.append(f"{title} | {company} ({duration})")
                
                bullets = exp.get('bullets', [])
                for bullet in bullets:
                    lines.append(f"  • {bullet}")
                lines.append("")
        
        # PROJECTS
        if vm.projects:
            lines.append("PROJECTS")
            lines.append("-" * 80)
            
            for project in vm.projects:
                name = project.get('name', '')
                lines.append(f"{name}")
                
                descriptions = project.get('description', [])
                for desc in descriptions:
                    lines.append(f"  • {desc}")
                lines.append("")
        
        # EDUCATION
        if vm.education:
            lines.append("EDUCATION")
            lines.append("-" * 80)
            
            edu = vm.education
            degree = edu.get('degree', '')
            institution = edu.get('institution', '')
            duration = edu.get('duration', '')
            
            if degree:
                lines.append(f"{degree} | {institution} ({duration})")
            
            details = edu.get('details', [])
            for detail in details:
                lines.append(f"  • {detail}")
            lines.append("")
        
        # CERTIFICATIONS
        if vm.certifications:
            lines.append("CERTIFICATIONS")
            lines.append("-" * 80)
            
            for cert in vm.certifications:
                lines.append(f"• {cert}")
            lines.append("")
        
        formatted_text = "\n".join(lines)
        
        return ResumeFormatterOutput(
            formatted_text=formatted_text,
            job_id="formatted"  # Can be passed from input if needed
        )


# --- Text Formatter Agent (Direct Text → Formatted Text) ---

class TextFormatterInput(BaseModel):
    """Input: Tailored resume text (plain text from LLM)"""
    tailored_text: str
    job_id: str

class TextFormatterOutput(BaseModel):
    """Output: Formatted text ready for PDF"""
    formatted_text: str
    job_id: str

class TextFormatterAgent(AgentContract[TextFormatterInput, TextFormatterOutput]):
    """
    Formats tailored resume text directly without JSON intermediate step.
    Simply passes through the tailored text (already formatted by the tailor agent).
    """
    
    @property
    def name(self) -> str:
        return "text-formatter-v1"
    
    @property
    def input_schema(self) -> Type[TextFormatterInput]:
        return TextFormatterInput
    
    @property
    def output_schema(self) -> Type[TextFormatterOutput]:
        return TextFormatterOutput
    
    @property
    def required_capabilities(self) -> List[str]:
        return []  # No capabilities needed - pure passthrough
    
    def run(self, context: Context, payload: TextFormatterInput) -> TextFormatterOutput:
        """Pass through the tailored text (already formatted by tailor agent)"""
        # Clean up any markdown formatting that might appear in LLM output
        cleaned_text = payload.tailored_text
        
        # Remove bold markers (**text** -> text)
        import re
        cleaned_text = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned_text)
        
        # Remove italic markers (*text* -> text, but be careful not to remove bullets)
        # Only remove single asterisks that are clearly italic markers (surrounded by spaces or at line boundaries)
        cleaned_text = re.sub(r'(?<!\*)\*(?!\*)([^*]+)\*(?!\*)', r'\1', cleaned_text)
        
        return TextFormatterOutput(
            formatted_text=cleaned_text,
            job_id=payload.job_id
        )

