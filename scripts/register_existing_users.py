#!/usr/bin/env python3
"""
Register Existing Users
Scans input_resume directory and creates profiles + fetches jobs for existing users
"""
import json
import sys
from pathlib import Path

# Add src to path
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR / "src"))

from scripts.utils.job_matcher import fetch_jobs_for_user, save_user_jobs

def register_existing_users():
    """
    Register all users who have PDFs in input_resume but no profile yet
    """
    input_resume_dir = BASE_DIR / "data/input/resumes"
    input_profile_dir = BASE_DIR / "data/input/profiles"
    
    if not input_resume_dir.exists():
        print(f"❌ Directory {input_resume_dir} does not exist")
        return
    
    # Get all PDF files
    pdf_files = list(input_resume_dir.glob("*.pdf"))
    
    if not pdf_files:
        print("ℹ️  No PDF files found in input_resume directory")
        return
    
    print(f"📁 Found {len(pdf_files)} PDF files in input_resume/")
    print("-" * 60)
    
    registered = 0
    skipped = 0
    
    for pdf_file in pdf_files:
        user_id = pdf_file.stem
        profile_path = input_profile_dir / f"{user_id}.json"
        
        # Check if profile already exists
        if profile_path.exists():
            print(f"⏭️  Skipping {user_id} - profile already exists")
            skipped += 1
            continue
        
        # Create basic profile
        profile = {
            "basics": {
                "fullName": user_id.replace("_", " ").title(),
                "role": "",
                "email": "",
                "phoneNumber": "",
                "location": "",
                "linkedInUrl": "",
                "aboutMe": "",
                "professionalSummary": ""
            },
            "workExperience": [],
            "education": [],
            "projects": [],
            "skills": [],
            "certifications": [],
            "achievements": [],
            "hobbies": [],
            "languages": []
        }
        
        # Save profile
        input_profile_dir.mkdir(parents=True, exist_ok=True)
        with open(profile_path, 'w') as f:
            json.dump(profile, f, indent=4)
        
        print(f"✅ Created profile for {user_id}")
        
        # Fetch and save jobs
        try:
            jobs = fetch_jobs_for_user(profile, str(BASE_DIR / "data/input/jobs"))
            save_user_jobs(user_id, jobs, str(BASE_DIR))
            print(f"   📋 Fetched {len(jobs)} jobs for {user_id}")
            registered += 1
        except Exception as e:
            print(f"   ⚠️  Failed to fetch jobs: {e}")
    
    print("-" * 60)
    print(f"\n📊 Summary:")
    print(f"   ✅ Registered: {registered}")
    print(f"   ⏭️  Skipped: {skipped}")
    print(f"   📝 Total: {len(pdf_files)}")


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 REGISTERING EXISTING USERS")
    print("=" * 60)
    print()
    
    register_existing_users()
    
    print()
    print("=" * 60)
    print("✨ Done!")
    print("=" * 60)

