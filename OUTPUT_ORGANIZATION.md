# Output Organization - Planner Agents

## ✅ Improved Structure

Output files are now organized by session for easy access:

```
data/output/sessions/
├── {session_id}/
│   ├── {session_id}.json          # Session metadata
│   └── outputs/                    # All agent outputs
│       ├── step_01_deepresearch_report_content.md
│       ├── step_01_deepresearch_report_content.json
│       ├── step_02_websearch_search_summary.txt
│       └── ...
```

## 📋 File Naming Convention

Files are named descriptively:
- Format: `step_{number}_{agent_name}_{output_key}.{ext}`
- Example: `step_01_deepresearch_report_content.md`
- Example: `step_02_websearch_search_summary.txt`

## 🔍 Finding Your Outputs

### Method 1: Check Session JSON
Each session JSON file now includes:
- `output_files`: Dictionary of all saved file paths per agent
- `final_output.output_files`: All output files from the last step
- `final_output.output_ref`: Primary output file path

### Method 2: Session Folder
All outputs for a session are in:
```
data/output/sessions/{session_id}/outputs/
```

### Method 3: Command Output
After execution, the command prints:
```
📁 Output Files:
  Step 1 (DeepResearchAgent):
    - report_content: data/output/sessions/{session_id}/outputs/step_01_deepresearch_report_content.md

✨ Primary Output: data/output/sessions/{session_id}/outputs/step_01_deepresearch_report_content.md

📂 All outputs saved in: data/output/sessions/{session_id}/outputs/
```

## 📝 What Gets Saved

1. **Text Content** (`.md` or `.txt`):
   - `report_content` → `.md` files
   - `search_summary` → `.txt` files
   - `text_content` → `.txt` files

2. **JSON Data** (`.json`):
   - Any dictionary outputs
   - Structured data from agents

3. **File Paths**:
   - Existing file paths (PDFs, etc.) are recorded
   - Not duplicated, just referenced

## 🎯 Benefits

- ✅ **Organized**: All outputs in one session folder
- ✅ **Descriptive Names**: Easy to identify what each file contains
- ✅ **Tracked**: File paths in session JSON
- ✅ **Easy Access**: No more hunting through subfolders
- ✅ **Session-based**: All related outputs grouped together

## 📊 Session JSON Structure

```json
{
  "session_id": "abc123",
  "agents": [
    {
      "agent_name": "DeepResearchAgent",
      "output_files": {
        "report_content": "data/output/sessions/abc123/outputs/step_01_deepresearch_report_content.md"
      },
      "output_data": {...}
    }
  ],
  "final_output": {
    "output_ref": "data/output/sessions/abc123/outputs/step_01_deepresearch_report_content.md",
    "output_files": {
      "report_content": "data/output/sessions/abc123/outputs/step_01_deepresearch_report_content.md"
    }
  }
}
```



