import os
import re

def convert_to_jinja(content):
    # Pattern 1: {{{ VARIABLE }}}
    content = re.sub(r'\{\{\{\s*(\w+)\s*\}\}\}', r'<< \1 | e >>', content)
    
    # Pattern 2: {{ VARIABLE }}
    # We avoid matching our own << >> or and standard { }
    # Using a negative lookahead/lookbehind approach or just being specific
    content = re.sub(r'(?<!\{)\{\{\s*(\w+)\s*\}\}(?!\})', r'<< \1 | e >>', content)
    
    return content

def batch_convert(source_dir, target_dir):
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        
    for filename in os.listdir(source_dir):
        if filename.endswith('.tex'):
            source_path = os.path.join(source_dir, filename)
            target_path = os.path.join(target_dir, filename)
            
            with open(source_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            jinja_content = convert_to_jinja(content)
            
            # Special case for loops if we detect common patterns like "entries"
            # This is a bit speculative but helps for common LaTeX list structures
            # For now, we mainly focus on variable substitution as requested.
            
            with open(target_path, 'w', encoding='utf-8') as f:
                f.write(jinja_content)
            
            print(f"Converted and moved {filename} to {target_dir}")

if __name__ == "__main__":
    source = "/home/priyanshsrivastava/Office/Programs/misc/find logic/test samples"
    target = "/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation/templates"
    batch_convert(source, target)
