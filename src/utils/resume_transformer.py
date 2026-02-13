"""
Resume Transformer Utility
Transforms parsed resume data from latex_schema format to user_profile format
"""
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class ResumeTransformer:
    """
    Transforms resume data between different schema formats.
    Handles conversion from latex_schema (used by parser) to user_profile format (used by UI).
    """
    
    @staticmethod
    def _safe_get(data: Any, keys: List[str], default: Any = "") -> Any:
        """
        Safely extract value from nested dictionary structure.
        Tries multiple key variations (exact, lowercase, uppercase) and nested searches.
        
        Args:
            data: Dictionary to search
            keys: List of possible key names to try
            default: Default value if not found
            
        Returns:
            Found value or default
        """
        if not isinstance(data, dict):
            return default
            
        # Generate all key variations
        all_keys = []
        for key in keys:
            all_keys.extend([key, key.lower(), key.upper()])
        
        # Try direct lookup first (fastest)
        for key in all_keys:
            if key in data:
                value = data[key]
                if value is not None and value != "":
                    return value
        
        # Try nested search in common wrapper keys
        for wrapper in ["properties", "identity", "contact", "summary", "experience", 
                       "education", "skills", "Master Schema", "MasterSchema"]:
            if wrapper in data and isinstance(data[wrapper], dict):
                result = ResumeTransformer._safe_get(data[wrapper], keys, None)
                if result is not None:
                    return result
        
        # Deep search as last resort
        for key, value in data.items():
            if isinstance(value, dict) and key not in ["properties"]:
                result = ResumeTransformer._safe_get(value, keys, None)
                if result is not None:
                    return result
        
        return default
    
    @staticmethod
    def _extract_basics(parsed_data: Dict[str, Any]) -> Dict[str, str]:
        """Extract and transform basic information."""
        basics = {}
        
        # Extract full name
        full_name = ResumeTransformer._safe_get(
            parsed_data, 
            ["FULL_NAME", "name", "fullName", "full_name"]
        )
        basics["fullName"] = str(full_name) if full_name else ""
        
        # Extract role/title
        role = ResumeTransformer._safe_get(
            parsed_data,
            ["JOB_TITLE", "TAGLINE", "role", "title", "job_title"]
        )
        basics["role"] = str(role) if role else ""
        
        # Extract contact information
        basics["email"] = str(ResumeTransformer._safe_get(
            parsed_data, ["EMAIL", "email"]
        ))
        
        basics["phoneNumber"] = str(ResumeTransformer._safe_get(
            parsed_data, ["PHONE", "phone", "phoneNumber", "phone_number", "mobile"]
        ))
        
        basics["location"] = str(ResumeTransformer._safe_get(
            parsed_data, ["LOCATION", "ADDRESS", "location", "address", "city"]
        ))
        
        basics["linkedInUrl"] = str(ResumeTransformer._safe_get(
            parsed_data, ["LINKEDIN_ID", "linkedin", "linkedInUrl", "linkedin_url"]
        ))
        
        # Extract professional summary
        summary = ResumeTransformer._safe_get(
            parsed_data, 
            ["SUMMARY", "ABOUT_ME", "summary", "professionalSummary", "about_me", "profile"]
        )
        
        # Handle summary if it's a dict or list
        if isinstance(summary, dict):
            # Try to get SUMMARY or ABOUT_ME from the dict
            summary = summary.get("SUMMARY", summary.get("ABOUT_ME", ""))
        elif isinstance(summary, list):
            summary = " ".join(str(s) for s in summary if s)
        
        basics["professionalSummary"] = str(summary) if summary else ""
        
        # Optional fields
        basics["dateOfBirth"] = ""
        basics["aboutMe"] = basics["professionalSummary"]  # Duplicate for compatibility
        
        return basics
    
    @staticmethod
    def _extract_work_experience(parsed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract and transform work experience entries."""
        work_experience = []
        
        # Try to find experience entries
        experience_entries = ResumeTransformer._safe_get(
            parsed_data,
            ["EXPERIENCE_ENTRIES", "experience", "workExperience", "work_experience", "POSITION_ENTRIES"],
            []
        )
        
        # Handle nested structure where experience is a dict with EXPERIENCE_ENTRIES key
        if isinstance(experience_entries, dict):
            if "EXPERIENCE_ENTRIES" in experience_entries:
                experience_entries = experience_entries["EXPERIENCE_ENTRIES"]
            elif "entries" in experience_entries:
                experience_entries = experience_entries["entries"]
            else:
                # Try to extract list from dict values
                for key, value in experience_entries.items():
                    if isinstance(value, list):
                        experience_entries = value
                        break
        
        if not isinstance(experience_entries, list):
            logger.warning(f"Experience entries is not a list after extraction: {type(experience_entries)}")
            return work_experience
        
        for exp in experience_entries:
            if not isinstance(exp, dict):
                continue
            
            work_entry = {
                "organization": exp.get("company", exp.get("organization", "")),
                "role": exp.get("title", exp.get("role", exp.get("position", ""))),
                "startDate": exp.get("start_date", exp.get("startDate", "")),
                "endDate": exp.get("end_date", exp.get("endDate", "")),
                "location": exp.get("location", ""),
                "workDone": [],
                "workDescription": "",
                "achievements": []
            }
            
            # Handle duration if start/end dates not present
            if not work_entry["startDate"] and not work_entry["endDate"]:
                duration = exp.get("duration", "")
                if duration and isinstance(duration, str):
                    # Try to split duration like "2021 - 2023"
                    parts = duration.split("-")
                    if len(parts) == 2:
                        work_entry["startDate"] = parts[0].strip()
                        work_entry["endDate"] = parts[1].strip()
            
            # Handle description field (could be string, list, or dict)
            description = exp.get("description", exp.get("responsibilities", ""))
            
            if isinstance(description, list):
                # List of bullet points
                work_entry["workDone"] = [str(item) for item in description if item]
            elif isinstance(description, str) and description:
                # Single description string
                work_entry["workDescription"] = description
            elif isinstance(description, dict):
                # Sometimes description is nested
                desc_text = description.get("text", description.get("description", ""))
                if desc_text:
                    work_entry["workDescription"] = str(desc_text)
            
            # Handle highlights/achievements
            highlights = exp.get("highlights", exp.get("achievements", []))
            if isinstance(highlights, list):
                work_entry["achievements"] = [str(item) for item in highlights if item]
            
            work_experience.append(work_entry)
        
        return work_experience
    
    @staticmethod
    def _extract_education(parsed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract and transform education entries."""
        education = []
        
        education_entries = ResumeTransformer._safe_get(
            parsed_data,
            ["EDUCATION_ENTRIES", "education"],
            []
        )
        
        # Handle nested structure where education is a dict with EDUCATION_ENTRIES key
        if isinstance(education_entries, dict):
            if "EDUCATION_ENTRIES" in education_entries:
                education_entries = education_entries["EDUCATION_ENTRIES"]
            elif "entries" in education_entries:
                education_entries = education_entries["entries"]
            else:
                # Try to extract list from dict values
                for key, value in education_entries.items():
                    if isinstance(value, list):
                        education_entries = value
                        break
        
        if not isinstance(education_entries, list):
            logger.warning(f"Education entries is not a list after extraction: {type(education_entries)}")
            return education
        
        for edu in education_entries:
            if not isinstance(edu, dict):
                continue
            
            edu_entry = {
                "institution": edu.get("university", edu.get("institution", edu.get("school", ""))),
                "degree": edu.get("degree", edu.get("program", "")),
                "startDate": edu.get("start_date", edu.get("startDate", "")),
                "endDate": edu.get("end_date", edu.get("endDate", "")),
                "location": edu.get("location", "")
            }
            
            # Handle duration if start/end dates not present
            if not edu_entry["startDate"] and not edu_entry["endDate"]:
                duration = edu.get("duration", "")
                if duration and isinstance(duration, str):
                    parts = duration.split("-")
                    if len(parts) == 2:
                        edu_entry["startDate"] = parts[0].strip()
                        edu_entry["endDate"] = parts[1].strip()
                    else:
                        # Single year or date
                        edu_entry["endDate"] = duration.strip()
            
            education.append(edu_entry)
        
        return education
    
    @staticmethod
    def _extract_projects(parsed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract and transform project entries."""
        projects = []
        
        project_entries = ResumeTransformer._safe_get(
            parsed_data,
            ["PROJECT_ENTRIES", "projects", "project"],
            []
        )
        
        # Handle nested structure where projects is a dict with PROJECT_ENTRIES key
        if isinstance(project_entries, dict):
            if "PROJECT_ENTRIES" in project_entries:
                project_entries = project_entries["PROJECT_ENTRIES"]
            elif "entries" in project_entries:
                project_entries = project_entries["entries"]
            else:
                # Try to extract list from dict values
                for key, value in project_entries.items():
                    if isinstance(value, list):
                        project_entries = value
                        break
        
        if not isinstance(project_entries, list):
            logger.warning(f"Project entries is not a list after extraction: {type(project_entries)}")
            return projects
        
        for proj in project_entries:
            if not isinstance(proj, dict):
                continue
            
            proj_entry = {
                "name": proj.get("name", proj.get("title", "")),
                "role": proj.get("role", ""),
                "teamSize": proj.get("teamSize", proj.get("team_size", "")),
                "projectDescription": "",
                "technologiesUsed": proj.get("technologies", proj.get("technologiesUsed", proj.get("tech_stack", ""))),
                "startDate": proj.get("start_date", proj.get("startDate", "")),
                "endDate": proj.get("end_date", proj.get("endDate", "")),
                "projectResponsibilities": []
            }
            
            # Handle description
            description = proj.get("description", "")
            if isinstance(description, list):
                # List of responsibilities
                proj_entry["projectResponsibilities"] = [str(item) for item in description if item]
            elif isinstance(description, str) and description:
                # Single description
                proj_entry["projectDescription"] = description
            
            # Handle URL if present
            if "url" in proj:
                proj_entry["url"] = proj["url"]
            
            projects.append(proj_entry)
        
        return projects
    
    @staticmethod
    def _extract_skills(parsed_data: Dict[str, Any]) -> Dict[str, List[Dict[str, str]]]:
        """Extract and transform skills."""
        skills = {
            "technicalSkills": [],
            "softSkills": [],
            "coreCompetencies": []
        }
        
        # Try to get skills data
        skills_data = ResumeTransformer._safe_get(
            parsed_data,
            ["TECHNICAL_SKILLS_TAGS", "SKILLS_LIST", "skills", "technical_skills"],
            None
        )
        
        skill_list = []
        
        if isinstance(skills_data, list):
            # Already a list of skills
            skill_list = [str(s) for s in skills_data if s]
        elif isinstance(skills_data, str):
            # Comma-separated string
            skill_list = [s.strip() for s in skills_data.split(",") if s.strip()]
        elif isinstance(skills_data, dict):
            # Dictionary with skill categories or nested structure
            # First check if it has TECHNICAL_SKILLS_TAGS as a nested key
            if "TECHNICAL_SKILLS_TAGS" in skills_data:
                nested_skills = skills_data["TECHNICAL_SKILLS_TAGS"]
                if isinstance(nested_skills, list):
                    skill_list.extend([str(s) for s in nested_skills if s])
                elif isinstance(nested_skills, str):
                    skill_list.extend([s.strip() for s in nested_skills.split(",") if s.strip()])
            
            # Also check for category-based skills
            for category in ["technicalSkills", "technical_skills", "technical"]:
                if category in skills_data:
                    cat_skills = skills_data[category]
                    if isinstance(cat_skills, list):
                        skill_list.extend([str(s) for s in cat_skills if s])
        
        # Convert to skill objects with "name" property (frontend expects this)
        for skill_name in skill_list:
            if isinstance(skill_name, dict):
                # Already in correct format - ensure it has "name" key
                skills["technicalSkills"].append({
                    "name": skill_name.get("name", skill_name.get("skillName", str(skill_name)))
                })
            else:
                # Simple string - convert to object with "name" property
                skills["technicalSkills"].append({
                    "name": str(skill_name)
                })
        
        return skills
    
    @staticmethod
    def _extract_certifications(parsed_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract and transform certifications."""
        certifications = []
        
        # Try multiple possible locations for certifications
        cert_entries = ResumeTransformer._safe_get(
            parsed_data,
            ["CERTIFICATION_ENTRIES", "certifications", "certificates", "certification"],
            []
        )
        
        # Handle nested structure where certifications is a dict with CERTIFICATION_ENTRIES key
        if isinstance(cert_entries, dict):
            if "CERTIFICATION_ENTRIES" in cert_entries:
                cert_entries = cert_entries["CERTIFICATION_ENTRIES"]
            elif "entries" in cert_entries:
                cert_entries = cert_entries["entries"]
            else:
                # Try to extract list from dict values
                for key, value in cert_entries.items():
                    if isinstance(value, list):
                        cert_entries = value
                        break
        
        if not isinstance(cert_entries, list):
            logger.warning(f"Certification entries is not a list after extraction: {type(cert_entries)}")
            return certifications
        
        for cert in cert_entries:
            if isinstance(cert, dict):
                # Dictionary format with detailed info
                cert_entry = {
                    "name": cert.get("name", cert.get("title", cert.get("certification", ""))),
                    "issuer": cert.get("issuer", cert.get("organization", cert.get("certificate", cert.get("issuing_organization", "")))),
                    "date": cert.get("year", cert.get("date", cert.get("issued", "")))
                }
            else:
                # String format - just the certification name
                cert_entry = {
                    "name": str(cert),
                    "issuer": "",
                    "date": ""
                }
            
            certifications.append(cert_entry)
        
        return certifications
    
    @staticmethod
    def _extract_languages(parsed_data: Dict[str, Any]) -> List[str]:
        """Extract languages."""
        languages_data = ResumeTransformer._safe_get(
            parsed_data,
            ["LANGUAGES", "languages"],
            []
        )
        
        if isinstance(languages_data, str) and languages_data:
            return [lang.strip() for lang in languages_data.split(",") if lang.strip()]
        elif isinstance(languages_data, list):
            return [str(lang) for lang in languages_data if lang]
        
        return []
    
    @staticmethod
    def transform_to_profile(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform parsed resume data to user profile format.
        
        Args:
            parsed_data: Resume data in latex_schema format
            
        Returns:
            Profile data in user_profile.json format
        """
        logger.info("Transforming parsed resume data to profile format")
        
        try:
            profile = {
                "basics": ResumeTransformer._extract_basics(parsed_data),
                "workExperience": ResumeTransformer._extract_work_experience(parsed_data),
                "education": ResumeTransformer._extract_education(parsed_data),
                "projects": ResumeTransformer._extract_projects(parsed_data),
                "skills": ResumeTransformer._extract_skills(parsed_data),
                "certifications": ResumeTransformer._extract_certifications(parsed_data),
                "languages": ResumeTransformer._extract_languages(parsed_data),
                "hobbies": []
            }
            
            logger.info(f"Transformation complete: {len(profile['workExperience'])} work experiences, "
                       f"{len(profile['education'])} education entries, "
                       f"{len(profile['projects'])} projects, "
                       f"{len(profile['skills']['technicalSkills'])} skills")
            
            return profile
            
        except Exception as e:
            logger.error(f"Error transforming resume data: {str(e)}", exc_info=True)
            raise

