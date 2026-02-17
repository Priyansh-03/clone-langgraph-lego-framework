# 🎯 Resume Pipeline using Lego Framework

> **AI-Powered Resume Generation & Job Matching Pipeline** - Automated resume parsing, profile management, job tailoring, and multi-template LaTeX/HTML resume generation with interactive dashboard

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Lego Framework](https://img.shields.io/badge/Framework-Lego-orange.svg)](https://github.com/Priyansh-03/Resume-pipeline-using-lego-framework)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Technology Stack](#-technology-stack)
- [Installation](#-installation)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🌟 Overview

**Resume Pipeline** is an intelligent, AI-driven system built on the **Lego Framework** that automates the entire resume generation workflow. From parsing raw resume PDFs to generating tailored, job-specific resumes in multiple formats (LaTeX PDF and HTML), this pipeline leverages LLMs and modular agent architecture to streamline professional document creation.

### What Makes This Project Unique?

- **🧩 Lego Framework Architecture**: Modular, composable agents and capabilities following clean separation of concerns
- **🤖 AI-Powered Parsing**: Intelligent resume extraction using LLMs (OpenAI/Gemini)
- **🎨 Multi-Template Support**: 10+ professional LaTeX templates + modern HTML templates
- **🎯 Job Matching & Tailoring**: Automatic resume customization based on job descriptions
- **📊 Interactive Dashboard**: Beautiful web UI for profile management and resume generation
- **🔄 End-to-End Pipeline**: From PDF upload to tailored resume generation

---

## ✨ Key Features

### 🔍 **Intelligent Resume Parsing**
- Upload PDF resumes and automatically extract structured data
- AI-powered parsing using LLM providers (OpenAI, Gemini)
- Converts unstructured text into comprehensive JSON profiles

### 👤 **Profile Management**
- CLI tool for creating and updating user profiles
- Web dashboard for visual profile management
- Support for multiple users with individual profiles

### 🎨 **Multi-Template Resume Generation**
- **LaTeX Templates**: 10+ professional templates (ATS-friendly, modern, academic)
- **HTML Templates**: Responsive, modern web-based resumes
- Automatic template repair and validation

### 🎯 **Job Matching & Tailoring**
- Fetch and store job descriptions
- AI-powered resume tailoring for specific job postings
- Automatic skill highlighting and experience prioritization
- Job fit scoring and recommendations

### 📊 **Interactive Dashboard**
- User-friendly web interface
- Real-time resume generation
- Profile editing and management
- Job matching visualization
- Gallery view of generated resumes

### 🔄 **Production Pipeline**
- Automated end-to-end processing
- Batch generation for multiple users
- Error handling and logging
- Template compilation with fallback strategies

---

## 🏗️ Architecture

This project is built using the **Lego Framework**, which follows a modular, agent-based architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                     Lego Framework Core                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Registry   │  │   Context    │  │   Agents     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────────┐    ┌──────────────┐
│ Capabilities │    │  Production      │    │   Web UI     │
│              │    │  Agents          │    │              │
│ • LLM        │    │ • Parser         │    │ • Dashboard  │
│ • PDF Reader │    │ • ViewModel      │    │ • Gallery    │
│ • LaTeX      │    │ • Mapper         │    │ • API Server │
│ • Compiler   │    │ • Compiler       │    │              │
└──────────────┘    └──────────────────┘    └──────────────┘
```

### Agent Pipeline Flow

```
PDF Resume → DocumentIngestionAgent → ResumeParserAgent → ResumeViewModelAgent
                                                                    │
                                                                    ▼
PDF Output ← PdfCompilerAgent ← LatexMapperAgent ← [Template Selection]
```

---

## 🛠️ Technology Stack

### Core Technologies
- **Python 3.8+**: Primary programming language
- **Lego Framework**: Custom agent-based architecture
- **LLMs**: OpenAI GPT-4, Google Gemini (via Outspark)

### Resume Generation
- **LaTeX**: Professional PDF generation
- **HTML/CSS**: Modern web-based resumes
- **PyPDF2**: PDF text extraction
- **Jinja2**: Template rendering

### Web Interface
- **HTTP Server**: Python built-in server
- **JavaScript**: Interactive dashboard
- **HTML/CSS**: Modern, responsive UI
- **Server-Sent Events (SSE)**: Real-time log streaming

### Data & Storage
- **JSON**: Profile and configuration storage
- **File System**: Organized directory structure
- **dotenv**: Environment configuration

### Development Tools
- **Git**: Version control
- **Docker**: Containerization support
- **Logging**: Comprehensive error tracking

---

## 📦 Installation

### Prerequisites

- Python 3.8 or higher
- LaTeX distribution (for PDF generation)
  - **Linux**: `sudo apt-get install texlive-full`
  - **macOS**: Install [MacTeX](https://www.tug.org/mactex/)
  - **Windows**: Install [MiKTeX](https://miktex.org/)
- Git

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/Priyansh-03/Resume-pipeline-using-lego-framework.git
   cd Resume-pipeline-using-lego-framework
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

   Required environment variables:
   ```env
   OPENAI_API_KEY=your_openai_api_key
   GEMINI_API_KEY=your_gemini_api_key  # Optional
   ```

4. **Verify LaTeX installation**
   ```bash
   pdflatex --version
   ```

---

## 🚀 Usage

### 1. Profile Management (CLI)

Create and manage user profiles using the command-line tool:

```bash
# Create a new profile
python3 manage_profiles.py create

# Update an existing profile
python3 manage_profiles.py update

# List all profiles
python3 manage_profiles.py list
```

### 2. Interactive Dashboard

Launch the web dashboard for visual profile management:

```bash
# Start the dashboard server
python3 serve.py

# Or use the startup script
./start_dashboard.sh
```

Then open your browser to: **http://localhost:8000**

**Dashboard Features:**
- 📤 Upload and parse resume PDFs
- ✏️ Edit user profiles
- 🎨 Generate resumes with multiple templates
- 🎯 Match jobs and tailor resumes
- 🖼️ View resume gallery

### 3. Direct Pipeline Execution

Generate resumes directly from the command line:

```bash
# Generate resume for a specific user and template
python3 main.py "input_resume/John_Doe.pdf" 9

# Generate all templates for a user
python3 main.py "input_resume/John_Doe.pdf" all
```

### 4. Production Pipeline

Run the full production pipeline with the Lego Framework:

```bash
# Set template(s) to generate (optional, defaults to all)
export RESUME_TEMPLATES="9,10"

# Run the pipeline
python3 "lego framework/run_production_pipeline.py"
```

### 5. Batch Processing

Process all users at once:

```bash
python3 process_all_users.py
```

### 6. HTML Resume Generation

Generate modern HTML resumes:

```bash
# Generate HTML resume for a user
python3 generate_html_resume.py John_Doe

# Batch generate HTML resumes
python3 batch_generate_html.py
```

### 7. Job Matching & Tailoring

```bash
# Tailor resume for specific job
python3 tailor_resume.py --user "John_Doe" --job "jobs/job1.json"
```

### 8. Local Tracing (No External Server)
 
 Track your agent runs locally without setting up Langfuse:
 
 ```bash
 # Enable local tracing
 export TRACING_BACKEND=local
 
 # Run any pipeline command
 python3 run_with_planner.py "Parse my resume"
 ```
 
 **View Traces:**
 Open `tools/trace_viewer.html` in your browser and load the generated `.jsonl` file from `data/traces/`.
 
 ---

## 📁 Project Structure

```
Resume-pipeline-using-lego-framework/
│
├── lego_ai/                      # Lego Framework core
│   ├── core/                     # Core framework (Registry, Context, Agents)
│   ├── lib/                      # Capabilities (LLM, PDF, LaTeX)
│   └── production/               # Production agents
│
├── src/                          # Source code
│   ├── generation/               # Resume generation logic
│   │   └── templates/            # LaTeX template files
│   └── utils/                    # Utility functions
│       ├── job_matcher.py        # Job matching logic
│       └── resume_tailor.py      # Resume tailoring
│
├── input_profile/                # User profile JSON files
├── input_resume/                 # User resume PDFs
├── jobs/                         # Job description files
├── results/                      # Generated resumes
│   ├── 01_parsed_json/          # Parsed resume data
│   ├── 03_latex_files/          # Generated LaTeX files
│   ├── 04_pdfs/                 # Generated PDF resumes
│   └── 05_html_resumes/         # Generated HTML resumes
│
├── final_resume_templates/       # LaTeX templates (10+ templates)
├── html_resume_templates/        # HTML templates
│
├── index.html                    # Main dashboard
├── gallery.html                  # Resume gallery view
├── serve.py                      # Web server
├── main.py                       # Direct pipeline entry point
├── manage_profiles.py            # CLI profile manager
├── process_all_users.py          # Batch processor
│
├── .env                          # Environment variables (not in repo)
├── .gitignore                    # Git ignore rules
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

---

## 🎨 Templates

### LaTeX Templates (10+)

1. **Template 9**: Modern ATS-friendly design
2. **Template 10**: Clean professional layout
3. **Template 1-8**: Various professional styles
4. More templates in `final_resume_templates/`

### HTML Templates

- **Modern Responsive**: Mobile-friendly design
- **ATS Optimized**: Clean, parseable structure
- **Interactive**: Dynamic skill charts and timelines

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# LLM Provider API Keys
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...

# Optional: Template Configuration
RESUME_TEMPLATES=9,10

# Optional: Server Configuration
SERVER_PORT=8000
```

### Profile Schema

User profiles follow this JSON structure:

```json
{
  "basics": { "fullName": "...", "email": "...", ... },
  "workExperience": [...],
  "education": [...],
  "skills": { "technicalSkills": [...], "softSkills": [...] },
  "projects": [...],
  "certifications": [...],
  "languages": [...],
  "hobbies": [...]
}
```

See `input_profile/user_profile.json` for the complete template.

---

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit your changes**: `git commit -m 'Add amazing feature'`
4. **Push to the branch**: `git push origin feature/amazing-feature`
5. **Open a Pull Request**

### Development Guidelines

- Follow PEP 8 style guide for Python code
- Add docstrings to all functions and classes
- Write unit tests for new features
- Update documentation as needed

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Lego Framework**: Custom agent-based architecture for modular AI systems
- **OpenAI**: GPT models for intelligent parsing
- **LaTeX Community**: Professional template designs
- **Open Source Community**: Various libraries and tools

---

## 📧 Contact

**Priyansh Srivastava**
- GitHub: [@Priyansh-03](https://github.com/Priyansh-03)
- Email: priyansh.sriv03@gmail.com
- LinkedIn: [linkedin.com/in/user](https://linkedin.com/in/user)

---

## 🚀 Future Roadmap

- [ ] Add more LaTeX templates
- [ ] Implement real-time collaboration
- [ ] Add support for more LLM providers
- [ ] Create Docker deployment
- [ ] Add automated testing suite
- [ ] Implement resume version control
- [ ] Add cover letter generation
- [ ] Create mobile app

---

<div align="center">

**⭐ Star this repository if you find it helpful!**

Made with ❤️ using the Lego Framework

</div>
