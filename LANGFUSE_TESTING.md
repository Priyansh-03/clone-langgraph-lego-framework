# Langfuse Integration - Testing Guide

Complete step-by-step guide to test the Langfuse integration.

## Prerequisites

1. **Install Langfuse package:**
   ```bash
   pip install langfuse>=2.0.0
   ```

2. **Configure environment variables:**
   ```bash
   # Edit .env file
   LANGFUSE_ENABLED=true
   LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key
   LANGFUSE_SECRET_KEY=sk-lf-your-secret-key
   LANGFUSE_HOST=http://localhost:3000
   ```

3. **Ensure Langfuse is running:**
   - If self-hosted: Start your Langfuse instance
   - Access dashboard at `http://localhost:3000` (or your configured host)

---

## Test 1: Basic Trace Creation

### Terminal 1: Run the planner
```bash
cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"

python run_with_planner.py "Test query"
```

### Terminal 2 (or Browser Tab): View traces
```bash
# Open Langfuse dashboard
open http://localhost:3000
# Or manually navigate to: http://localhost:3000
```

### What to verify:
1. ✅ ONE root trace appears named "User Request"
2. ✅ Trace has session_id in metadata
3. ✅ Input shows your query
4. ✅ Trace status is "DEFAULT" (success)

---

## Test 2: Hierarchical Spans

### Terminal 1: Run multi-step plan
```bash
python run_with_planner.py "Parse my resume and generate a PDF"
```

### Langfuse Dashboard:
1. Go to **Traces** tab
2. Click on the latest trace
3. Expand the trace tree

### What to verify:
```
✅ Root Trace: "User Request"
   ├── ✅ Span: "ResumeParserAgent"
   │   ├── Input: {resume_path: "..."}
   │   ├── Metadata: {step_index: 1, reasoning: "..."}
   │   └── Output: {parsed_data: {...}}
   │
   ├── ✅ Span: "JsonStructureGuardAgent"
   │   └── Proper parent-child relationship
   │
   └── ✅ Span: "PdfCompilerAgent"
       └── All metadata present
```

### Check each span:
- ✅ Has input data
- ✅ Has output data
- ✅ Has duration_ms in metadata
- ✅ Has step_index and reasoning
- ✅ Proper nesting (not flat)

---

## Test 3: Error Handling

### Terminal 1: Trigger an error
```bash
# This should fail
python run_with_planner.py "Parse non-existent file"
```

### Langfuse Dashboard:
1. Find the failed trace
2. Click to expand

### What to verify:
- ✅ Trace is marked with ERROR level
- ✅ Error metadata shows error_type and error_message
- ✅ Failed span shows which step failed
- ✅ All spans are CLOSED (no orphaned spans)
- ✅ Duration is tracked even for failed spans

---

## Test 4: Token Tracking (if using LLM)

### Terminal 1: Run LLM-heavy request
```bash
# Enable debug mode first (optional)
# Edit lego_framework/lib/llm_provider.py to wrap provider with debug_mode=True

python run_with_planner.py "Analyze this resume"
```

### Langfuse Dashboard:
1. Find the trace
2. Look for **Generation** objects (LLM calls)

### What to verify:
- ✅ Generation objects appear under agent spans
- ✅ Model name is correct (e.g., "gpt-4")
- ✅ Prompt tokens shown (if provider returns them)
- ✅ Completion tokens shown (if provider returns them)
- ✅ Total tokens shown (if provider returns them)
- ✅ Latency is tracked
- ✅ **NO fake token counts** (if provider doesn't return usage, it should be missing)

---

## Test 5: Context Isolation

### Terminal 1: Run multiple requests sequentially
```bash
# Request 1
python run_with_planner.py "First request"

# Request 2
python run_with_planner.py "Second request"

# Request 3
python run_with_planner.py "Third request"
```

### Langfuse Dashboard:
1. View all traces
2. Click on each trace individually

### What to verify:
- ✅ THREE separate root traces (not one)
- ✅ No mixed spans between traces
- ✅ Each trace has unique session_id
- ✅ No context leakage between requests

---

## Test 6: Concurrent Requests (Advanced)

### Terminal 1: Run concurrent script
```bash
# Create test script
cat > test_concurrent.sh << 'EOF'
#!/bin/bash
python run_with_planner.py "Request 1" &
python run_with_planner.py "Request 2" &
python run_with_planner.py "Request 3" &
wait
EOF

chmod +x test_concurrent.sh
./test_concurrent.sh
```

### Langfuse Dashboard:
1. View all traces
2. Verify each trace

### What to verify:
- ✅ THREE separate traces
- ✅ No mixed spans
- ✅ Each trace has correct hierarchy
- ✅ No context corruption

---

## Test 7: Disable Tracing

### Terminal 1: Disable and run
```bash
export LANGFUSE_ENABLED=false
python run_with_planner.py "Test with tracing disabled"
```

### What to verify:
- ✅ Script runs normally
- ✅ No errors
- ✅ NO new traces in Langfuse
- ✅ Performance unchanged

---

## Test 8: Streaming Detection (if applicable)

### Terminal 1: Run streaming request
```bash
# If your LLM provider supports streaming
python run_with_planner.py "Stream test" --stream
```

### Check logs:
```bash
# Look for warning message
grep "Streaming LLM call detected" server.log
```

### What to verify:
- ✅ Warning logged about streaming
- ✅ Request completes successfully
- ✅ No crashes

---

## Quick Visual Checklist

Open Langfuse dashboard side-by-side with terminal:

### Layout:
```
┌─────────────────────┬─────────────────────┐
│   Terminal          │   Browser           │
│   (run commands)    │   (Langfuse UI)     │
│                     │                     │
│ $ python run...     │  Traces Tab         │
│                     │  ├── Trace 1        │
│ [output]            │  │   └── Spans      │
│                     │  └── Trace 2        │
└─────────────────────┴─────────────────────┘
```

### Steps:
1. **Left side**: Run command
2. **Right side**: Refresh Langfuse (or auto-refreshes)
3. **Click trace**: Verify structure
4. **Repeat**: For each test

---

## Troubleshooting

### No traces appearing?

```bash
# Check credentials
cat .env | grep LANGFUSE

# Check if Langfuse is running
curl http://localhost:3000

# Check logs
tail -f server.log | grep -i langfuse

# Enable debug logging
export LANGFUSE_DEBUG=true
python run_with_planner.py "Test"
```

### Traces are flat (no hierarchy)?

```bash
# Check for multiple root traces warning
tail -f server.log | grep "multiple root traces"

# Verify context propagation
grep "Started nested span" server.log
```

### Token counts missing?

```bash
# Enable debug mode in LLM wrapper
# Check logs for "No usage data found"
# This is NORMAL if provider doesn't return usage
```

---

## Success Criteria

✅ **All tests pass if:**
1. Traces appear in Langfuse UI
2. Proper hierarchy (not flat)
3. All spans close (no orphans)
4. Errors captured correctly
5. No context leakage
6. Token counts match provider (or absent if unavailable)
7. Metadata is clean and readable
8. Performance overhead < 5%

---

## Next Steps

After all tests pass:
1. Review traces in production
2. Set up alerts for errors
3. Monitor token usage
4. Analyze latency patterns
5. Optimize slow agents

---

## Quick Reference

```bash
# Run planner
python run_with_planner.py "Your query"

# View traces
open http://localhost:3000

# Check logs
tail -f server.log | grep -i langfuse

# Disable tracing
export LANGFUSE_ENABLED=false

# Enable debug
export LANGFUSE_DEBUG=true
```
