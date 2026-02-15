#!/usr/bin/env python3
"""
Regenerate Jobs for All Users
Updates job assignments for all existing users from the jobs folder
"""
import json
import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))

from scripts.utils.job_matcher import fetch_jobs_for_user, save_user_jobs

def regenerate_all_jobs():
    """
    Regenerate jobs for all users who have profiles
    """
    input_profile_dir = BASE_DIR / "data/input/profiles"
    
    if not input_profile_dir.exists():
        print(f"❌ Directory {input_profile_dir} does not exist")
        return
    
    # Get all profile JSON files
    profile_files = list(input_profile_dir.glob("*.json"))
    profile_files = [f for f in profile_files if f.name not in ["user_profile.json"] and not f.name.endswith("_jobs.json")]
    
    if not profile_files:
        print("ℹ️  No profile files found")
        return
    
    print(f"📁 Found {len(profile_files)} user profiles")
    print("-" * 60)
    
    regenerated = 0
    failed = 0
    
    for profile_file in profile_files:
        user_id = profile_file.stem
        
        try:
            # Load profile
            with open(profile_file, 'r') as f:
                profile = json.load(f)
            
            # Fetch and save jobs
            jobs = fetch_jobs_for_user(profile, str(BASE_DIR / "data/input/jobs"))
            save_user_jobs(user_id, jobs, str(BASE_DIR))
            
            print(f"✅ Regenerated {len(jobs)} jobs for {user_id}")
            regenerated += 1
            
        except Exception as e:
            print(f"❌ Failed to regenerate jobs for {user_id}: {e}")
            failed += 1
    
    print("-" * 60)
    print(f"\n📊 Summary:")
    print(f"   ✅ Regenerated: {regenerated}")
    print(f"   ❌ Failed: {failed}")
    print(f"   📝 Total: {len(profile_files)}")


if __name__ == "__main__":
    print("=" * 60)
    print("🔄 REGENERATING JOBS FOR ALL USERS")
    print("=" * 60)
    print()
    
    regenerate_all_jobs()
    
    print()
    print("=" * 60)
    print("✨ Done!")
    print("=" * 60)


