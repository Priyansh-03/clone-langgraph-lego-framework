import os
import json
import subprocess
import re
from pipeline import run_pipeline, flatten_data
from schema_validator import generate_template_schemas

def repair_templates(templates_dir):
    """Fixes common conversion errors like missing braces in \newcommand."""
    for filename in os.listdir(templates_dir):
        if filename.endswith('.tex'):
            path = os.path.join(templates_dir, filename)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Fix \newcommand{...}<< var >> to \newcommand{...}{<< var >>}
            updated = re.sub(r'(\\newcommand\{\\\w+\})\s*(<<.*?>>)', r'\1{\2}', content)
            
            if updated != content:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(updated)
                print(f"Repaired {filename}")

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(base_dir, 'templates')
    output_dir = os.path.join(base_dir, 'output')
    data_path = os.path.join(base_dir, 'resume_data.json')
    schema_path = os.path.join(base_dir, 'template_schemas.json')

    print("--- Phase 1: Repairing Templates ---")
    repair_templates(templates_dir)

    print("\n--- Phase 2: Updating Schemas ---")
    generate_template_schemas(templates_dir, schema_path)

    print("\n--- Phase 3: Generating Resumes ---")
    templates = sorted([f.replace('.tex', '') for f in os.listdir(templates_dir) if f.endswith('.tex')])
    
    results = []
    for t in templates:
        # Determine output filename: resumeN
        match = re.search(r'template(\d+)', t)
        if match:
            out_name = f"resume{match.group(1)}"
        else:
            # Fallback for base/raw if they are not yet renamed or others
            out_name = f"resume_{t}"
            
        print(f"Processing {t} -> {out_name}.pdf")
        run_pipeline(data_path, t, output_dir=output_dir, output_filename=out_name)
        
        pdf_path = os.path.join(output_dir, f"{out_name}.pdf")
        results.append({
            "template": t,
            "output": f"{out_name}.pdf",
            "success": os.path.exists(pdf_path)
        })

    print("\n--- Final Summary ---")
    for res in results:
        status = "✅ SUCCESS" if res["success"] else "❌ FAILED"
        print(f"{res['template']}: {status} -> {res['output']}")

if __name__ == "__main__":
    main()
