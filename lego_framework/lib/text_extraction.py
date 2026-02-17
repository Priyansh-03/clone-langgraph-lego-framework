from typing import Protocol, runtime_checkable, Optional
import os
import io

@runtime_checkable
class TextExtractor(Protocol):
    def extract(self, file_path: str) -> str:
        ...

class StandardTextExtractor:
    """
    Standard implementation of TextExtractor using pypdf and python-docx.
    """
    @property
    def name(self) -> str:
        return "standard_text_extractor"
        
    def health_check(self) -> bool:
        # Check if we can import necessary libraries
        try:
            import pypdf
            return True
        except ImportError:
            return False

    def extract(self, file_path: str) -> str:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.pdf':
            return self._extract_pdf(file_path)
        elif ext == '.docx':
            return self._extract_docx(file_path)
        elif ext == '.txt':
            return self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
            
    
    def cleanup_text(self, text: str) -> str:
        """
        Light cleanup using Python stdlib.
        - Fix encoding artifacts
        - Preserve structure
        """
        if not text:
            return ""
            
        # 1. Fix specific encoding artifacts
        replacements = {
            "\u2022": "•",
            "\u2013": "–",
            "\u2014": "-",
            "\u00a0": " ",  # Non-breaking space
            "\t": "    "    # Standardize tabs
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
            
        # 2. Preserve formatting while cleaning
        # Normalize newlines but try to preserve paragraph breaks vs line breaks
        # Strategy: 
        # - Split by lines
        # - Strip trailing whitespace
        # - Keep empty lines (they indicate section spacing)
        
        lines = text.splitlines()
        cleaned_lines = []
        for line in lines:
            cleaned_lines.append(line.rstrip())
            
        return "\n".join(cleaned_lines)

    def _extract_pdf(self, file_path: str) -> str:
        import pypdf
        text = ""
        with open(file_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            for page in reader.pages:
                # layout_mode=True helps preserve some structure in pypdf > 3
                # fixed_width_page_ids might help if we knew them, but simple extraction:
                # extract_text(extraction_mode="layout") is available in newer pypdf
                try:
                    page_text = page.extract_text(extraction_mode="layout")
                except Exception:
                    page_text = page.extract_text()
                    
                text += page_text + "\n"
        return text
        
    def _extract_docx(self, file_path: str) -> str:
        import docx
        doc = docx.Document(file_path)
        # Preserve some structure by keeping paragraphs distinct
        # docx automatically handles structure well, just need to join correctly
        text_parts = []
        for para in doc.paragraphs:
            # Bullet points in docx are properties, not text characters usually.
            # We can try to detect them but the python-docx library doesn't always expose list style easily in .text
            # But simple text extraction is requested.
            text_parts.append(para.text)
            
        raw_text = "\n".join(text_parts)
        return raw_text
        
    def _extract_txt(self, file_path: str) -> str:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            raw_text = f.read()
        return raw_text

