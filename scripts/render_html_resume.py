#!/usr/bin/env python3
"""
Test HTML rendering (without PDF conversion).
Creates HTML file that can be manually printed to PDF from browser.
"""

import os
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lego_framework.lib.html_capabilities import Jinja2HtmlRenderer

def render_html_resume(json_path: str, output_html: str, template: str = "modern.html"):
    """
    Render resume JSON to HTML file.
    
    Args:
        json_path: Path to tailored resume JSON file
        output_html: Path where HTML should be saved
        template: Name of the HTML template to use
    """
    print(f"="*80)
    print("HTML RESUME RENDERING")
    print(f"="*80)
    
    # Load JSON data
    print(f"\n[1/2] Loading resume data from: {json_path}")
    with open(json_path, 'r') as f:
        resume_data = json.load(f)
    
    # Render HTML
    print(f"[2/2] Rendering HTML template: {template}")
    renderer = Jinja2HtmlRenderer(templates_dir="html_resume_templates")
    html_content = renderer.render(template, resume_data)
    
    # Save HTML
    with open(output_html, 'w') as f:
        f.write(html_content)
    
    print(f"\n{'='*80}")
    print(f"SUCCESS! HTML generated at: {output_html}")
    print(f"\nTo convert to PDF:")
    print(f"  1. Open {output_html} in your browser")
    print(f"  2. Press Ctrl+P (Cmd+P on Mac)")
    print(f"  3. Save as PDF")
    print(f"\nOr install weasyprint: pip install weasyprint")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Render HTML resume from JSON")
    parser.add_argument("json_file", help="Path to tailored resume JSON file")
    parser.add_argument("-o", "--output", help="Output HTML path (default: resume.html)", default="resume.html")
    parser.add_argument("-t", "--template", help="HTML template name (default: modern.html)", default="modern.html")
    
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.json_file):
        print(f"Error: JSON file not found: {args.json_file}")
        sys.exit(1)
    
    try:
        render_html_resume(args.json_file, args.output, args.template)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
