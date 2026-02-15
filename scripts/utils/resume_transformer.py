#!/usr/bin/env python3
"""
Resume Transformer Utility
Transforms resume data between different formats
"""
from typing import Dict, Any, Optional


class ResumeTransformer:
    """
    Utility class for transforming resume data between different formats
    """
    
    @staticmethod
    def to_profile_format(resume_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform parsed resume data to profile format.
        
        Args:
            resume_data: Parsed resume data from ResumeParserAgent
            
        Returns:
            Profile format dictionary
        """
        profile = {
            "basics": {},
            "workExperience": [],
            "education": [],
            "skills": {},
            "projects": [],
            "certifications": [],
            "achievements": [],
            "hobbies": []
        }
        
        # Extract basics
        if "identity" in resume_data:
            identity = resume_data["identity"]
            profile["basics"] = {
                "fullName": identity.get("FULL_NAME", ""),
                "role": identity.get("JOB_TITLE", ""),
                "email": resume_data.get("contact", {}).get("EMAIL", ""),
                "phoneNumber": resume_data.get("contact", {}).get("PHONE", ""),
                "location": resume_data.get("contact", {}).get("LOCATION", ""),
                "linkedInUrl": resume_data.get("contact", {}).get("LINKEDIN_ID", ""),
                "aboutMe": resume_data.get("summary", {}).get("ABOUT_ME", ""),
                "professionalSummary": resume_data.get("summary", {}).get("SUMMARY", "")
            }
        
        # Extract work experience
        if "experience" in resume_data:
            exp_entries = resume_data["experience"].get("EXPERIENCE_ENTRIES", [])
            for exp in exp_entries:
                profile["workExperience"].append({
                    "organization": exp.get("company", ""),
                    "role": exp.get("title", ""),
                    "startDate": exp.get("duration", "").split("–")[0].strip() if exp.get("duration") else "",
                    "endDate": exp.get("duration", "").split("–")[1].strip() if "–" in exp.get("duration", "") else "",
                    "location": "",
                    "workDescription": exp.get("description", [""])[0] if exp.get("description") else "",
                    "workDone": exp.get("description", []),
                    "achievements": []
                })
        
        # Extract education
        if "education" in resume_data:
            edu_entries = resume_data["education"].get("EDUCATION_ENTRIES", [])
            for edu in edu_entries:
                profile["education"].append({
                    "institution": edu.get("university", ""),
                    "degree": edu.get("degree", ""),
                    "startDate": edu.get("duration", "").split("–")[0].strip() if edu.get("duration") else "",
                    "endDate": edu.get("duration", "").split("–")[1].strip() if "–" in edu.get("duration", "") else "",
                    "location": ""
                })
        
        # Extract skills
        if "skills" in resume_data:
            skills = resume_data["skills"]
            profile["skills"] = {
                "technicalSkills": [
                    {"skillName": skill, "skillValue": "80"}
                    for skill in skills.get("TECHNICAL_SKILLS_TAGS", [])
                ],
                "softSkills": [],
                "coreCompetencies": []
            }
        
        # Extract projects
        if "projects_research" in resume_data:
            proj_entries = resume_data["projects_research"].get("PROJECT_ENTRIES", [])
            for proj in proj_entries:
                profile["projects"].append({
                    "name": proj.get("name", ""),
                    "role": "",
                    "startDate": "",
                    "endDate": "",
                    "client": "",
                    "projectDescription": proj.get("description", ""),
                    "technologiesUsed": "",
                    "projectResponsibilities": [proj.get("description", "")]
                })
        
        # Extract certifications
        if "certifications" in resume_data:
            cert_entries = resume_data["certifications"].get("CERTIFICATION_ENTRIES", [])
            profile["certifications"] = [
                {"name": cert, "issuer": "", "date": ""}
                for cert in cert_entries
            ]
        
        return profile
    
    @staticmethod
    def from_profile_format(profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform profile format to parsed resume data format.
        
        Args:
            profile: Profile format dictionary
            
        Returns:
            Parsed resume data format
        """
        resume_data = {
            "identity": {},
            "contact": {},
            "summary": {},
            "experience": {"EXPERIENCE_ENTRIES": []},
            "education": {"EDUCATION_ENTRIES": []},
            "skills": {},
            "projects_research": {"PROJECT_ENTRIES": []},
            "certifications": {"CERTIFICATION_ENTRIES": []}
        }
        
        # Extract basics
        basics = profile.get("basics", {})
        resume_data["identity"] = {
            "FULL_NAME": basics.get("fullName", ""),
            "FIRST_NAME": basics.get("fullName", "").split()[0] if basics.get("fullName") else "",
            "LAST_NAME": " ".join(basics.get("fullName", "").split()[1:]) if basics.get("fullName") else "",
            "JOB_TITLE": basics.get("role", ""),
            "TAGLINE": "",
            "PHOTO_PATH": ""
        }
        
        resume_data["contact"] = {
            "EMAIL": basics.get("email", ""),
            "PHONE": basics.get("phoneNumber", ""),
            "LOCATION": basics.get("location", ""),
            "WEBSITE": "",
            "LINKEDIN_ID": basics.get("linkedInUrl", ""),
            "GITHUB_ID": ""
        }
        
        resume_data["summary"] = {
            "SUMMARY": basics.get("professionalSummary", ""),
            "ABOUT_ME": basics.get("aboutMe", "")
        }
        
        # Extract work experience
        for exp in profile.get("workExperience", []):
            duration = f"{exp.get('startDate', '')} – {exp.get('endDate', '')}"
            resume_data["experience"]["EXPERIENCE_ENTRIES"].append({
                "title": exp.get("role", ""),
                "company": exp.get("organization", ""),
                "duration": duration,
                "description": exp.get("workDone", [])
            })
        
        # Extract education
        for edu in profile.get("education", []):
            duration = f"{edu.get('startDate', '')} – {edu.get('endDate', '')}"
            resume_data["education"]["EDUCATION_ENTRIES"].append({
                "degree": edu.get("degree", ""),
                "university": edu.get("institution", ""),
                "duration": duration,
                "gpa": ""
            })
        
        # Extract skills - handle both dict and list formats
        skills = profile.get("skills", {})
        technical_skills = []
        
        if isinstance(skills, dict):
            # Skills is a dict with technicalSkills, softSkills, etc.
            technical_skills = [s.get("skillName", "") if isinstance(s, dict) else str(s) 
                              for s in skills.get("technicalSkills", [])]
        elif isinstance(skills, list):
            # Skills is a list directly
            technical_skills = [s.get("skillName", "") if isinstance(s, dict) else str(s) 
                              for s in skills]
        else:
            # Fallback: try to extract from any structure
            if "technicalSkills" in profile:
                tech_skills_data = profile["technicalSkills"]
                if isinstance(tech_skills_data, list):
                    technical_skills = [s.get("skillName", "") if isinstance(s, dict) else str(s) 
                                      for s in tech_skills_data]
        
        resume_data["skills"] = {
            "TECHNICAL_SKILLS_TAGS": technical_skills,
            "SKILLS_LIST": ", ".join(technical_skills),
            "LANGUAGES": ""
        }
        
        # Extract projects
        for proj in profile.get("projects", []):
            resume_data["projects_research"]["PROJECT_ENTRIES"].append({
                "name": proj.get("name", ""),
                "description": proj.get("projectDescription", ""),
                "url": ""
            })
        
        # Extract certifications
        for cert in profile.get("certifications", []):
            resume_data["certifications"]["CERTIFICATION_ENTRIES"].append(
                cert.get("name", "")
            )
        
        return resume_data

