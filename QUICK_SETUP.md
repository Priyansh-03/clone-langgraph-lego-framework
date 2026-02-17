# Quick API Setup Guide

## ✅ What You Need

The system uses **OutsparkOpenAIStagingProvider** which requires:

1. **API Key**: `OUTSPARK_OPENAI_STAGING_API_KEY`
2. **Model** (optional): `OUTSPARK_MODEL` (defaults to `gpt-4o`)

## 📝 Add to .env File

Your `.env` file should contain:

```bash
OUTSPARK_OPENAI_STAGING_API_KEY=sk-your-actual-key-here
OUTSPARK_MODEL=gpt-4o
```

## 🤖 Model Options

You can use any of these models (set `OUTSPARK_MODEL`):

- **`gpt-4o`** - Latest, best quality (default, recommended)
- **`gpt-4o-mini`** - Faster, cheaper, still very good
- **`gpt-4-turbo`** - GPT-4 Turbo
- **`gpt-3.5-turbo`** - Cheapest option

## 🚀 Quick Test

After adding your API key, test it:

```bash
python3 run_with_planner.py "test query"
```

If it works, you're all set! If you get an API key error, double-check:
1. The key is correct
2. The key is in `.env` file
3. The `.env` file is in the project root directory

## 📌 Example .env File

```bash
# Outspark OpenAI Staging Configuration
OUTSPARK_OPENAI_STAGING_API_KEY=sk-proj-xxxxxxxxxxxxx
OUTSPARK_MODEL=gpt-4o
```

That's it! The model defaults to `gpt-4o` if you don't specify it.



