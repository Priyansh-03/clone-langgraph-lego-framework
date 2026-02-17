import os
from typing import Type, Dict, Any, Optional
from pydantic import BaseModel
from pypdf import PdfReader as LibPdfReader
from lego_framework.core.base_capability import BaseCapability

# --- Schemas ---
class PdfExtractInput(BaseModel):
    file_path: str

class PdfExtractOutput(BaseModel):
    text: str

# --- 1. Real PDF Reader ---
class PyPDFReader(BaseCapability[PdfExtractInput, PdfExtractOutput]):
    @property
    def name(self) -> str:
        return "pdf_reader"
        
    @property
    def input_schema(self) -> Type[PdfExtractInput]:
        return PdfExtractInput
    
    @property
    def output_schema(self) -> Type[PdfExtractOutput]:
        return PdfExtractOutput

    def health_check(self) -> bool:
        return True
        
    def extract_text(self, file_path: str) -> str:
        """Helper to extract text directly."""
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
