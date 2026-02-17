# Naming Conventions

This document outlines the naming conventions used throughout the project.

## 📁 Folder Naming

All folders follow **snake_case** (lowercase with underscores):

```
✅ Correct:
- lego_framework/
- pipelines/
- data/input/profiles/
- templates/latex/
- input_details/  (not "input details")

❌ Incorrect:
- lego-framework/  (hyphens)
- LegoFramework/  (PascalCase)
- input details/  (spaces)
```

## 📄 File Naming

All Python files follow **snake_case**:

```
✅ Correct:
- agents.py
- base_agent.py
- resume_parser.py
- run_production_pipeline.py

❌ Incorrect:
- Agents.py  (PascalCase)
- baseAgent.py  (camelCase)
- resume-parser.py  (hyphens)
```

## 🏗️ Class Naming

All classes follow **PascalCase**:

```
✅ Correct:
- ResumeParserAgent
- JobMatchEvaluator
- LatexTemplateMapper
- OutsparkOpenAIStagingProvider

❌ Incorrect:
- resume_parser_agent  (snake_case)
- resumeParserAgent  (camelCase)
```

## 🔧 Function/Variable Naming

All functions and variables follow **snake_case**:

```
✅ Correct:
- run_production_pipeline()
- get_capability()
- resume_json
- template_id

❌ Incorrect:
- runProductionPipeline()  (camelCase)
- getCapability()  (camelCase)
- ResumeJson  (PascalCase)
```

## 📦 Module/Package Naming

All modules and packages follow **snake_case**:

```
✅ Correct:
- lego_framework.agents
- lego_framework.core.registry
- pipelines.resume.run

❌ Incorrect:
- lego_framework.Agents
- lego_framework.core.Registry
```

## 🎯 Import Conventions

### Framework Imports
```python
from lego_framework.core.registry import Registry
from lego_framework.core.context import Context
from lego_framework.agents import ResumeParserAgent
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
```

### Pipeline Imports
```python
from pipelines.resume.run import run_production_pipeline
from pipelines.resume.main import run_resume_pipeline
```

## 📂 Directory Structure

```
lego_framework/          # Core framework (snake_case)
├── core/               # Core primitives
├── lib/                # Capabilities
├── pipeline/           # Pipeline builder
├── planner/            # Intelligent planner
└── agents.py           # All agents

pipelines/              # Application pipelines
├── resume/             # Main resume pipeline
└── examples/           # Example pipelines

data/                   # All data
├── input/              # Input data
│   ├── profiles/      # User profiles
│   ├── resumes/       # Resume PDFs
│   └── jobs/          # Job descriptions
└── output/             # Output data
    ├── results/       # Generated files
    └── sessions/      # Session logs

templates/              # Templates
├── latex/             # LaTeX templates
└── html/              # HTML templates
```

## ✅ Verification

All imports should work with these conventions:

```python
# Framework
from lego_framework.agents import ResumeParserAgent
from lego_framework.core.registry import Registry

# Pipelines
from pipelines.resume.run import run_production_pipeline

# Capabilities
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
```

## 🚫 Common Mistakes to Avoid

1. **Spaces in folder names**: Use `input_details` not `input details`
2. **Mixed case folders**: Use `lego_framework` not `LegoFramework`
3. **Hyphens in names**: Use `resume_parser` not `resume-parser`
4. **Inconsistent imports**: Always use `lego_framework.agents` not `lego_framework.production.agents`



