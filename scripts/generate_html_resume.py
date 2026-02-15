#!/usr/bin/env python3
"""
HTML-based resume generation script.
Uses Jinja2 templates and converts to PDF via WeasyPrint or wkhtmltopdf.
"""

import os
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lego_framework.lib.html_capabilities import Jinja2HtmlRenderer, get_best_html_converter

def generate_html_resume(json_path: str, output_path: str, template: str = "modern.html"):
    """
    Generate a PDF resume from JSON using HTML templates.
    
    Args:
        json_path: Path to tailored resume JSON file
        output_path: Path where PDF should be saved
        template: Name of the HTML template to use
    """
    print(f"="*80)
    print("HTML RESUME GENERATION")
    print(f"="*80)
    
    # Load JSON data
    print(f"\n[1/3] Loading resume data from: {json_path}")
    with open(json_path, 'r') as f:
        resume_data = json.load(f)
    
    # Render HTML
    print(f"[2/3] Rendering HTML template: {template}")
    renderer = Jinja2HtmlRenderer(templates_dir="html_resume_templates")
    html_content = renderer.render(template, resume_data)
    
    # Convert to PDF
    print(f"[3/3] Converting to PDF: {output_path}")
    converter = get_best_html_converter()
    converter.convert(html_content, output_path)
    
    print(f"\n{'='*80}")
    print(f"SUCCESS! PDF generated at: {output_path}")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate PDF resume from JSON using HTML/Jinja2")
    parser.add_argument("json_file", help="Path to tailored resume JSON file")
    parser.add_argument("-o", "--output", help="Output PDF path (default: resume.pdf)", default="resume.pdf")
    parser.add_argument("-t", "--template", help="HTML template name (default: modern.html)", default="modern.html")
    
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.json_file):
        print(f"Error: JSON file not found: {args.json_file}")
        sys.exit(1)
    
    try:
        generate_html_resume(args.json_file, args.output, args.template)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
