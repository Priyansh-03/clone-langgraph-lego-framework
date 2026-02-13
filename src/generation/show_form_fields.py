import json
import argparse
import os

def show_fields(template_name=None):
    schema_path = "/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation/template_schemas.json"
    
    if not os.path.exists(schema_path):
        print("Error: template_schemas.json not found. Run schema_validator.py first.")
        return

    with open(schema_path, 'r') as f:
        schemas = json.load(f)

    if template_name:
        if template_name in schemas:
            print(f"\n--- Required Fields for Template: {template_name} ---")
            for field in schemas[template_name]:
                print(f"- {field}")
        else:
            print(f"Error: Template '{template_name}' not found.")
    else:
        print("\n--- Available Templates and their Fields ---")
        for t, fields in schemas.items():
            print(f"\n[{t}] ({len(fields)} fields)")
            # Show top 5 fields as a preview
            for f in fields[:5]:
                print(f"  - {f}")
            if len(fields) > 5:
                print(f"  ... and {len(fields)-5} more.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="View required form fields for templates")
    parser.add_argument("--template", help="Specific template name to view")
    args = parser.parse_args()
    show_fields(args.template)
