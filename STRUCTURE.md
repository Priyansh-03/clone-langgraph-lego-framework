# Project Structure

This document describes the organized, production-ready folder structure of the Resume Pipeline project.

## 📁 Directory Structure

```
lego resume/
│
├── lego_framework/          # Core Lego Framework Engine
│   ├── core/                # Core framework primitives
│   │   ├── base_agent.py   # Base agent class
│   │   ├── base_capability.py
│   │   ├── context.py      # Shared context
│   │   ├── registry.py     # Component registry
│   │   └── tool_api.py
│   ├── lib/                 # Capabilities (tools)
│   │   ├── llm_provider.py
│   │   ├── pdf_reader.py
│   │   ├── latex_capabilities.py
│   │   ├── html_capabilities.py
│   │   ├── search_tools.py
│   │   └── session_manager.py
│   ├── pipeline/            # Pipeline builder
│   ├── planner/             # Intelligent planning
│   └── production/          # Production agents
│       └── agents.py       # All production agents
│
├── pipelines/               # Application Pipelines
│   ├── resume/              # Resume generation pipeline
│   │   ├── main.py          # Direct pipeline execution
│   │   └── run.py           # Production pipeline runner
│   └── examples/             # Example pipelines
│       ├── resume_tailor/   # Resume tailoring example
│       ├── job_fit/         # Job fit analysis example
│       └── invoice_demo.py  # Invoice demo
│
├── data/                    # All Data (Input & Output)
│   ├── input/              # Input data
│   │   ├── profiles/       # User profile JSON files
│   │   ├── resumes/        # Input resume PDFs
│   │   └── jobs/           # Job description JSON files
│   ├── output/             # Output data
│   │   ├── results/        # Generated resumes, JSON, PDFs
│   │   └── sessions/      # Execution session logs
│   ├── schemas/            # JSON schemas
│   └── docs/               # Documentation files
│
├── templates/               # All Templates
│   ├── latex/              # LaTeX resume templates (.tex)
│   └── html/               # HTML resume templates
│
├── scripts/                 # Utility Scripts
│   ├── manage_profiles.py
│   ├── process_all_users.py
│   ├── generate_html_resume.py
│   └── ...
│
├── web/                     # Web Dashboard
│   ├── dashboard_server.py
│   ├── serve.py
│   ├── index.html
│   ├── gallery.html
│   └── start_dashboard.sh
│
├── tests/                   # Tests
│   ├── smoke_test.py
│   └── examples/           # Example pipeline tests
│
├── run_pipeline.py          # Universal pipeline runner
├── run_resume_pipeline.py   # Resume pipeline entry point
├── requirements.txt
└── README.md
```

## 🎯 Key Directories

### `lego_framework/` - Core Engine
The core Lego Framework engine. This is the reusable framework that can be used for any agentic AI application.

### `pipelines/` - Application Pipelines
Specific pipelines built on top of the framework:
- **resume/**: Main resume generation pipeline
- **examples/**: Example pipelines for learning and reference

### `data/` - All Data
Organized data directory:
- **input/**: All input data (profiles, resumes, jobs)
- **output/**: All generated outputs (results, sessions)
- **schemas/**: JSON schemas for validation

### `templates/` - Templates
All template files organized by type:
- **latex/**: LaTeX resume templates
- **html/**: HTML resume templates

### `scripts/` - Utility Scripts
Helper scripts for common tasks like profile management, batch processing, etc.

### `web/` - Web Dashboard
Web interface for interacting with the system.

## 🚀 Running Pipelines

### Resume Pipeline
```bash
# Run production pipeline
python run_resume_pipeline.py --batch

# Run for specific resume
python run_resume_pipeline.py --resume data/input/resumes/John_Doe.pdf --template 9

# Run with all templates
python run_resume_pipeline.py --resume data/input/resumes/John_Doe.pdf --all-templates
```

### Universal Pipeline Runner
```bash
# Run any pipeline by name
python run_pipeline.py resume
python run_pipeline.py job_fit
python run_pipeline.py resume_tailor
```

## 📝 Notes

- All input data should go in `data/input/`
- All output data goes to `data/output/`
- Templates are centralized in `templates/`
- The core framework is in `lego_framework/` and should not be modified for application-specific logic
- Application-specific code goes in `pipelines/`



