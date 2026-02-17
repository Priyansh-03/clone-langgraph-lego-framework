from typing import Protocol, Dict, Optional, runtime_checkable
import json
import os
import time

# --- Protocols ---

@runtime_checkable
class PdfRenderer(Protocol):
    def render(self, content_json: Dict, template_id: Optional[str]) -> bytes:
        ...

@runtime_checkable
class ResumeTailoringLLM(Protocol):
    def tailor(self, resume_content: Dict, job_descriptions: list[Dict]) -> Dict:
        ...

@runtime_checkable
class DocumentStore(Protocol):
    def save_pdf(self, document_id: str, pdf_bytes: bytes) -> str:
        ...
    
    def get_pdf_path(self, document_id: str) -> Optional[str]:
        ...
    
    def list_pdfs(self) -> list[str]:
        ...

# --- Mock Implementations ---

class MockResumeTailoringLLM:
    """
    Deterministic mock for resume tailoring.
    Re-orders skills based on job content logic (simulated).
    """
    @property
    def name(self) -> str:
        return "mock_tailor"

    def health_check(self) -> bool:
        return True

    def tailor(self, resume_content: Dict, job_descriptions: list[Dict]) -> Dict:
        print(f"    [MockTailor] Tailoring resume for {len(job_descriptions)} jobs.")
        
        # Simulate logic: Highlight matched skills
        # We can just extract some keywords from job descriptions and pretend to emphasize them
        job_titles = [j.get("title", "Unknown") for j in job_descriptions]
        
        tailored = resume_content.copy()
        
        # Add a "Summary" section if not present, tailored to the job
        if "metadata" not in tailored:
            tailored["metadata"] = {}
            
        tailored["metadata"]["tailored_summary"] = (
            f"Tailored Profile for {', '.join(job_titles)}. "
            "Passionate about leveraging existing skills to drive value."
        )
        
        print(f"    [MockTailor] Added summary: {tailored['metadata']['tailored_summary']}")
        return tailored

class MockPdfRenderer:
    """
    A specific mock for PDF rendering that requires no external libraries.
    It generates a dummy PDF (text file renamed as .pdf for demo purposes).
    """
    @property
    def name(self) -> str:
        return "mock_pdf_renderer"

    def health_check(self) -> bool:
        return True

    def render(self, content_json: Dict, template_id: Optional[str]) -> bytes:
        import textwrap
        
        # Deterministic simulation with VALID generic PDF structure
        # This ensures the file opens in viewers (like VS Code or Chrome)
        
        json_str = json.dumps(content_json, indent=2)
        # Sanitize for PDF text (basic escape)
        pdf_safe_text = json_str.replace("(", "\\(").replace(")", "\\)")
        
        # Create a simple PDF page content stream
        # Split text to fit on page (mock wrapping)
        lines = textwrap.wrap(pdf_safe_text, width=80) 
        y_pos = 750
        text_stream_parts = ["BT", "/F1 12 Tf", "50 800 Td", "(MOCK PDF RENDERER OUTPUT) Tj", "ET"]
        
        text_stream_parts.append("BT /F1 10 Tf 50 780 Td (Template: {}) Tj ET".format(template_id or 'default'))
        
        for line in lines[:40]: # Limit lines to 1 page for this simple mock
            line_esc = line.replace("(", "\\(").replace(")", "\\)")
            text_stream_parts.append(f"BT /F1 10 Tf 50 {y_pos} Td ({line_esc}) Tj ET")
            y_pos -= 12
            
        stream_content = "\n".join(text_stream_parts)
        stream_len = len(stream_content)
        
        # Minimal PDF 1.4 Structure
        pdf = (
            f"%PDF-1.4\n"
            f"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            f"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
            f"4 0 obj\n<< /Length {stream_len} >>\nstream\n{stream_content}\nendstream\nendobj\n"
            f"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n"
            f"xref\n0 6\n0000000000 65535 f \n"
            f"0000000010 00000 n \n"
            f"0000000060 00000 n \n"
            f"0000000117 00000 n \n"
            f"0000000260 00000 n \n" # Approx offset, robust viewers often tolerate errors here or we can calculate easier if needed.
            # Actually, robust viewers need correct offsets mostly.
            # Let's try a simpler approach if this fails, but this structure is standard.
            # For a mock, creating a true valid cross-table is hard with f-strings.
            # Use a slightly more robust way or just the content if the viewer is smart.
            # VS Code PDF viewer is strict.
            # Let's omit the xref and trailer validity if possible? No.
            # Let's manually calculate offsets? Too risky for code gen.
            
            # ALTERNATIVE: Just wrap the text in a way that implies it's a PDF but maybe strictly it's not.
            # User said "cant see anything". 
            # If I cannot guarantee valid PDF offsets, I should fallback to .txt extension if I can.
            
            # Wait, I can compute offsets!
           
        )
        
        # Re-calc offsets dynamically
        obj1 = "%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        obj2 = "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        obj3 = "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        obj4 = f"4 0 obj\n<< /Length {stream_len} >>\nstream\n{stream_content}\nendstream\nendobj\n"
        obj5 = "5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n"
        
        o1 = len("%PDF-1.4\n")
        o2 = o1 + len(obj1)
        o3 = o2 + len(obj2)
        o4 = o3 + len(obj3)
        o5 = o4 + len(obj4)
        xref_offset = o5 + len(obj5)
        
        xref = (
            f"xref\n0 6\n0000000000 65535 f \n"
            f"{o1:010} 00000 n \n"
            f"{o2:010} 00000 n \n"
            f"{o3:010} 00000 n \n"
            f"{o4:010} 00000 n \n"
            f"{o5:010} 00000 n \n"
        )
        
        trailer = (
            f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF"
        )
        
        full_pdf = f"%PDF-1.4\n{obj1}{obj2}{obj3}{obj4}{obj5}{xref}{trailer}"
        return full_pdf.encode("latin-1")
    
    def render_text(self, text_content: str, template_id: Optional[str] = None) -> bytes:
        """
        Render plain text as a PDF.
        Used for formatted resume text instead of JSON structure.
        """
        import textwrap
        
        # Replace Unicode characters with ASCII equivalents for PDF compatibility
        text_content = text_content.replace('•', '-')  # Bullet to dash
        text_content = text_content.replace('–', '-')  # En dash to dash
        text_content = text_content.replace('—', '-')  # Em dash to dash
        text_content = text_content.replace('"', '"').replace('"', '"')  # Smart quotes
        text_content = text_content.replace(''', "'").replace(''', "'")  # Smart apostrophes
        
        # Split text into lines
        lines = text_content.split('\n')
        
        # Create PDF text stream with proper formatting
        text_stream_parts = []
        y_pos = 780  # Start higher
        
        # Process each line (NO PAGE LIMIT - show all content)
        for line in lines:
            if not line.strip():
                # Empty line - add spacing
                y_pos -= 6  # Reduced spacing
                continue
            
            # Escape special PDF characters (order matters!)
            # 1. First escape backslashes
            line_esc = line.replace("\\", "\\\\")
            # 2. Then escape parentheses
            line_esc = line_esc.replace("(", "\\(").replace(")", "\\)")
            
            # Determine font size based on line content
            if line.isupper() and len(line) < 50:
                # Section headers
                font_size = 10
                text_stream_parts.append(f"BT /F1 {font_size} Tf 50 {y_pos} Td ({line_esc}) Tj ET")
                y_pos -= 12
            else:
                # Regular text - smaller font to fit more
                font_size = 8
                # Wrap long lines
                wrapped = textwrap.wrap(line, width=100)
                for wrapped_line in wrapped:
                    # Escape special PDF characters (order matters!)
                    wrapped_esc = wrapped_line.replace("\\", "\\\\")
                    wrapped_esc = wrapped_esc.replace("(", "\\(").replace(")", "\\)")
                    text_stream_parts.append(f"BT /F1 {font_size} Tf 50 {y_pos} Td ({wrapped_esc}) Tj ET")
                    y_pos -= 10  # Tighter line spacing
        
        stream_content = "\n".join(text_stream_parts)
        stream_len = len(stream_content)
        
        # Build PDF structure
        obj1 = "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        obj2 = "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        obj3 = "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        obj4 = f"4 0 obj\n<< /Length {stream_len} >>\nstream\n{stream_content}\nendstream\nendobj\n"
        obj5 = "5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n"
        
        o1 = len("%PDF-1.4\n")
        o2 = o1 + len(obj1)
        o3 = o2 + len(obj2)
        o4 = o3 + len(obj3)
        o5 = o4 + len(obj4)
        xref_offset = o5 + len(obj5)
        
        xref = (
            f"xref\n0 6\n0000000000 65535 f \n"
            f"{o1:010} 00000 n \n"
            f"{o2:010} 00000 n \n"
            f"{o3:010} 00000 n \n"
            f"{o4:010} 00000 n \n"
            f"{o5:010} 00000 n \n"
        )
        
        trailer = (
            f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF"
        )
        
        full_pdf = f"%PDF-1.4\n{obj1}{obj2}{obj3}{obj4}{obj5}{xref}{trailer}"
        return full_pdf.encode("latin-1")

class LocalFileDocumentStore:
    """
    Saves PDFs to local filesystem.
    """
    def __init__(self, base_dir: str = "/tmp/lego_ai"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    @property
    def name(self) -> str:
        return "local_file_store"
        
    def health_check(self) -> bool:
        return os.path.exists(self.base_dir)

    def save_pdf(self, document_id: str, pdf_bytes: bytes) -> str:
        file_name = f"{document_id}.pdf"
        full_path = os.path.join(self.base_dir, file_name)
        
        with open(full_path, "wb") as f:
            f.write(pdf_bytes)
            
        print(f"    [LocalFileDocumentStore] Saved PDF to {full_path}")
        return full_path
    
    # --- Retrieval Methods (NEW) ---
    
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
            print(f"    [LocalFileDocumentStore] Deleted PDF: {file_path}")
            return True
        return False
