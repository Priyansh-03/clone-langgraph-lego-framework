# Langfuse Integration - Usage Guide

Complete guide for using Langfuse observability in the Lego Framework.

## Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Copy `.env.example` to `.env` and configure your Langfuse credentials:

```bash
cp .env.example .env
```

Edit `.env`:
```env
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key
LANGFUSE_SECRET_KEY=sk-lf-your-secret-key
LANGFUSE_HOST=http://localhost:3000
```

### 3. Run with Tracing

```bash
python run_with_planner.py "Parse my resume and generate a PDF"
```

All traces will automatically appear in your Langfuse dashboard at `http://localhost:3000`.

---

## Trace Hierarchy

The system creates a hierarchical trace structure:

```
Root Trace: "User Request"
├── Metadata: {route_type, num_steps, session_id}
├── Input: {request, plan}
│
├── Agent Span: ResumeParserAgent
│   ├── Input: {resume_path}
│   ├── Metadata: {step_index, reasoning, agent_class}
│   ├── LLM Generation: "Parse resume content"
│   │   ├── Model: gpt-4
│   │   ├── Prompt tokens: 1500
│   │   ├── Completion tokens: 800
│   │   ├── Latency: 2.3s
│   │   └── Cost: $0.05
│   └── Output: {parsed_data}
│
├── Agent Span: JsonStructureGuardAgent
│   ├── Input: {parsed_data}
│   ├── LLM Generation: "Validate structure"
│   └── Output: {validated_data}
│
└── Agent Span: PdfCompilerAgent
    ├── Input: {validated_data, template}
    ├── Tool Span: "LaTeX Compilation"
    │   ├── Input: {tex_file}
    │   ├── Duration: 500ms
    │   └── Output: {pdf_path}
    └── Output: {pdf_path}
```

---

## Manual Instrumentation

### Tracing Custom Agents

Use the `@trace_agent` decorator:

```python
from lego_framework.observability.decorators import trace_agent

class MyCustomAgent(AgentContract):
    @trace_agent
    def run(self, context, payload):
        # Your agent logic
        return output
```

### Tracing Tool Calls

Use the `@trace_tool` decorator:

```python
from lego_framework.observability.decorators import trace_tool

@trace_tool("PDF Extraction")
def extract_pdf(file_path: str) -> str:
    # Tool implementation
    return text
```

Or use the context manager:

```python
from lego_framework.observability.tool_tracker import ToolTracker

tracker = ToolTracker("PDF Extraction")
tracker.start(input={"file_path": "/path/to/file.pdf"})
try:
    result = extract_pdf(file_path)
    tracker.end(output=result)
except Exception as e:
    tracker.error(e)
    raise
```

### Tracing LLM Calls

Wrap your LLM provider:

```python
from lego_framework.observability.llm_wrapper import wrap_llm_provider

# Wrap the provider
llm = OutsparkOpenAIStagingProvider()
traced_llm = wrap_llm_provider(llm, model_name="gpt-4")

# Use as normal - all calls are automatically tracked
response = traced_llm.generate(prompt="Hello")
```

Or use the decorator:

```python
from lego_framework.observability.decorators import trace_llm

@trace_llm(model_name="gpt-4")
def call_llm(prompt: str) -> str:
    # LLM call logic
    return response
```

---

## Advanced Usage

### Creating Custom Traces

```python
from lego_framework.observability.trace_context import TraceContext

with TraceContext(
    name="Custom Workflow",
    session_id="session-123",
    metadata={"workflow_type": "custom"},
    input={"data": "input"}
) as trace:
    # Your workflow logic
    pass
```

### Creating Custom Spans

```python
from lego_framework.observability.trace_context import SpanContext

with SpanContext(
    name="Custom Operation",
    input={"param": "value"},
    metadata={"operation_type": "processing"}
) as span_ctx:
    result = do_work()
    span_ctx.set_output(result)
```

### Nested Spans

```python
with SpanContext("Parent Operation") as parent:
    # Parent work
    
    with SpanContext("Child Operation", parent_span=parent.span) as child:
        # Child work
        pass
```

---

## Disabling Tracing

To disable tracing without removing code:

```bash
export LANGFUSE_ENABLED=false
```

Or in `.env`:
```env
LANGFUSE_ENABLED=false
```

---

## Viewing Traces

1. Open your Langfuse dashboard: `http://localhost:3000`
2. Navigate to "Traces"
3. Find your trace by session ID or timestamp
4. Click to view the hierarchical structure
5. Inspect:
   - Agent inputs/outputs
   - LLM prompts/completions
   - Token usage and costs
   - Execution times
   - Errors and exceptions

---

## Best Practices

1. **Always flush traces** at the end of your application:
   ```python
   from lego_framework.observability.langfuse_client import get_langfuse_client
   
   client = get_langfuse_client()
   client.flush()
   ```

2. **Use descriptive names** for traces and spans:
   - Good: `"Resume Parser Agent"`
   - Bad: `"Agent 1"`

3. **Add meaningful metadata**:
   ```python
   metadata={
       "user_id": "user-123",
       "workflow_version": "v2.0",
       "environment": "production"
   }
   ```

4. **Capture errors properly**:
   - Context managers automatically capture exceptions
   - Spans are marked with ERROR level
   - Error details are included in metadata

5. **Monitor performance overhead**:
   - Tracing adds < 5% overhead
   - Flush is async and non-blocking
   - Disable in performance-critical sections if needed

---

## Troubleshooting

### Traces not appearing in Langfuse

1. Check credentials in `.env`
2. Verify Langfuse host is accessible
3. Ensure `LANGFUSE_ENABLED=true`
4. Check logs for errors
5. Verify `flush()` is called

### Missing parent-child relationships

1. Ensure trace is created before spans
2. Use context managers properly
3. Don't create spans outside trace context
4. Check for async context issues

### High memory usage

1. Flush traces more frequently
2. Reduce metadata size
3. Disable tracing for high-volume operations
4. Use sampling for production

---

## Examples

See `tests/observability/` for comprehensive examples of:
- Unit testing with mocked Langfuse client
- Integration testing with real traces
- Error handling scenarios
- Custom instrumentation patterns
