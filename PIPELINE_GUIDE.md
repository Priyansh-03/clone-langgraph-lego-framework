# Pipeline Execution Guide

This document explains how to run the different pipelines in the system.

## 🎯 Main Resume Pipeline (Fixed Pipeline)

The **main resume pipeline** is located in `pipelines/resume/` and includes:
- Resume parsing from PDFs
- Profile management
- Job matching and tailoring
- LaTeX/HTML resume generation
- Web dashboard integration
- User management

### Running Without Planner (Direct Mode)

```bash
# Batch processing (processes all resumes)
python run_resume_pipeline.py --batch

# Single resume with specific template
python run_resume_pipeline.py --resume data/input/resumes/John_Doe.pdf --template 9

# Single resume with all templates
python run_resume_pipeline.py --resume data/input/resumes/John_Doe.pdf --all-templates

# Or use the universal runner
python run_pipeline.py resume
```

### Running With Planner (Intelligent Mode)

The planner mode uses AI to dynamically determine the best execution plan:

```bash
# Simple request - planner will figure out the steps
python run_with_planner.py "Parse my resume from data/input/resumes/John_Doe.pdf and generate a PDF"

# Complex request
python run_with_planner.py "Tailor my resume for this job and generate both LaTeX and HTML versions"
```

## 📋 Pipeline Structure

### Core Framework (`lego_framework/`)
- **Purpose**: Reusable framework components
- **Contains**: 
  - Core primitives (Registry, Context, Agents, Capabilities)
  - Generic agents (ResumeParserAgent, ResumeTailorAgent, etc.)
  - Planner and executor
  - Capabilities (LLM, PDF, LaTeX, HTML, Search)
- **Note**: These are building blocks, not a complete pipeline

### Main Resume Pipeline (`pipelines/resume/`)
- **Purpose**: Complete resume generation pipeline with web UI
- **Contains**:
  - `main.py`: Direct pipeline execution
  - `run.py`: Production pipeline runner
  - `tailor_resume.py`: Resume tailoring utilities
- **Features**:
  - User profile management
  - Batch processing
  - Template generation
  - Web dashboard integration

### Example Pipelines (`pipelines/examples/`)
- **Purpose**: Example implementations for learning
- **Contains**:
  - `job_fit/`: Job fit analysis example
  - `resume_tailor/`: Resume tailoring example
  - `invoice_demo.py`: Invoice processing demo

## 🔧 Key Differences

### Without Planner (Direct Mode)
- **File**: `pipelines/resume/run.py`
- **Usage**: Predefined execution flow
- **Best for**: Production, batch processing, known workflows
- **Entry point**: `run_resume_pipeline.py` or `run_pipeline.py resume`

### With Planner (Intelligent Mode)
- **File**: `run_with_planner.py`
- **Usage**: AI-determined execution plan
- **Best for**: Ad-hoc requests, complex multi-step tasks
- **Entry point**: `run_with_planner.py "<request>"`

## 📁 Data Organization

All data is organized in the `data/` directory:

```
data/
├── input/
│   ├── profiles/     # User profile JSON files
│   ├── resumes/      # Input resume PDFs
│   └── jobs/         # Job description JSON files
├── output/
│   ├── results/      # Generated resumes, JSON, PDFs
│   └── sessions/     # Execution session logs
└── schemas/          # JSON schemas
```

## 🚀 Quick Start

1. **Setup environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Run main pipeline**:
   ```bash
   python run_resume_pipeline.py --batch
   ```

3. **Run with planner**:
   ```bash
   python run_with_planner.py "Parse resume and generate PDF"
   ```

4. **Start web dashboard**:
   ```bash
   cd web
   python serve.py
   ```

## ✅ Verification

To verify everything works:

```bash
# Test imports
python3 -c "from lego_framework.core.registry import Registry; print('✓ Framework OK')"
python3 -c "from pipelines.resume.run import run_production_pipeline; print('✓ Resume pipeline OK')"
python3 -c "from run_with_planner import setup_environment; print('✓ Planner OK')"
```

## 📝 Notes

- The **main resume pipeline** in `pipelines/resume/` is the fixed, production pipeline
- Agents in `lego_framework/production/agents.py` are reusable components
- The planner uses these agents dynamically based on user requests
- All resume-specific pipeline logic is in `pipelines/resume/`, not in `lego_framework/`



