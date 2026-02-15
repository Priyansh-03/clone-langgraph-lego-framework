from typing import Dict, Any, Protocol
from lego_framework.core.base_capability import ICapability as Capability

# --- Protocols (Interfaces) ---

class PDFReader(Capability):
    def extract_text(self, file_path: str) -> str: ...

class DocumentStore(Capability):
    def save(self, text: str, metadata: Dict[str, Any]) -> str: ...

class LLMProvider(Capability):
    def generate(self, prompt: str) -> str: ...

# --- Implementations (Mocks for Validation) ---

class MockPDFReader:
    @property
    def name(self) -> str:
        return "mock_pdf_reader"
        
    def health_check(self) -> bool:
        return True
        
    def extract_text(self, file_path: str) -> str:
        # Simulate parsing a resume PDF
        return f"""
        [PARSED CONTENT OF {file_path}]
        Name: Lego Builder
        Experience: 5 years in Python, 3 years in AI Agents.
        Skills: Python, LangGraph, Pydantic, Architecture.
        """

class MemoryDocumentStore:
    def __init__(self):
        self._store = {}
        
    @property
    def name(self) -> str:
        return "memory_doc_store"
        
    def health_check(self) -> bool:
        return True
        
    def save(self, text: str, metadata: Dict[str, Any]) -> str:
        import uuid
        doc_id = str(uuid.uuid4())
        self._store[doc_id] = {"text": text, "metadata": metadata}
        print(f"[MemoryDocumentStore] Saved doc {doc_id}")
        return doc_id
    
    # --- Retrieval Methods (NEW) ---
    
    def get(self, document_id: str) -> Dict[str, Any] | None:
        """Retrieve document by ID from memory store"""
        return self._store.get(document_id)
    
    def list_documents(self) -> list[str]:
        """List all document IDs in memory store"""
        return list(self._store.keys())
    
    def delete(self, document_id: str) -> bool:
        """Delete document from memory store"""
        if document_id in self._store:
            del self._store[document_id]
            print(f"[MemoryDocumentStore] Deleted doc {document_id}")
            return True
        return False

class MockLLM:
    @property
    def name(self) -> str:
        return "mock_llm"
        
    def health_check(self) -> bool:
        return True
        
    def generate(self, prompt: str) -> str:
        # Simple mock response logic
        if "Analyze" in prompt:
            return "Requirements: Python, Lego Architecture, Pydantic"
        if "Tailor" in prompt:
            return "Tailored Resume: Lego Builder (Expert in Modular Frameworks)"
        return "[Generic LLM Response]"
