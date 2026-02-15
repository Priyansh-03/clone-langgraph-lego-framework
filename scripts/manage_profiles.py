#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

PROFILE_DIR = Path("data/input/profiles")
TEMPLATE_FILE = PROFILE_DIR / "user_profile.json"

def load_json(path):
    if not path.exists():
        return {}
    with open(path, 'r') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=4)
    print(f"Profile saved to {path}")

def get_input(prompt, default=None):
    if default:
        user_input = input(f"{prompt} [{default}]: ").strip()
        return user_input if user_input else default
    return input(f"{prompt}: ").strip()

def create_profile():
    print("\n--- Create New Profile ---")
    name = get_input("Enter profile name (e.g., JohnDoe): ")
    if not name:
        print("Profile name is required.")
        return

    filename = f"{name}.json"
    filepath = PROFILE_DIR / filename
    
    if filepath.exists():
        print(f"Profile '{name}' already exists.")
        if get_input("Overwrite? (y/n)", "n").lower() != 'y':
            return

    # Load template for structure
    template = load_json(TEMPLATE_FILE)
    if not template:
        print("Warning: Template 'user_profile.json' not found. Using empty structure.")
        template = {
            "basics": {},
            "workExperience": [],
            "education": [],
            "skills": {},
            "projects": []
        }

    profile = {"basics": {}, "workExperience": [], "education": [], "skills": {}, "projects": [], "certifications": [], "hobbies": []}

    # Basics
    print("\n[Basics]")
    for key in ["fullName", "role", "email", "phoneNumber", "location", "linkedInUrl", "aboutMe", "professionalSummary"]:
         profile["basics"][key] = get_input(f"  {key}", template.get("basics", {}).get(key, ""))

    # Lists - Helper to add items
    def add_list_item(section_name, prompt_fields):
        items = []
        print(f"\n[{section_name}]")
        while True:
            if get_input(f"  Add {section_name} item? (y/n)", "n").lower() != 'y':
                break
            item = {}
            for field in prompt_fields:
                item[field] = get_input(f"    {field}")
            
            # Special handling for arrays within items (e.g. workDone)
            if section_name == "Work Experience":
                 item["workDone"] = []
                 while get_input("    Add highlight/bullet? (y/n)", "n").lower() == 'y':
                     item["workDone"].append(get_input("      Bullet"))
                 
                 item["achievements"] = []
                 while get_input("    Add achievement? (y/n)", "n").lower() == 'y':
                     item["achievements"].append(get_input("      Achievement"))
            
            if section_name == "Projects":
                 item["projectResponsibilities"] = []
                 while get_input("    Add responsibility/bullet? (y/n)", "n").lower() == 'y':
                     item["projectResponsibilities"].append(get_input("      Bullet"))
            
            items.append(item)
        return items

    profile["workExperience"] = add_list_item("Work Experience", ["organization", "role", "startDate", "endDate", "location", "workDescription"])
    profile["education"] = add_list_item("Education", ["institution", "degree", "startDate", "endDate", "location"])
    profile["projects"] = add_list_item("Projects", ["name", "role", "startDate", "endDate", "client", "projectDescription", "technologiesUsed"])
    
    # Skills - Simplified for CLI
    print("\n[Skills]")
    profile["skills"] = {"technicalSkills": [], "softSkills": [], "coreCompetencies": []}
    for cat in ["technicalSkills", "softSkills", "coreCompetencies"]:
        while get_input(f"  Add {cat}? (y/n)", "n").lower() == 'y':
            name = get_input(f"    Name")
            if name:
                 profile["skills"][cat].append({"skillName": name, "skillValue": "80"})

    # Hobbies
    print("\n[Hobbies]")
    profile["hobbies"] = []
    while get_input("  Add Hobby? (y/n)", "n").lower() == 'y':
        profile["hobbies"].append(get_input("    Hobby"))

    save_json(filepath, profile)

def update_profile():
    print("\n--- Update Profile ---")
    files = list(PROFILE_DIR.glob("*.json"))
    if not files:
        print("No profiles found.")
        return

    print("Available profiles:")
    for i, f in enumerate(files):
        print(f"{i+1}. {f.name}")
    
    try:
        choice = int(get_input("Select profile number")) - 1
        if 0 <= choice < len(files):
            filepath = files[choice]
            data = load_json(filepath)
            
            # Simple edit for basics
            print("\n[Edit Basics]")
            basics = data.get("basics", {})
            for key in basics:
                new_val = get_input(f"  {key}", basics[key])
                basics[key] = new_val
            data["basics"] = basics
            
            save_json(filepath, data)
        else:
            print("Invalid selection.")
    except ValueError:
        print("Invalid input.")

def list_profiles():
    print("\n--- Profiles ---")
    for f in PROFILE_DIR.glob("*.json"):
        print(f"- {f.name}")

def main():
    if not PROFILE_DIR.exists():
        PROFILE_DIR.mkdir()

    if len(sys.argv) < 2:
        print("Usage: python3 manage_profiles.py [create|update|list]")
        return

    cmd = sys.argv[1]
    if cmd == "create":
        create_profile()
    elif cmd == "update":
        update_profile()
    elif cmd == "list":
        list_profiles()
    else:
        print("Unknown command.")

if __name__ == "__main__":
    main()
