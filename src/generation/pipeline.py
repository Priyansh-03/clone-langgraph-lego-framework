import os
import json
import argparse
import subprocess
from jinja2 import Environment, FileSystemLoader

def latex_escape(text):
    if not isinstance(text, str):
        return text
    chars = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    return "".join(chars.get(c, c) for c in text)

def flatten_data(data):
    """Flattens our structured JSON data into common LaTeX placeholder keys."""
    flat = {}
    
    # Personal Info
    pi = data.get("personal_info", {})
    flat["FULL_NAME"] = pi.get("name", "")
    flat["FULLNAME"] = pi.get("name", "")
    flat["EMAIL"] = pi.get("email", "")
    flat["PHONE"] = pi.get("phone", "")
    flat["LOCATION"] = pi.get("location", "India") # Default if missing
    flat["SUMMARY"] = pi.get("summary", "")
    flat["LINKEDIN_ID"] = pi.get("linkedin_user", "")
    flat["GITHUB_ID"] = pi.get("github_user", "")
    flat["WEBSITE"] = pi.get("linkedin", "") # Mapping as a fallback
    
    # Simple list formatting for flat templates
    # This is a basic implementation; complex templates might need specific loop logic
    # but many of these flat templates expect a pre-formatted LaTeX block.
    
    # Experience
    exp_entries = []
    for exp in data.get("experience", []):
        bullets = "".join([f"\\item {latex_escape(b)}\n" for b in exp.get("bullets", [])])
        entry = (f"\\textbf{{{latex_escape(exp.get('company', ''))}}} & {latex_escape(exp.get('period', ''))} \\\\\n"
                 f"\\textit{{{latex_escape(exp.get('role', ''))}}} & {latex_escape(exp.get('location', ''))} \\\\\n"
                 f"\\begin{{itemize}}[leftmargin=0.15in, label={{}}]\n{bullets}\\end{{itemize}}\n")
        exp_entries.append(entry)
    flat["EXPERIENCE_ENTRIES"] = "\n".join(exp_entries)
    
    # Add the original structured data as well for templates like 'raw' and 'base'
    flat.update(data)
    return flat

def run_pipeline(data_path, template_name, output_dir="output", output_filename=None):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(base_dir, 'templates')
    template_file = f"{template_name}.tex"
    
    if not output_filename:
        output_filename = template_name

    if not os.path.exists(os.path.join(templates_dir, template_file)):
        print(f"Skipping {template_name}: Template not found.")
        return

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Load and Flatten Data
    try:
        with open(data_path, 'r') as f:
            raw_data = json.load(f)
        data = flatten_data(raw_data)
    except Exception as e:
        print(f"Error processing data: {e}")
        return

    # Render
    env = Environment(
        loader=FileSystemLoader(templates_dir),
        block_start_string='<%',
        block_end_string='%>',
        variable_start_string='<<',
        variable_end_string='>>',
        comment_start_string='<#',
        comment_end_string='#>',
    )
    env.filters['e'] = latex_escape

    try:
        template = env.get_template(template_file)
        rendered = template.render(data)
        
        tex_path = os.path.join(output_dir, f"{output_filename}.tex")
        with open(tex_path, 'w') as f:
            f.write(rendered)
            
        print(f"Generated {tex_path}. Compiling...")
        
        # Compile
        subprocess.run(['pdflatex', '-interaction=nonstopmode', f"{output_filename}.tex"], 
                       cwd=output_dir, capture_output=True)
        
        if os.path.exists(os.path.join(output_dir, f"{output_filename}.pdf")):
            print(f"SUCCESS: {output_filename}.pdf created.")
        else:
            print(f"FAILED: {output_filename} failed to compile.")
            
    except Exception as e:
        print(f"Error rendering {template_name}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="resume_data.json")
    parser.add_argument("--template", help="Template name or 'all'")
    args = parser.parse_args()
    
    if args.template == 'all':
        # Sort templates to ensure predictable numbering if needed, 
        # but here we use the N from templateN.tex
        templates = [f.replace('.tex', '') for f in os.listdir("templates") if f.endswith('.tex')]
        for t in templates:
            # If template name is templateN, output should be resumeN
            if t.startswith('template'):
                num = t.replace('template', '')
                run_pipeline(args.data, t, output_dir="output", output_filename=f"resume{num}")
            else:
                run_pipeline(args.data, t, output_dir="output")
    else:
        if args.template.startswith('template'):
            num = args.template.replace('template', '')
            run_pipeline(args.data, args.template, output_dir="output", output_filename=f"resume{num}")
        else:
            run_pipeline(args.data, args.template, output_dir="output")
