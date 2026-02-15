import os
from typing import Type, Dict, Any, Optional
from pydantic import BaseModel
from pypdf import PdfReader as LibPdfReader
from anthropic import Anthropic
from lego_framework.core.base_capability import BaseCapability, ICapability

# --- Schemas ---
class PdfExtractInput(BaseModel):
    file_path: str

class PdfExtractOutput(BaseModel):
    text: str

class LlmGenerateInput(BaseModel):
    prompt: str

class LlmGenerateOutput(BaseModel):
    text: str

# --- 1. Real PDF Reader ---
class PyPDFReader(BaseCapability[PdfExtractInput, PdfExtractOutput]):
    @property
    def name(self) -> str:
        return "pypdf_reader"
        
    @property
    def input_schema(self) -> Type[PdfExtractInput]:
        return PdfExtractInput

    @property
    def output_schema(self) -> Type[PdfExtractOutput]:
        return PdfExtractOutput

    def health_check(self) -> bool:
        return True
        
    def extract_text(self, file_path: str) -> str:
        # Fallback for old code calling it directly
        return self.invoke(PdfExtractInput(file_path=file_path)).text

    def invoke(self, payload: PdfExtractInput) -> PdfExtractOutput:
        try:
            reader = LibPdfReader(payload.file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return PdfExtractOutput(text=text)
        except Exception as e:
            raise RuntimeError(f"Failed to read PDF {payload.file_path}: {e}")

# --- 2. Real Anthropic LLM ---
class AnthropicLLM(BaseCapability[LlmGenerateInput, LlmGenerateOutput]):
    def __init__(self, model: str = "claude-3-haiku-20240307"):
        self.client = Anthropic()
        self.model = model

    @property
    def name(self) -> str:
        return "anthropic_llm"

    @property
    def input_schema(self) -> Type[LlmGenerateInput]:
        return LlmGenerateInput

    @property
    def output_schema(self) -> Type[LlmGenerateOutput]:
        return LlmGenerateOutput
        
    def health_check(self) -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY"))
        
    def generate(self, prompt: str) -> str:
        # Fallback for old code calling it directly
        return self.invoke(LlmGenerateInput(prompt=prompt)).text

    def invoke(self, payload: LlmGenerateInput) -> LlmGenerateOutput:
        try:
            message = self.client.messages.create(
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": payload.prompt,
                    }
                ],
                model=self.model,
            )
            return LlmGenerateOutput(text=message.content[0].text)
        except Exception as e:
            raise RuntimeError(f"Anthropic generation failed: {e}")

# --- 3. Memory Store (Reused Pattern) ---
# We duplicate purely to keep 'jobs' package self-contained, 
# or strictly we should import from common if we had a common lib.
# User asked for 'jobs' folder structure.
# --- 3. Hybrid Document Store (Memory + File) ---
class HybridDocumentStore:
    """
    Satisfies both DocumentParser (expects .save -> memory) 
    and JsonToPdfGenerator (expects .save_pdf -> file).
    """
    def __init__(self, base_dir: str = "/tmp/lego_ai"):
        self._memory_store = {}
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        
    @property
    def name(self) -> str:
        return "hybrid_doc_store"
        
    def health_check(self) -> bool:
        return True
        
    # Protocol: DocumentStore (for Parser)
    def save(self, text: str, metadata: Dict[str, Any]) -> str:
        import uuid
        doc_id = str(uuid.uuid4())
        self._memory_store[doc_id] = {"text": text, "metadata": metadata}
        return doc_id

    # Protocol: DocumentStore (for PDF Generator)
    def save_pdf(self, document_id: str, pdf_bytes: bytes) -> str:
        file_name = f"{document_id}.pdf"
        full_path = os.path.join(self.base_dir, file_name)
        
        with open(full_path, "wb") as f:
            f.write(pdf_bytes)
            
        print(f"    [HybridStore] Saved PDF to {full_path}")
        return full_path
    
    # --- Retrieval Methods (NEW) ---
    
    def get(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve document by ID from memory store"""
        return self._memory_store.get(document_id)
    
    def list_documents(self) -> list[str]:
        """List all document IDs in memory store"""
        return list(self._memory_store.keys())
    
    def delete(self, document_id: str) -> bool:
        """Delete document from memory store"""
        if document_id in self._memory_store:
            del self._memory_store[document_id]
            return True
        return False
    
    def get_pdf_path(self, document_id: str) -> Optional[str]:
        """Get PDF file path if it exists"""
        file_name = f"{document_id}.pdf"
        full_path = os.path.join(self.base_dir, file_name)
        return full_path if os.path.exists(full_path) else None
    
    def list_pdfs(self) -> list[str]:
        """List all PDF document IDs"""
        if not os.path.exists(self.base_dir):
            return []
        files = os.listdir(self.base_dir)
        return [f.replace('.pdf', '') for f in files if f.endswith('.pdf')]
    
    def delete_pdf(self, document_id: str) -> bool:
        """Delete PDF file"""
        file_path = self.get_pdf_path(document_id)
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            print(f"    [HybridStore] Deleted PDF: {file_path}")
            return True
        return False
