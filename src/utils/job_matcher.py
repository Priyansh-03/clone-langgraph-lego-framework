"""
Job Matching Utility
Fetches relevant jobs for user profiles using dummy matching logic
"""
import json
import random
from typing import Dict, List, Any
from pathlib import Path


def load_jobs_from_folder(jobs_folder: str = "jobs") -> List[Dict[str, Any]]:
    """
    Load all jobs from the jobs folder
    
    Args:
        jobs_folder: Path to jobs folder
        
    Returns:
        List of job dictionaries with standardized format
    """
    jobs_path = Path(jobs_folder)
    all_jobs = []
    
    if not jobs_path.exists():
        print(f"Warning: Jobs folder '{jobs_folder}' not found")
        return []
    
    # Load job_descriptions.json (main job file)
    job_desc_file = jobs_path / "job_descriptions.json"
    if job_desc_file.exists():
        with open(job_desc_file, 'r') as f:
            jobs_data = json.load(f)
            if isinstance(jobs_data, list):
                all_jobs.extend(jobs_data)
            else:
                all_jobs.append(jobs_data)
    
    # Load other job files (custom.json, etc.)
    for job_file in jobs_path.glob("*.json"):
        if job_file.name in ["job_descriptions.json"]:
            continue
        
        try:
            with open(job_file, 'r') as f:
                job_data = json.load(f)
                if isinstance(job_data, list):
                    all_jobs.extend(job_data)
                else:
                    all_jobs.append(job_data)
        except Exception as e:
            print(f"Warning: Could not load {job_file.name}: {e}")
    
    # Standardize job format
    standardized_jobs = []
    for idx, job in enumerate(all_jobs):
        standardized = {
            "id": job.get("uniq_id", f"job{idx+1}"),
            "title": job.get("job_title", "Unknown Position"),
            "company": job.get("company_name", "Unknown Company"),
            "location": job.get("city", "Remote"),
            "type": job.get("inferred_seniority_level", "Full-time"),
            "description": job.get("job_description", ""),
            "requirements": job.get("inferred_skills", []),
            "url": job.get("url", ""),
            "match_score": job.get("match_score", 0)
        }
        standardized_jobs.append(standardized)
    
    return standardized_jobs


def fetch_jobs_for_user(user_profile: Dict[str, Any], jobs_folder: str = "jobs") -> List[Dict[str, Any]]:
    """
    Fetch relevant jobs for a user profile
    Currently uses dummy matching logic, returns 1-5 random jobs from the jobs folder
    
    Args:
        user_profile: User profile dictionary with basics, skills, experience, etc.
        jobs_folder: Path to jobs folder (default: "jobs")
        
    Returns:
        List of job dictionaries
    """
    # Load all available jobs from the jobs folder
    all_jobs = load_jobs_from_folder(jobs_folder)
    
    if not all_jobs:
        print("Warning: No jobs found in jobs folder")
        return []
    
    # Dummy matching: return random 1-5 jobs for now
    # In production, this would use ML-based matching or API call
    num_jobs = min(random.randint(1, 5), len(all_jobs))
    selected_jobs = random.sample(all_jobs, num_jobs)
    
    # Add/update match score if not present
    for job in selected_jobs:
        if not job.get("match_score") or job["match_score"] == 0:
            job["match_score"] = random.randint(60, 95)
    
    return selected_jobs


def save_user_jobs(user_id: str, jobs: List[Dict[str, Any]], base_dir: str = ".") -> str:
    """
    Save jobs for a specific user
    
    Args:
        user_id: User identifier
        jobs: List of job dictionaries
        base_dir: Base directory path
        
    Returns:
        Path to saved jobs file
    """
    from pathlib import Path
    
    jobs_dir = Path(base_dir) / "input_profile"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    
    jobs_file = jobs_dir / f"{user_id}_jobs.json"
    
    with open(jobs_file, 'w') as f:
        json.dump(jobs, f, indent=4)
    
    return str(jobs_file)


def load_user_jobs(user_id: str, base_dir: str = ".") -> List[Dict[str, Any]]:
    """
    Load jobs for a specific user
    
    Args:
        user_id: User identifier
        base_dir: Base directory path
        
    Returns:
        List of job dictionaries, empty list if not found
    """
    from pathlib import Path
    
    jobs_file = Path(base_dir) / "input_profile" / f"{user_id}_jobs.json"
    
    if not jobs_file.exists():
        return []
    
    with open(jobs_file, 'r') as f:
        return json.load(f)

