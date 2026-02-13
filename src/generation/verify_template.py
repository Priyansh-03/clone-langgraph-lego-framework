import os
import json
from jinja2 import Environment, FileSystemLoader

def latex_escape(text):
    if not isinstance(text, str):
        return text
    chars = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    return "".join(chars.get(c, c) for c in text)

def verify_template():
    # Setup Jinja2 environment
    template_dir = '/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation'
    template_file = 'raw_template.tex'
    output_file = '/home/priyanshsrivastava/Office/Programs/misc/find logic/src/generation/rendered_resume.tex'
    
    env = Environment(
        loader=FileSystemLoader(template_dir),
        block_start_string='<%',
        block_end_string='%>',
        variable_start_string='<<',
        variable_end_string='>>',
        comment_start_string='<#',
        comment_end_string='#>',
    )
    env.filters['e'] = latex_escape
    
    # Sample data following the standardized schema (Updated for Priyansh Srivastava)
    data = {
        "personal_info": {
            "name": "PRIYANSH SRIVASTAVA",
            "phone": "+91 8423989855",
            "email": "priyansh.sriv03@gmail.com",
            "linkedin": "https://linkedin.com/in/priyanshsrivastava",
            "linkedin_user": "priyanshsrivastava",
            "github": "https://github.com/priyanshsrivastava",
            "github_user": "priyanshsrivastava",
            "summary": "Aspiring AI Engineer skilled in backend development, NoSQL databases, generative AI-powered applications and android/ios app development . Experienced in Python, Vibe coding, and integrating LLMs into scalable projects. Strong in problem-solving and Data Structures & Algorithms, with a focus on building efficient, innovative solutions."
        },
        "education": [
            {
                "institution": "PSIT, Kanpur",
                "location": "Kanpur, India",
                "degree": "B.Tech in Computer Science & AI/ML",
                "period": "2021 -- 2025"
            }
        ],
        "experience": [
            {
                "company": "Splendid Infotech",
                "role": "AI Engineer Intern",
                "location": "India",
                "period": "May 2025 -- Nov. 2025",
                "bullets": [
                    "Engineered an automated Meta Ads campaign tool, improving efficiency and reducing manual effort.",
                    "Designed Power BI dashboards for sales, product, and workforce performance analytics.",
                    "Integrated AI-powered calling agent with VAPI, enabling speech recognition and real-time voice response automation."
                ]
            },
            {
                "company": "Bharat Intern",
                "role": "ML Intern",
                "location": "India",
                "period": "Sept. 2023 -- Oct. 2023",
                "bullets": [
                    "Developed and trained a machine learning model for house price prediction to enhance property valuation accuracy.",
                    "Built and optimized a wine quality prediction model for automated classification and faster assessment."
                ]
            }
        ],
        "projects": [
            {
                "name": "R.A.D.H.A.",
                "tech": "STT, AI Logic, TTS",
                "period": "Ongoing",
                "bullets": [
                    "Built a personal AI assistant with real-time human-like conversations using STT and AI logic.",
                    "Enhanced to perform tasks, control devices, and interact with the user's screen."
                ]
            },
            {
                "name": "Aural Odyssey",
                "tech": "Firebase Studio, TTS",
                "period": "2024",
                "bullets": [
                    "Developed a prototype AI-powered audiobook platform with chatbot-driven interactive storytelling.",
                    "Designed UI in Firebase Studio and integrated TTS for engaging, accessible narration."
                ]
            },
            {
                "name": "File Parser",
                "tech": "Python",
                "period": "2024",
                "bullets": [
                    "Created a Python parser for PDF and TXT files to speed up data extraction.",
                    "Open-sourced the tool, enabling easy integration into automation workflows."
                ]
            }
        ],
        "skills": {
            "languages": ["Python", "C", "Flutter", "Dart", "SQL"],
            "frameworks": ["Firebase", "Firestore", "Flutter"],
            "tools": ["Git", "Docker", "Google Colab", "Firebase Studio", "VAPI", "Power BI"],
            "libraries": ["LLMs", "Prompt Engineering", "Fine Tuning", "NumPy", "Pandas"]
        },
        "certifications": [
            {
                "name": "Microsoft AI Engineer Certification (AI-102)",
                "details": "",
                "period": "In progress, 2025"
            },
            {
                "name": "Object-Oriented Programming",
                "details": "| Infosys",
                "period": "2024"
            },
            {
                "name": "Python Programming Fundamentals",
                "details": "| Infosys",
                "period": "2023"
            }
        ]
    }
    
    try:
        template = env.get_template(template_file)
        rendered_content = template.render(data)
        
        with open(output_file, 'w') as f:
            f.write(rendered_content)
        
        print(f"Successfully rendered template to {output_file}")
        return True
    except Exception as e:
        print(f"Error rendering template: {e}")
        return False

if __name__ == "__main__":
    verify_template()
