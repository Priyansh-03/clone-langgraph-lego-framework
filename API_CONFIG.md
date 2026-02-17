# API Key and Model Configuration

## 🔑 Required Environment Variables

The system uses `OutsparkOpenAIStagingProvider` by default. You need to set these in your `.env` file:

### For OutsparkOpenAIStagingProvider (Default)
```bash
OUTSPARK_OPENAI_STAGING_API_KEY=your_api_key_here
OUTSPARK_MODEL=gpt-4o
```

**Default Model:** `gpt-4o` (if not specified)

### Alternative: Use Standard OpenAI Provider

If you want to use standard OpenAI instead, you can modify the code to use `OpenAILLMProvider`:

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

**Default Model:** `gpt-4o-mini` (if not specified)

## 📝 Creating/Updating .env File

1. Create a `.env` file in the project root:
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"
touch .env
```

2. Add your configuration:
```bash
# For OutsparkOpenAIStagingProvider (default)
OUTSPARK_OPENAI_STAGING_API_KEY=sk-...
OUTSPARK_MODEL=gpt-4o

# OR for standard OpenAI
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o-mini
```

## 🤖 Available Models

### OpenAI Models (for OPENAI_MODEL or OUTSPARK_MODEL):
- `gpt-4o` - Latest GPT-4 model (recommended)
- `gpt-4o-mini` - Faster, cheaper GPT-4 variant
- `gpt-4-turbo` - GPT-4 Turbo
- `gpt-3.5-turbo` - GPT-3.5 Turbo (cheapest)

### Recommended Settings:
```bash
# Best quality
OUTSPARK_MODEL=gpt-4o

# Balanced (good quality, lower cost)
OUTSPARK_MODEL=gpt-4o-mini

# Budget option
OUTSPARK_MODEL=gpt-3.5-turbo
```

## ✅ Verify Configuration

Test your configuration:
```bash
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()
print('API Key:', 'SET' if os.getenv('OUTSPARK_OPENAI_STAGING_API_KEY') else 'NOT SET')
print('Model:', os.getenv('OUTSPARK_MODEL', 'gpt-4o (default)')
"
```

## 🔍 Which Provider is Used?

The system uses `OutsparkOpenAIStagingProvider` by default in:
- `run_with_planner.py`
- `pipelines/resume/run.py`
- Most pipeline scripts

This provider looks for:
- `OUTSPARK_OPENAI_STAGING_API_KEY` (required)
- `OUTSPARK_MODEL` (optional, defaults to "gpt-4o")

## 📌 Quick Setup

```bash
# 1. Create .env file
echo "OUTSPARK_OPENAI_STAGING_API_KEY=your_key_here" > .env
echo "OUTSPARK_MODEL=gpt-4o" >> .env

# 2. Test it
python3 run_with_planner.py "test query"
```



