# 🚀 Runnable Commands

## Quick Start Commands

### 1. Start Web UI Dashboard
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
python3 web/serve.py
```
Then visit: **http://localhost:8000**

**Note:** If you get "Address already in use" error:
- The server is already running! Access it at http://localhost:8000
- To restart: `kill $(lsof -ti :8000)` then run `python3 web/serve.py` again
- Or use: `./START_WEB_SERVER.sh` (handles this automatically)

### 2. Run Resume Pipeline (Batch Mode)
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
python3 run_resume_pipeline.py --batch
```

### 3. Run Resume Pipeline (Single Resume)
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
python3 run_resume_pipeline.py --resume data/input/resumes/John_Doe.pdf --template 9
```

### 4. Run with Intelligent Planner
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
python3 run_with_planner.py "Parse my resume and generate a PDF"
```

### 5. Run Universal Pipeline Runner
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
python3 run_pipeline.py resume
```

## All Available Commands

### Resume Pipeline Commands
```bash
# Batch process all resumes
python3 run_resume_pipeline.py --batch

# Single resume with specific template
python3 run_resume_pipeline.py --resume <path> --template <id>

# Single resume with all templates
python3 run_resume_pipeline.py --resume <path> --all-templates
```

### Planner Mode Commands
```bash
# Simple request
python3 run_with_planner.py "your request here"

# Examples:
python3 run_with_planner.py "Parse my resume from data/input/resumes/John_Doe.pdf"
python3 run_with_planner.py "Tailor my resume for this job and generate PDF"
```

### Pipeline Runner Commands
```bash
# Resume pipeline
python3 run_pipeline.py resume

# Job fit analysis
python3 run_pipeline.py job_fit

# Resume tailor example
python3 run_pipeline.py resume_tailor
```

### Web Server Commands
```bash
# Start web dashboard
python3 web/serve.py

# Server runs on http://localhost:8000
# Press Ctrl+C to stop
```

### Utility Scripts
```bash
# Manage user profiles
python3 scripts/manage_profiles.py create
python3 scripts/manage_profiles.py update
python3 scripts/manage_profiles.py list

# Regenerate jobs for all users
python3 scripts/regenerate_jobs.py

# Register existing users
python3 scripts/register_existing_users.py
```

## Directory Structure Reference

```
lego resume/
├── web/serve.py              # Web UI server
├── run_resume_pipeline.py    # Resume pipeline entry point
├── run_with_planner.py       # Planner mode entry point
├── run_pipeline.py           # Universal pipeline runner
├── lego_framework/           # Core framework
├── pipelines/                 # Application pipelines
│   ├── resume/               # Resume pipeline
│   └── examples/             # Example pipelines
├── scripts/                  # Utility scripts
│   └── utils/                # Utility functions
├── data/                     # Data directories
│   ├── input/
│   │   ├── resumes/         # Input resumes (PDF)
│   │   ├── profiles/        # User profiles (JSON)
│   │   └── jobs/            # Job descriptions (JSON)
│   └── output/
│       └── results/          # Generated results
└── templates/                 # Resume templates
    ├── latex/               # LaTeX templates
    └── html/                # HTML templates
```

## Notes

- All commands should be run from the project root directory
- Make sure you have all dependencies installed: `pip install -r requirements.txt`
- The web server will create a log file: `server.log`
- Results are saved in `data/output/results/`

