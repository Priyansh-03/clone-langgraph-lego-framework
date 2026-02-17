from typing import List, Type, Dict, Optional, Any
from pydantic import BaseModel
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.context import Context
import os
import json

# --- Schemas ---

class JsonToPdfInput(BaseModel):
    document_id: str
    content_json: Dict[str, Any]
    template_id: str | None = None

class PdfDocumentOutput(BaseModel):
    document_id: str
    pdf_path: str
    metadata: Dict[str, Any]

# --- Agent ---

class JsonToPdfAgent(AgentContract[JsonToPdfInput, PdfDocumentOutput]):
    """
    A pure logic agent that orchestrates JSON -> PDF conversion.
    It doesn't know *how* to make PDFs, it just knows who can (pdf_renderer).
    It doesn't know *where* to save them, it just knows who can (document_store).
    """

    @property
    def name(self) -> str:
        return "json-to-pdf-generator-v1"

    @property
    def input_schema(self) -> Type[JsonToPdfInput]:
        return JsonToPdfInput

    @property
    def output_schema(self) -> Type[PdfDocumentOutput]:
        return PdfDocumentOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["pdf_renderer", "document_store"]

    def run(self, context: Context, payload: JsonToPdfInput) -> PdfDocumentOutput:
        # 1. Get Capabilities (Dependency Injection)
        renderer = context.get_capability("pdf_renderer")
        store = context.get_capability("document_store")

        # 2. Logic: Render Content
        # Delegates complexity to the Capability
        pdf_bytes = renderer.render(
            content_json=payload.content_json,
            template_id=payload.template_id
        )

        # 3. Logic: Save Artifact
        # Delegates persistence to the Capability
        pdf_path = store.save_pdf(
            document_id=payload.document_id,
            pdf_bytes=pdf_bytes
        )

        # 4. Return Standard Output
        return PdfDocumentOutput(
            document_id=payload.document_id,
            pdf_path=pdf_path,
            metadata={
                "source_template": payload.template_id,
                "size_bytes": len(pdf_bytes)
            }
        )

# --- Resume PDF Generator (Tailored) ---

class ResumePdfInput(BaseModel):
    resume_document_id: str
    resume_content: Dict[str, Any]      # parsed resume JSON
    job_descriptions: List[Dict[str, Any]] # structured JDs
    template_id: str | None = "default"

class ResumePdfOutput(BaseModel):
    resume_document_id: str
    pdf_path: str
    applied_job_ids: List[str]
    metadata: Dict[str, Any]

class ResumePdfGeneratorAgent(AgentContract[ResumePdfInput, ResumePdfOutput]):
    """
    Tailors a resume for specific jobs and generates a PDF.
    - Uses 'resume_tailoring_llm' to adapt content.
    - Uses 'pdf_renderer' to materialize result.
    - Uses 'document_store' to save file.
    """
    @property
    def name(self) -> str:
        return "resume-pdf-generator-v1"

    @property
    def input_schema(self) -> Type[ResumePdfInput]:
        return ResumePdfInput

    @property
    def output_schema(self) -> Type[ResumePdfOutput]:
        return ResumePdfOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["resume_tailoring_llm", "pdf_renderer", "document_store"]

    def run(self, context: Context, payload: ResumePdfInput) -> ResumePdfOutput:
        # 1. Dependency Injection
        tailor = context.get_capability("resume_tailoring_llm")
        renderer = context.get_capability("pdf_renderer")
        store = context.get_capability("document_store")

        # 2. Logic: Adapt Content
        # Delegate "thinking" to the LLM capability
        tailored_content = tailor.tailor(
            resume_content=payload.resume_content,
            job_descriptions=payload.job_descriptions
        )
        
        # 3. Logic: Render PDF
        # Delegate "drawing" to the Renderer capability
        # We pass the tailored content as the JSON source
        pdf_bytes = renderer.render(
            content_json=tailored_content,
            template_id=payload.template_id
        )

        # 4. Logic: Save Artifact
        # Delegate "storage" to the Store capability
        # Logic: We append a suffix to distinguish from original
        new_doc_id = f"{payload.resume_document_id}_tailored"
        pdf_path = store.save_pdf(
            document_id=new_doc_id,
            pdf_bytes=pdf_bytes
        )

        # 5. Return Output
        job_ids = [j.get("job_id", "unknown") for j in payload.job_descriptions]
        return ResumePdfOutput(
            resume_document_id=new_doc_id,
            pdf_path=pdf_path,
            applied_job_ids=job_ids,
            metadata={
                "base_resume_id": payload.resume_document_id,
                "tailored_for_jobs_count": len(payload.job_descriptions)
            }
        )

# --- Text to PDF Agent (NEW) ---

class TextToPdfInput(BaseModel):
    document_id: str
    formatted_text: str
    template_id: str | None = None

class TextToPdfAgent(AgentContract[TextToPdfInput, PdfDocumentOutput]):
    """
    A pure logic agent that orchestrates Text -> PDF conversion.
    Takes formatted text and generates a PDF document.
    """

    @property
    def name(self) -> str:
        return "text-to-pdf-generator-v1"

    @property
    def input_schema(self) -> Type[TextToPdfInput]:
        return TextToPdfInput

    @property
    def output_schema(self) -> Type[PdfDocumentOutput]:
        return PdfDocumentOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["pdf_renderer", "document_store"]

    def run(self, context: Context, payload: TextToPdfInput) -> PdfDocumentOutput:
        # 1. Get Capabilities (Dependency Injection)
        renderer = context.get_capability("pdf_renderer")
        store = context.get_capability("document_store")

        # 2. Logic: Render Text as PDF
        # Uses render_text method instead of render
        pdf_bytes = renderer.render_text(
            text_content=payload.formatted_text,
            template_id=payload.template_id
        )

        # 3. Logic: Save Artifact
        pdf_path = store.save_pdf(
            document_id=payload.document_id,
            pdf_bytes=pdf_bytes
        )

        # 4. Return Standard Output
        return PdfDocumentOutput(
            document_id=payload.document_id,
            pdf_path=pdf_path,
            metadata={
                "source_template": payload.template_id,
                "size_bytes": len(pdf_bytes),
                "format": "text"
            }
        )

# --- Text Extraction Agent (NEW) ---

class TextExtractionInput(BaseModel):
    file_path: str

class TextExtractionOutput(BaseModel):
    text: str
    metadata: Dict[str, Any]

class TextExtractionAgent(AgentContract[TextExtractionInput, TextExtractionOutput]):
    """
    Agent that extracts text from PDF, DOCX, or TXT files.
    """
    @property
    def name(self) -> str:
        return "text-extraction-agent-v1"

    @property
    def input_schema(self) -> Type[TextExtractionInput]:
        return TextExtractionInput

    @property
    def output_schema(self) -> Type[TextExtractionOutput]:
        return TextExtractionOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["text_extractor"]

    def run(self, context: Context, payload: TextExtractionInput) -> TextExtractionOutput:
        extractor = context.get_capability("text_extractor")
        
        extracted_text = extractor.extract(payload.file_path)
        
        # Metadata Extraction (Email, Phone, Links)
        import re
        
        # Simple regex patterns (can be improved)
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        phone_pattern = r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
        link_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        
        emails = list(set(re.findall(email_pattern, extracted_text)))
        phones = list(set(re.findall(phone_pattern, extracted_text)))
        links = list(set(re.findall(link_pattern, extracted_text)))
        
        return TextExtractionOutput(
            text=extracted_text,
            metadata={
                "source_file": payload.file_path,
                "chars_count": len(extracted_text),
                "emails": emails,
                "phones": phones,
                "links": links
            }
        )

# --- Resume Parsing Agent (NEW) ---

class ResumeParsingInput(BaseModel):
    resume_text: str
    schema_definition: Optional[Dict[str, Any]] = None # Optional: pass schema explicitly

class ResumeParsingOutput(BaseModel):
    parsed_profile: Dict[str, Any]
    metadata: Dict[str, Any]

class ResumeParsingAgent(AgentContract[ResumeParsingInput, ResumeParsingOutput]):
    """
    Agent that uses LLM to parse raw resume text into JSON schema.
    """
    @property
    def name(self) -> str:
        return "resume-parsing-agent-v1"

    @property
    def input_schema(self) -> Type[ResumeParsingInput]:
        return ResumeParsingInput

    @property
    def output_schema(self) -> Type[ResumeParsingOutput]:
        return ResumeParsingOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: ResumeParsingInput) -> ResumeParsingOutput:
        llm = context.get_capability("llm_provider")
        
        # 1. Get Schema
        schema_dict = payload.schema_definition
        if not schema_dict:
            # Fallback: Try to read local file or context
            # For this implementation, we try to read 'latex_schema.json' from CWD
            # or raise error if not found.
            import json
            schema_path = os.path.join(os.getcwd(), "latex_schema.json")
            if os.path.exists(schema_path):
                with open(schema_path, "r") as f:
                    schema_dict = json.load(f)
            else:
                 # Minimal fallback if file missing
                schema_dict = {"error": "Schema not found and not provided"}

        schema_str = json.dumps(schema_dict, indent=2)

        # 2. Construct Prompt
        system_prompt = (
            "You are an expert resume and CV parser.\n"
            "Your task is to extract structured resume data from raw resume text and return it strictly in JSON format that conforms to the provided JSON Schema.\n\n"
            "CRITICAL RULES (ZERO TOLERANCE FOR HALLUCINATION & METADATA):\n"
            "1. EXTRACT ONLY what is explicitly present in the text.\n"
            "2. DO NOT INVENT, GUESS, or INFER descriptions, dates, or roles.\n"
            "3. DO NOT include any 'metadata' fields (like file info, parsing status) in the output unless explicitly asked by the schema.\n"
            "4. If a section or field is missing in the text, return an empty string \"\" or empty list [].\n"
            "5. DO NOT mix details from other resumes/persons (isolation is key).\n"
            "6. Preserve descriptions VERBATIM. Do not summarize or rewrite. Capture the FULL text of bullet points.\n"
            "7. Output MUST be valid JSON only. No markdown, no commentary.\n"
        )

        user_prompt = (
            "You are given raw resume text extracted from a PDF/DOCX file.\n"
            "Your job:\n"
            "1. Read the text carefully.\n"
            "2. Map content to the JSON Schema below.\n"
            "3. Ensure NO invented details. If the text says \"Worked at X\", do not add \"Worked at X as Senior Dev\" unless the text says so.\n"
            "4. Capture ALL descriptions, bullet points, and details exactly as they appear.\n"
            "5. Return a COMPLETE JSON object.\n"
            "6. DO NOT return any metadata about the parsing process itself.\n\n"
            "### JSON SCHEMA (authoritative)\n"
            f"{schema_str}\n\n"
            "🔹 Input Resume Text\n"
            "--- START OF RESUME TEXT ---\n"
            f"{payload.resume_text}\n"
            "--- END OF RESUME TEXT ---\n\n"
            "🔹 Output Instructions\n"
            "Return ONLY valid JSON."
        )

        # 3. Call LLM
        response = llm.generate(prompt=user_prompt, system_message=system_prompt)
        
        # 4. Parse Response
        try:
            # Strip markdown code blocks if present
            clean_response = response.strip()
            if clean_response.startswith("```json"):
                clean_response = clean_response[7:]
            if clean_response.endswith("```"):
                clean_response = clean_response[:-3]
            
            parsed_json = json.loads(clean_response)
        except json.JSONDecodeError:
            # Fallback or error
            parsed_json = {"error": "Failed to parse JSON response", "raw": response}

        return ResumeParsingOutput(
            parsed_profile=parsed_json,
            metadata={
                "schema_source": "provided" if payload.schema_definition else "file",
                "llm_used": getattr(llm, "name", "unknown")
            }
        )


# --- JSON Tailoring Agent (NEW) ---

class JsonTailorInput(BaseModel):
    resume_json: Dict[str, Any]
    job_description: str
    job_title: str

class JsonTailorOutput(BaseModel):
    tailored_json: Dict[str, Any]
    metadata: Dict[str, Any]
    changes_log: str  # Human-readable log of changes made

class JsonTailorAgent(AgentContract[JsonTailorInput, JsonTailorOutput]):
    """
    Agent that rewrites resume JSON to align with a Job Description.
    - Strictly preserves JSON structure.
    - Does NOT invent new facts.
    - Shifts emphasis and uses keywords from JD.
    """
    @property
    def name(self) -> str:
        return "json-tailor-agent-v1"

    @property
    def input_schema(self) -> Type[JsonTailorInput]:
        return JsonTailorInput

    @property
    def output_schema(self) -> Type[JsonTailorOutput]:
        return JsonTailorOutput

    @property
    def required_capabilities(self) -> List[str]:
        return ["llm_provider"]

    def run(self, context: Context, payload: JsonTailorInput) -> JsonTailorOutput:
        llm = context.get_capability("llm_provider")
        
        # Convert JSON to string for prompt
        resume_str = json.dumps(payload.resume_json, indent=2)

        system_prompt = (
            "You are an expert resume strategist and tailoring engine.\n"
            "Your task is to rewrite the content of a structured Resume JSON to align it with a specific Job Description.\n\n"
            "CRITICAL RULES (ZERO HALLUCINATION):\n"
            "1. NO NEW FACTS: Do not invent skills, experience, or degrees. Only use what is provided in the input JSON.\n"
            "2. STRICT STRUCTURE: The output must have the EXACT SAME keys, structure, and nesting as the input JSON. Do not add or remove fields.\n"
            "3. KEYWORD OPTIMIZATION: Rewrite descriptions (especially 'SUMMARY' and 'EXPERIENCE') to use keywords from the Job Description.\n"
            "4. SHIFT EMPHASIS: If the JD asks for 'Python' and the candidate has it, move it to the front of lists or emphasize it in descriptions.\n"
            "5. TONE: Professional, action-oriented, and impactful.\n"
            "6. OUTPUT: Return ONLY valid JSON."
        )

        user_prompt = (
            f"TARGET JOB TITLE: {payload.job_title}\n"
            f"JOB DESCRIPTION:\n{payload.job_description}\n\n"
            "INPUT RESUME JSON:\n"
            f"{resume_str}\n\n"
            "INSTRUCTIONS:\n"
            "1. Optimize the 'SUMMARY' to highlight relevance to this job.\n"
            "2. Rewrite bullet points in 'EXPERIENCE' to focus on skills mentioned in the JD.\n"
            "3. Reorder 'SKILLS' lists to prioritize matching skills.\n"
            "4. Ensure the output is valid JSON identical in structure to the input.\n"
            "5. Return ONLY the JSON object.\n"
        )

        response = llm.generate(prompt=user_prompt, system_message=system_prompt)

        try:
            # Clean response
            clean_response = response.strip()
            if clean_response.startswith("```json"):
                clean_response = clean_response[7:]
            if clean_response.endswith("```"):
                clean_response = clean_response[:-3]
            
            tailored_json = json.loads(clean_response)
        except json.JSONDecodeError:
            # Fallback (return original if failed, with error flag)
            print(f"Tailoring failed to parse JSON. Returning error.")
            tailored_json = payload.resume_json
            tailored_json["_error"] = "Tailoring failed - invalid JSON output from LLM"


        return JsonTailorOutput(
            tailored_json=tailored_json,
            metadata={
                "job_title": payload.job_title,
                "llm_used": getattr(llm, "name", "unknown")
            },
            changes_log=self._generate_changes_log(payload.resume_json, tailored_json, payload.job_title, payload.job_description)
        )
    
    def _generate_changes_log(self, original: Dict[str, Any], tailored: Dict[str, Any], job_title: str, job_description: str) -> str:
        """Generate a human-readable log of changes made during tailoring"""
        from datetime import datetime
        
        log_lines = []
        log_lines.append("=" * 80)
        log_lines.append("RESUME TAILORING LOG")
        log_lines.append("=" * 80)
        log_lines.append(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        log_lines.append(f"Target Job: {job_title}")
        log_lines.append(f"Job Description: {job_description[:200]}...")
        log_lines.append("=" * 80)
        log_lines.append("")
        
        # Track changes
        changes_found = False
        
        # Compare identity/tagline
        if original.get("identity", {}).get("TAGLINE") != tailored.get("identity", {}).get("TAGLINE"):
            changes_found = True
            log_lines.append("[CHANGED] Tagline:")
            log_lines.append(f"  BEFORE: {original.get('identity', {}).get('TAGLINE', 'N/A')}")
            log_lines.append(f"  AFTER:  {tailored.get('identity', {}).get('TAGLINE', 'N/A')}")
            log_lines.append("")
        
        # Compare experience entries
        orig_exp = str(original.get("EXPERIENCE", []))
        tail_exp = str(tailored.get("EXPERIENCE", []))
        if orig_exp != tail_exp:
            changes_found = True
            log_lines.append("[CHANGED] Experience section rewritten to emphasize job-relevant skills")
            log_lines.append("")
        
        # Compare skills
        orig_skills = str(original.get("SKILLS", {}))
        tail_skills = str(tailored.get("SKILLS", {}))
        if orig_skills != tail_skills:
            changes_found = True
            log_lines.append("[CHANGED] Skills section reordered/optimized for job keywords")
            log_lines.append("")
        
        if not changes_found:
            log_lines.append("[INFO] No major structural changes detected (may have subtle rewording)")
            log_lines.append("")
        
        log_lines.append("=" * 80)
        log_lines.append("END OF LOG")
        log_lines.append("=" * 80)
        
        return "\n".join(log_lines)
