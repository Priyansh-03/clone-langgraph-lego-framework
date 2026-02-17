# Langfuse Integration - Quick Reference

## Installation

```bash
pip install langfuse>=2.0.0
```

## Configuration

```bash
# .env file
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-your-key
LANGFUSE_SECRET_KEY=sk-lf-your-secret
LANGFUSE_HOST=http://localhost:3000
```

## Usage

### Automatic Tracing (Already Integrated)

```bash
python run_with_planner.py "Your request here"
```

All agent executions are automatically traced!

### Manual Instrumentation

**Trace Custom Agents:**
```python
from lego_framework.observability.decorators import trace_agent

@trace_agent
def run(self, context, payload):
    return output
```

**Trace Tools:**
```python
from lego_framework.observability.decorators import trace_tool

@trace_tool("Tool Name")
def my_tool(param):
    return result
```

**Wrap LLM Provider:**
```python
from lego_framework.observability.llm_wrapper import wrap_llm_provider

llm = wrap_llm_provider(your_llm_provider, model_name="gpt-4")
```

## Viewing Traces

1. Open Langfuse dashboard: `http://localhost:3000`
2. Navigate to "Traces"
3. View hierarchical structure with:
   - Agent inputs/outputs
   - Execution times
   - Token usage
   - Errors

## Disable Tracing

```bash
export LANGFUSE_ENABLED=false
```

## Full Documentation

See [LANGFUSE_USAGE.md](file:///home/priyanshsrivastava/Office/Programs/Agentic%20ai/langraph/lego%20resume/LANGFUSE_USAGE.md) for complete guide.
