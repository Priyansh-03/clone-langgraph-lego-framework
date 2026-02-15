#!/usr/bin/env python3
"""
Batch HTML resume generation with automatic template assignment.
Each job gets a unique template for visual variety.
"""

import os
import sys
from pathlib import Path
import glob

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lego_framework.lib.html_capabilities import Jinja2HtmlRenderer

# Template assignment mapping
TEMPLATE_ROTATION = [
    "modern.html",      # Job 1: Modern with blue accents
    "classic.html",     # Job 2: Classic serif style
    "sidebar.html",     # Job 3: Dark sidebar layout
    "minimal.html",     # Job 4: Ultra-clean minimal
    "timeline.html"     # Job 5+: Timeline with decorators
]

def batch_generate_with_templates(input_dir: str = "results/tailoring"):
    """
    Generate HTML resumes with automatically assigned templates.
    
    Args:
        input_dir: Directory containing job*_tailored.json files
    """
    print("="*80)
    print("BATCH HTML RESUME GENERATION - MULTI-TEMPLATE")
    print("="*80)
    
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"Error: Directory not found: {input_dir}")
        return
    
    # Find all tailored JSON files
    json_files = sorted(glob.glob(str(input_path / "job*_tailored.json")))
    
    if not json_files:
        print(f"No job*_tailored.json files found in {input_dir}")
        return
    
    print(f"\nFound {len(json_files)} tailored resume(s)")
    print(f"Using {len(TEMPLATE_ROTATION)} different templates\n")
    
    # Initialize renderer
    renderer = Jinja2HtmlRenderer(templates_dir="html_resume_templates")
    
    # Process each file with assigned template
    for idx, json_file in enumerate(json_files):
        json_path = Path(json_file)
        job_id = json_path.stem.replace("_tailored", "")
        html_path = json_path.parent / f"{job_id}_resume.html"
        
        # Assign template (rotate if more jobs than templates)
        template = TEMPLATE_ROTATION[idx % len(TEMPLATE_ROTATION)]
        template_name = template.replace(".html", "").title()
        
        print(f"[{job_id.upper()}] Template: {template_name}")
        print(f"  Input:  {json_path.name}")
        print(f"  Output: {html_path.name}")
        
        try:
            # Load JSON
            import json
            with open(json_path, 'r') as f:
                resume_data = json.load(f)
            
            # Render HTML with assigned template
            html_content = renderer.render(template, resume_data)
            
            # Save HTML
            with open(html_path, 'w') as f:
                f.write(html_content)
            
            print(f"  ✓ Success!\n")
            
        except Exception as e:
            print(f"  ✗ Error: {e}\n")
    
    print(f"{'='*80}")
    print(f"HTML generation complete!")
    print(f"\nTemplate assignments:")
    for idx, template in enumerate(TEMPLATE_ROTATION[:len(json_files)], 1):
        print(f"  Job {idx}: {template.replace('.html', '').title()} Template")
    print(f"\nGenerated files in: {input_dir}/")
    print(f"\nTo convert to PDF:")
    print(f"  1. Open each HTML file in your browser")
    print(f"  2. Press Ctrl+P (Cmd+P on Mac)")
    print(f"  3. Select 'Save as PDF'")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    batch_generate_with_templates()
