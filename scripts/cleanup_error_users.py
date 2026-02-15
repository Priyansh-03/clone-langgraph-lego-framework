#!/usr/bin/env python3
"""
Cleanup Error Users
Removes duplicate and test users from the system
"""
import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent

# List of error users to remove
ERROR_USERS = [
    "GARIMA%20CHAWLA%20MEHTA",  # URL encoded duplicate
    "PRIYANSH_SRIVASTAVA",       # Duplicate
    "hhhij",                     # Test user
    "Test_Manual",               # Test user
    "TestUserWebThreading",      # Test user
]

def cleanup_user(user_id):
    """Remove all files and folders for a user"""
    removed = []
    
    # 1. Remove profile JSON
    profile_path = BASE_DIR / "data/input/profiles" / f"{user_id}.json"
    if profile_path.exists():
        os.remove(profile_path)
        removed.append(f"Profile: {profile_path.name}")
    
    # 2. Remove jobs JSON
    jobs_path = BASE_DIR / "data/input/profiles" / f"{user_id}_jobs.json"
    if jobs_path.exists():
        os.remove(jobs_path)
        removed.append(f"Jobs: {jobs_path.name}")
    
    # 3. Remove resume PDF
    resume_path = BASE_DIR / "data/input/resumes" / f"{user_id}.pdf"
    if resume_path.exists():
        os.remove(resume_path)
        removed.append(f"Resume: {resume_path.name}")
    
    # 4. Remove results directory
    results_dir = BASE_DIR / "data/output/results" / user_id
    if results_dir.exists():
        shutil.rmtree(results_dir)
        removed.append(f"Results: {results_dir.name}/")
    
    # 5. Remove image if exists
    for ext in ['jpg', 'jpeg', 'png', 'gif']:
        image_path = BASE_DIR / "input_images" / f"{user_id}.{ext}"
        if image_path.exists():
            os.remove(image_path)
            removed.append(f"Image: {image_path.name}")
    
    return removed

def main():
    print("=" * 60)
    print("🧹 CLEANING UP ERROR USERS")
    print("=" * 60)
    print()
    
    total_removed = 0
    
    for user_id in ERROR_USERS:
        print(f"Removing: {user_id}")
        removed = cleanup_user(user_id)
        
        if removed:
            for item in removed:
                print(f"  ✅ {item}")
            total_removed += 1
        else:
            print(f"  ⏭️  Nothing to remove")
        print()
    
    print("=" * 60)
    print(f"✨ Cleanup complete! Removed {total_removed} users.")
    print("=" * 60)

if __name__ == "__main__":
    main()


