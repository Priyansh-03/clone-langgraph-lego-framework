#!/usr/bin/env python3
"""
Job Matching Utilities
Matches user profiles to available jobs and manages job assignments
"""
import json
from pathlib import Path
from typing import List, Dict, Any


def fetch_jobs_for_user(profile: Dict[str, Any], jobs_dir: str) -> List[Dict[str, Any]]:
    """
    Fetch jobs that match a user's profile.
    
    Args:
        profile: User profile dictionary
        jobs_dir: Directory containing job JSON files
        
    Returns:
        List of matching job dictionaries
    """
    jobs_path = Path(jobs_dir)
    
    if not jobs_path.exists():
        return []
    
    # Load all job files
    all_jobs = []
    job_files = list(jobs_path.glob("*.json"))
    
    for job_file in job_files:
        try:
            with open(job_file, 'r', encoding='utf-8') as f:
                job_data = json.load(f)
                # Handle both single job objects and arrays
                if isinstance(job_data, list):
                    all_jobs.extend(job_data)
                else:
                    all_jobs.append(job_data)
        except Exception as e:
            print(f"Warning: Could not load job file {job_file}: {e}")
            continue
    
    # Simple matching: return all jobs (can be enhanced with actual matching logic)
    # For now, we return all available jobs
    return all_jobs


def save_user_jobs(user_id: str, jobs: List[Dict[str, Any]], base_dir: str) -> None:
    """
    Save jobs for a specific user.
    
    Args:
        user_id: User identifier
        jobs: List of job dictionaries
        base_dir: Base directory of the project
    """
    base_path = Path(base_dir)
    jobs_file = base_path / "data" / "input" / "profiles" / f"{user_id}_jobs.json"
    
    # Ensure directory exists
    jobs_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Save jobs
    with open(jobs_file, 'w', encoding='utf-8') as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)


def load_user_jobs(user_id: str, base_dir: str) -> List[Dict[str, Any]]:
    """
    Load jobs for a specific user.
    
    Args:
        user_id: User identifier
        base_dir: Base directory of the project
        
    Returns:
        List of job dictionaries, empty list if not found
    """
    base_path = Path(base_dir)
    jobs_file = base_path / "data" / "input" / "profiles" / f"{user_id}_jobs.json"
    
    if not jobs_file.exists():
        # Try to fetch jobs from the jobs directory
        profile_file = base_path / "data" / "input" / "profiles" / f"{user_id}.json"
        if profile_file.exists():
            try:
                with open(profile_file, 'r', encoding='utf-8') as f:
                    profile = json.load(f)
                jobs = fetch_jobs_for_user(profile, str(base_path / "data" / "input" / "jobs"))
                save_user_jobs(user_id, jobs, base_dir)
                return jobs
            except Exception:
                pass
        return []
    
    try:
        with open(jobs_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Could not load jobs for {user_id}: {e}")
        return []



