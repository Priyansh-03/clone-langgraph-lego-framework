import os
import re
import json

def extract_placeholders(template_path):
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Match << variable >> but ignore filters like | e
    placeholders = re.findall(r'<<\s*([\w\.]+)(?:\s*\|\s*[\w\.]+)?\s*>>', content)
    return sorted(list(set(placeholders)))

def generate_template_schemas(templates_dir, output_path):
    schemas = {}
    for filename in os.listdir(templates_dir):
        if filename.endswith('.tex'):
            template_name = filename.replace('.tex', '')
            template_path = os.path.join(templates_dir, filename)
            fields = extract_placeholders(template_path)
            schemas[template_name] = fields
            
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(schemas, f, indent=4)
    
    print(f"Generated template schemas for {len(schemas)} templates at {output_path}")
    return schemas

if __name__ == "__main__":
    templates = "/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation/templates"
    output = "/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation/template_schemas.json"
    generate_template_schemas(templates, output)
