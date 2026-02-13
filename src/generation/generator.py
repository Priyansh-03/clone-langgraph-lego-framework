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

def generate_resume(data_path, template_name, output_name):
    # Setup paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(base_dir, 'templates')
    template_file = f"{template_name}.tex"
    
    if not os.path.exists(os.path.join(templates_dir, template_file)):
        print(f"Error: Template '{template_name}' not found in {templates_dir}")
        return

    # Load data
    try:
        with open(data_path, 'r') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # Setup Jinja2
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
        rendered_content = template.render(data)
        
        tex_file = f"{output_name}.tex"
        with open(tex_file, 'w') as f:
            f.write(rendered_content)
        
        print(f"Successfully rendered to {tex_file}")
        
        # Compile to PDF
        print(f"Compiling {tex_file} to PDF...")
        result = subprocess.run(
            ['pdflatex', '-interaction=nonstopmode', tex_file],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print(f"Success! Final PDF: {output_name}.pdf")
            # Cleanup auxiliary files
            for ext in ['.aux', '.log', '.out']:
                aux_file = f"{output_name}{ext}"
                if os.path.exists(aux_file):
                    os.remove(aux_file)
        else:
            print("Error: LaTeX compilation failed.")
            print(result.stdout)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Resume Factory Generator")
    parser.add_argument("--data", default="resume_data.json", help="Path to JSON data file")
    parser.add_argument("--template", required=True, help="Name of the template (e.g., 'raw' or 'base')")
    parser.add_argument("--output", default="final_resume", help="Base name for the output files")
    
    args = parser.parse_args()
    generate_resume(args.data, args.template, args.output)
