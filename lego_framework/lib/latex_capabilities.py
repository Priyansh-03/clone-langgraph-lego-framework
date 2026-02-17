"""
LaTeX Resume Generator Capabilities

This module provides capabilities for:
1. Parsing resume text into structured data
2. Mapping structured data to LaTeX templates
3. Compiling LaTeX to PDF
"""

import re
import os
import subprocess
import tempfile
import shutil
from typing import Dict, List, Optional, Any
from pathlib import Path


class ResumeDataParser:
    """
    Parses tailored resume text into structured data using regex patterns.
    NO LLM - pure regex/string parsing for deterministic results.
    """
    
    def parse(self, resume_text: str) -> Dict[str, Any]:
        """
        Parse resume text into structured data matching latex_schema.json
        
        Returns a FLAT dictionary with ALL possible template variables.
        Missing values are set to empty strings.
        """
        # Extract base data
        full_name = self._extract_name(resume_text)
        email = self._extract_email(resume_text)
        phone = self._extract_phone(resume_text)
        location = self._extract_location(resume_text)
        website = self._extract_website(resume_text)
        linkedin = self._extract_linkedin(resume_text)
        github = self._extract_github(resume_text)
        tagline = self._extract_tagline(resume_text)
        summary = self._extract_summary(resume_text)
        prog_langs = self._extract_programming_languages(resume_text)
        tools = self._extract_tools(resume_text)
        tech_skills = self._extract_technical_skills(resume_text)
        experience = self._extract_experience(resume_text)
        projects = self._extract_projects(resume_text)
        education = self._extract_education(resume_text)
        certifications = self._extract_certifications(resume_text)
        
        # Split name
        name_parts = full_name.split()
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[-1] if len(name_parts) > 1 else ""
        middle_name = " ".join(name_parts[1:-1]) if len(name_parts) > 2 else ""
        
        # Build FLAT dictionary with ALL schema fields
        # This ensures every template gets every variable it might need
        return {
            # === IDENTITY ===
            "FULL_NAME": full_name,
            "FIRST_NAME": first_name,
            "LAST_NAME": last_name,
            "TAGLINE": tagline,
            "JOB_TITLE": tagline,
            
            # === ACADEMIC IDENTITY ===
            "DEGREE": "",
            "SPECIALIZATION": "",
            "COURSE": "",
            "ROLL_NUMBER": "",
            "UNIVERSITY": "",
            
            # === CONTACT ===
            "EMAIL": email,
            "EMAIL_PRIMARY": email,
            "EMAIL_SECONDARY": "",
            "PHONE": phone,
            "ADDRESS": location,
            "LOCATION": location,
            "CITIZENSHIP": "",
            "NATIONALITY": "",
            "BIRTH_DATE": "",
            "BIRTH_YEAR": "",
            "LANGUAGES": "",
            "WEBSITE": website,
            "WEBSITE_OR_LINKEDIN": linkedin or website,
            
            # === SOCIAL PROFILES ===
            "LINKEDIN_ID": linkedin,
            "GITHUB_ID": github,
            "GITLAB_ID": "",
            "TWITTER_HANDLE": "",
            "FACEBOOK_HANDLE": "",
            "YOUTUBE_HANDLE": "",
            "MASTODON_HANDLE": "",
            "MASTODON_URL": "",
            "ORCID": "",
            "CODEWARS_PROFILE": "",
            
            # === MEDIA ===
            "PHOTO_PATH": "",
            "LOGO_PATH": "",
            
            # === SUMMARY ===
            "SUMMARY": summary,
            "ABOUT_ME": summary,
            "LIFE_PHILOSOPHY": "",
            
            # === EXPERIENCE ===
            "EXPERIENCE_ENTRIES": experience,
            "POSITION_ENTRIES": experience,
            "CURRICULUM_ENTRIES": "",
            
            # === PROJECTS / RESEARCH ===
            "PROJECT_ENTRIES": projects,
            "RESEARCH_ENTRIES": "",
            "PUBLICATION_ENTRIES": "",
            "PUBLICATION_SECTIONS": "",
            "PUBLICATION_TEXT": "",
            
            # === EDUCATION ===
            "EDUCATION_ENTRIES": education,
            "EDUCATION_TABLE_ROWS": "",
            "EDUCATION_TEXT": "",
            "EDUCATION_EMPLOYMENT_ENTRIES": f"{education}\n\n{experience}" if education and experience else education or experience,
            "DEGREE_ENTRIES": "",
            
            # === SKILLS ===
            "TECHNICAL_SKILLS_TAGS": tech_skills,
            "TECHNICAL_SKILLS_SECTIONS": "",
            "SKILLS_LIST": tech_skills,
            "STRENGTHS_TAGS": "",
            "SPECIALIZATIONS": "",
            
            # === PROGRAMMING ===
            "PROGRAMMING_LANGUAGES": prog_langs,
            "PROGRAMMING_SKILLS": prog_langs,
            "PROGRAMMING_SKILLS_BARS": "",
            "TOOLS": tools,
            "TOOLS_FRAMEWORKS": tools,
            "OPERATING_SYSTEMS": "",
            
            # === COURSES ===
            "CSE_MATH_COURSES": "",
            "OTHER_COURSES": "",
            "KEY_COURSES": "",
            
            # === ACHIEVEMENTS ===
            "CERTIFICATION_ENTRIES": certifications,
            "CERTIFICATES_ENTRIES": certifications,
            "GRANTS_SECTIONS": "",
            "ACHIEVEMENT_ENTRIES": "",
            "ACHIEVEMENTS": "",
            "MOST_PROUD_OF": "",
            
            # === ACADEMIC SERVICE ===
            "TEACHING_ADVISING_SECTIONS": "",
            "SERVICE_SECTIONS": "",
            "CREATIVE_ACTIVITY_SECTIONS": "",
            
            # === LANGUAGE PROFICIENCY ===
            "LANGUAGE_ENTRIES": "",
            "LANGUAGE_SKILLS": "",
            
            # === REFERENCES ===
            "REFEREE_ENTRIES": "",
            
            # === VISUALS ===
            "WHEELCHART_DATA": "",
            
            # === TWENTYSECOND CV ===
            "SKILL_CENTER": "",
            "SKILL_1": "",
            "SKILL_2": "",
            "SKILL_3": "",
            "SKILL_4": "",
            
            # === BIBLIOGRAPHY ===
            "AUTHOR_FIRST_NAME": first_name,
            "AUTHOR_MIDDLE_NAME": middle_name,
            "AUTHOR_LAST_NAME": last_name,
        }
    
    def _extract_name(self, text: str) -> str:
        """Extract name from first line or SUMMARY section"""
        lines = text.strip().split('\n')
        if lines:
            first_line = lines[0].strip()
            # Remove common prefixes
            name = re.sub(r'^(Name:|RESUME OF|CV OF)\s*', '', first_line, flags=re.IGNORECASE)
            if len(name) < 50 and name:  # Reasonable name length
                return name
        return "Your Name"
    
    def _extract_email(self, text: str) -> str:
        """Extract email address"""
        match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        return match.group(0) if match else ""
    
    def _extract_phone(self, text: str) -> str:
        """Extract phone number"""
        # Match various phone formats
        patterns = [
            r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return ""
    
    def _extract_location(self, text: str) -> str:
        """Extract location/address"""
        # Look for common location patterns
        match = re.search(r'(?:Location|Address|Based in):\s*([^\n]+)', text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""
    
    def _extract_website(self, text: str) -> str:
        """Extract personal website"""
        match = re.search(r'https?://(?:www\.)?([a-zA-Z0-9-]+\.[a-zA-Z]{2,})(?:/[^\s]*)?', text)
        return match.group(0) if match else ""
    
    def _extract_linkedin(self, text: str) -> str:
        """Extract LinkedIn ID"""
        match = re.search(r'linkedin\.com/in/([a-zA-Z0-9-]+)', text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_github(self, text: str) -> str:
        """Extract GitHub ID"""
        match = re.search(r'github\.com/([a-zA-Z0-9-]+)', text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_tagline(self, text: str) -> str:
        """Extract professional tagline/title"""
        # Look for title after name or in summary
        lines = text.strip().split('\n')
        if len(lines) > 1:
            second_line = lines[1].strip()
            if len(second_line) < 100 and not second_line.startswith('='):
                return second_line
        return "Professional"
    
    def _extract_summary(self, text: str) -> str:
        """Extract professional summary"""
        match = re.search(r'(?:SUMMARY|PROFILE|OBJECTIVE)[:\s]*\n+([^\n]+(?:\n(?!\n|[A-Z]{2,})[^\n]+)*)', text, re.IGNORECASE | re.MULTILINE)
        if match:
            return match.group(1).strip()
        return ""
    
    def _extract_programming_languages(self, text: str) -> str:
        """Extract programming languages"""
        # Look in SKILLS or TECHNICAL SKILLS section
        skills_section = self._get_section(text, r'(?:TECHNICAL\s+)?SKILLS?')
        if skills_section:
            # Look for languages line
            match = re.search(r'(?:Languages?|Programming)[:\s]*([^\n]+)', skills_section, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""
    
    def _extract_tools(self, text: str) -> str:
        """Extract tools and frameworks"""
        skills_section = self._get_section(text, r'(?:TECHNICAL\s+)?SKILLS?')
        if skills_section:
            match = re.search(r'(?:Tools?|Frameworks?|Technologies)[:\s]*([^\n]+)', skills_section, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""
    
    def _extract_technical_skills(self, text: str) -> str:
        """Extract all technical skills as comma-separated string"""
        skills_section = self._get_section(text, r'(?:TECHNICAL\s+)?SKILLS?')
        if skills_section:
            # Remove section header and clean up
            skills = re.sub(r'(?:TECHNICAL\s+)?SKILLS?[:\s]*\n+', '', skills_section, flags=re.IGNORECASE)
            skills = re.sub(r'\n+', ', ', skills)
            return skills.strip()
        return ""
    
    def _extract_experience(self, text: str) -> str:
        """Extract experience entries as LaTeX-formatted string"""
        exp_section = self._get_section(text, r'EXPERIENCE')
        if not exp_section:
            return ""
        
        # Parse individual experience entries
        entries = []
        # Split by job entries (look for patterns like "Title | Company (Duration)")
        job_pattern = r'([^\n]+?)\s*\|\s*([^\n]+?)\s*\(([^)]+)\)'
        bullets_pattern = r'^\s*[•\-\*]\s*(.+)$'
        
        lines = exp_section.split('\n')
        current_entry = None
        
        for line in lines:
            job_match = re.match(job_pattern, line)
            if job_match:
                if current_entry:
                    entries.append(current_entry)
                current_entry = {
                    'title': job_match.group(1).strip(),
                    'company': job_match.group(2).strip(),
                    'duration': job_match.group(3).strip(),
                    'bullets': []
                }
            elif current_entry:
                bullet_match = re.match(bullets_pattern, line)
                if bullet_match:
                    current_entry['bullets'].append(bullet_match.group(1).strip())
        
        if current_entry:
            entries.append(current_entry)
        
        # Format as LaTeX
        latex_entries = []
        for entry in entries:
            bullets_latex = '\n'.join([f"        \\resumeItem{{{bullet}}}" for bullet in entry['bullets']])
            latex_entry = f"""    \\resumeSubheading
      {{{entry['title']}}}{{{entry['duration']}}}
      {{{entry['company']}}}{{}}
      \\resumeItemListStart
{bullets_latex}
      \\resumeItemListEnd
"""
            latex_entries.append(latex_entry)
        
        return '\n'.join(latex_entries)
    
    def _extract_projects(self, text: str) -> str:
        """Extract project entries"""
        proj_section = self._get_section(text, r'PROJECTS?')
        if not proj_section:
            return ""
        
        # Similar to experience parsing
        entries = []
        lines = proj_section.split('\n')
        current_project = None
        
        for line in lines:
            if line.strip() and not line.startswith((' ', '\t', '•', '-', '*')):
                if current_project:
                    entries.append(current_project)
                current_project = {'name': line.strip(), 'bullets': []}
            elif current_project:
                bullet_match = re.match(r'^\s*[•\-\*]\s*(.+)$', line)
                if bullet_match:
                    current_project['bullets'].append(bullet_match.group(1).strip())
        
        if current_project:
            entries.append(current_project)
        
        # Format as LaTeX
        latex_entries = []
        for proj in entries:
            bullets_latex = '\n'.join([f"            \\resumeItem{{{bullet}}}" for bullet in proj['bullets']])
            latex_entry = f"""      \\resumeProjectHeading
          {{\\textbf{{{proj['name']}}}}}{{}}
          \\resumeItemListStart
{bullets_latex}
          \\resumeItemListEnd
"""
            latex_entries.append(latex_entry)
        
        return '\n'.join(latex_entries)
    
    def _extract_education(self, text: str) -> str:
        """Extract education entries"""
        edu_section = self._get_section(text, r'EDUCATION')
        if not edu_section:
            return ""
        
        # Parse education entries
        entries = []
        pattern = r'([^\n]+?)\s*\|\s*([^\n]+?)\s*\(([^)]+)\)'
        
        for match in re.finditer(pattern, edu_section):
            entries.append({
                'degree': match.group(1).strip(),
                'institution': match.group(2).strip(),
                'duration': match.group(3).strip()
            })
        
        # Format as LaTeX
        latex_entries = []
        for edu in entries:
            latex_entry = f"""    \\resumeSubheading
      {{{edu['degree']}}}{{{edu['duration']}}}
      {{{edu['institution']}}}{{}}
"""
            latex_entries.append(latex_entry)
        
        return '\n'.join(latex_entries)
    
    def _extract_certifications(self, text: str) -> List[str]:
        """Extract certifications"""
        cert_section = self._get_section(text, r'CERTIFICATIONS?')
        if not cert_section:
            return []
        
        certs = []
        for line in cert_section.split('\n'):
            match = re.match(r'^\s*[•\-\*]\s*(.+)$', line)
            if match:
                certs.append(match.group(1).strip())
        
        return certs
    
    def _get_section(self, text: str, section_name_pattern: str) -> Optional[str]:
        """Extract a section by name pattern"""
        # Match section header and content until next section or end
        pattern = rf'{section_name_pattern}[:\s]*\n+((?:(?!\n[A-Z]{{2,}}\n).)+)'
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return None


class LatexTemplateMapper:
    """
    Dumb Capability: Maps flat variables to LaTeX template placeholders.
    Logic for formatting and extraction is now in ResumeViewModelAgent.
    """
    
    def __init__(self, templates_dir: str):
        self.templates_dir = Path(templates_dir)
    
    def map_json_to_template(self, resume_json: Dict[str, Any], template_id: int) -> str:
        """
        Expects a FLAT dictionary from ResumeViewModelAgent.
        Directly replaces {{VARIABLE}} in the template.
        """
        # Load template
        template_path = self.templates_dir / f"{template_id}.tex"
        if not template_path.exists():
            raise FileNotFoundError(f"Template {template_id}.tex not found in {self.templates_dir}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        # Replace all variables
        filled_content = self._fill_variables(template_content, resume_json)
        
        return filled_content

    def _fill_variables(self, template: str, data: Dict[str, Any]) -> str:
        """Replace all {{VARIABLE}} placeholders with actual data"""
        result = template
        for key, value in data.items():
            placeholder = f"{{{{{key}}}}}"
            str_value = str(value) if value is not None else ""
            result = result.replace(placeholder, str_value)
        
        # Clean up any remaining unfilled variables (set to empty)
        result = re.sub(r'\{\{[A-Z_0-9]+\}\}', '', result)
        return result


class LatexCompiler:
    """
    Compiles LaTeX files to PDF using pdflatex.
    """
    
    def __init__(self):
        self._check_latex_installed()
    
    def _check_latex_installed(self):
        """Check if pdflatex is available"""
        try:
            subprocess.run(['pdflatex', '--version'], 
                         capture_output=True, 
                         check=True,
                         timeout=5)
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            print("[WARNING] pdflatex not found. LaTeX compilation will fail.")
            print("[WARNING] Install TeX Live: sudo apt-get install texlive-latex-base texlive-fonts-recommended")
    
    def compile_to_pdf(self, tex_content: str, output_path: str, support_dir: Optional[str] = None) -> bool:
        """
        Compile LaTeX content to PDF.
        
        Args:
            tex_content: LaTeX source code
            output_path: Path where PDF should be saved
            support_dir: Optional directory containing supporting files (.cls, .sty)
        
        Returns:
            True if compilation successful (PDF generated), False otherwise
        """
        # Create temporary directory for compilation
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            # Copy support files if provided
            if support_dir:
                support_path = Path(support_dir)
                if support_path.exists():
                    for ext in ['*.cls', '*.sty', '*.bib', '*.bst', '*.cfg', '*.jpg', '*.png', '*.pdf']:
                        for f in support_path.glob(ext):
                            shutil.copy(f, tmpdir_path)
            
            # Write .tex file
            tex_file = tmpdir_path / "resume.tex"
            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(tex_content)
            
            # Run pdflatex (twice for references)
            try:
                for i in range(2):
                    result = subprocess.run(
                        ['pdflatex', '-interaction=nonstopmode', 'resume.tex'],
                        cwd=tmpdir,
                        capture_output=True,
                        timeout=30
                    )
                    
                    # If lethal error (no PDF generated at all), return False
                    # Note: We check specifically for returncode later, but some non-zero codes still produce a PDF
                
                # Copy PDF to output location
                pdf_file = tmpdir_path / "resume.pdf"
                if pdf_file.exists():
                    os.makedirs(os.path.dirname(output_path), exist_ok=True)
                    shutil.copy(pdf_file, output_path)
                    return True
                else:
                    print(f"[ERROR] PDF not generated at {pdf_file}")
                    if 'result' in locals():
                        print(result.stdout.decode('utf-8', errors='ignore')[-500:])
                    return False
                    
            except subprocess.TimeoutExpired:
                print("[ERROR] pdflatex timed out")
                return False
            except Exception as e:
                print(f"[ERROR] Compilation failed: {e}")
                return False
