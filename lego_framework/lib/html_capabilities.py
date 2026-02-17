"""
HTML Resume Generator Capabilities

This module provides capabilities for:
1. Mapping structured data to HTML templates
"""

import re
import os
import shutil
from typing import Dict, Any, Optional
from pathlib import Path


class HtmlTemplateMapper:
    """
    Capability: Maps flat variables to HTML template placeholders.
    """
    
    def __init__(self, templates_dir: str):
        self.templates_dir = Path(templates_dir)
    
    def map_json_to_template(self, resume_json: Dict[str, Any], template_id: int) -> str:
        """
        Expects a FLAT dictionary from ResumeViewModelAgent (with HTML-formatted values).
        Directly replaces {{VARIABLE}} in the template.
        """
        # Load template
        template_path = self.templates_dir / f"{template_id}.html"
        if not template_path.exists():
            raise FileNotFoundError(f"Template {template_id}.html not found in {self.templates_dir}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        # Replace all variables
        filled_content = self._fill_variables(template_content, resume_json)
        
        return filled_content

    def _fill_variables(self, template: str, data: Dict[str, Any]) -> str:
        """Replace all {{VARIABLE}} placeholders with actual data"""
        result = template
        for key, value in data.items():
            placeholder = f"{{{{{key}}}}}"
            str_value = str(value) if value is not None else ""
            result = result.replace(placeholder, str_value)
        
        # Clean up any remaining unfilled variables (set to empty)
        # Note: Be careful not to break {{Angular}} or other JS frameworks if present.
        # Strict pattern: {{UPPERCASE_WITH_UNDERSCORES}}
        result = re.sub(r'\{\{[A-Z_0-9]+\}\}', '', result)
        return result

    def get_assets_path(self, template_id: int) -> Optional[Path]:
        """Return the path to the assets directory for the template"""
        assets_dir = self.templates_dir / f"{template_id}_files"
        if assets_dir.exists() and assets_dir.is_dir():
            return assets_dir
        return None
