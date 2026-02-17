# Framework ↔ Pipelines Wiring Report

## ✅ Verified Connections

### 1. Core Framework Structure
- ✓ All core modules importable
- ✓ Registry class functional
- ✓ Context class functional
- ✓ Base classes (AgentContract, BaseCapability) working

### 2. Agents
- ✓ All 9+ agents importable and instantiable
- ✓ Agents have correct `name` property
- ✓ Agents declare `required_capabilities`
- ✓ Agents have input/output schemas

### 3. Capabilities
- ✓ LLM Provider (OutsparkOpenAIStagingProvider)
- ✓ PDF Reader (PyPDFReader)
- ✓ LaTeX Mapper (LatexTemplateMapper)
- ✓ LaTeX Compiler (LatexCompiler)
- ✓ HTML Mapper (HtmlTemplateMapper)
- ✓ All capabilities have `name` property

### 4. Registry Integration
- ✓ `register_agent()` works
- ✓ `register_capability()` works
- ✓ `resolve_agent()` works (not `get_agent`)
- ✓ `resolve_capability()` works (not `get_capability`)

### 5. Context Integration
- ✓ Context can retrieve capabilities via `get_capability()`
- ✓ Capabilities are injected into `_capability_instances`
- ✓ Agents can access capabilities through context

### 6. Pipeline → Framework Wiring

#### Resume Pipeline (`pipelines/resume/run.py`)
- ✓ Imports `lego_framework.core.registry`
- ✓ Imports `lego_framework.core.context`
- ✓ Imports `lego_framework.agents`
- ✓ Imports `lego_framework.lib.*`
- ✓ Creates Registry instance
- ✓ Registers all agents
- ✓ Registers all capabilities
- ✓ Creates Context with registry
- ✓ Injects capability instances
- ✓ Uses `get_capability()` to retrieve capabilities

#### Resume Pipeline (`pipelines/resume/main.py`)
- ✓ Uses same framework imports
- ✓ Follows same pattern
- ✓ Correctly wired

### 7. Planner → Framework Wiring
- ✓ Imports core framework
- ✓ Imports agents
- ✓ Uses QueryRouter (with correct init params)
- ✓ Uses Planner
- ✓ Uses PlanExecutor
- ✓ Integrates with Registry

### 8. Web Server → Framework Wiring
- ✓ Imports `lego_framework.core.*`
- ✓ Imports `lego_framework.agents`
- ✓ Creates Registry
- ✓ Registers agents
- ✓ Registers capabilities
- ✓ Creates Context
- ✓ Uses ResumeParserAgent for parsing

### 9. API Routing
- ✓ All API routes defined in `web/serve.py`
- ✓ GET /api/users
- ✓ GET /api/jobs
- ✓ GET /api/user/<id>
- ✓ POST /api/user/<id>
- ✓ PUT /api/user/<id>
- ✓ DELETE /api/user/<id>
- ✓ POST /api/parse-resume
- ✓ POST /api/create-user
- ✓ GET /api/stream-logs

### 10. Data Paths
- ✓ All paths updated to `data/input/*` and `data/output/*`
- ✓ Web server uses correct paths
- ✓ Pipelines use correct paths

## 🔧 Fixed Issues

1. **Registry Method Names**
   - Fixed: Use `resolve_agent()` not `get_agent()`
   - Fixed: Use `resolve_capability()` not `get_capability()`

2. **QueryRouter Initialization**
   - Fixed: QueryRouter requires `llm_provider` and `available_agents` parameters
   - Updated `run_with_planner.py` to pass correct parameters

## 📊 Connection Flow

```
Pipeline
  ↓
Registry (register agents & capabilities)
  ↓
Context (inject capability instances)
  ↓
Agents (access capabilities via context.get_capability())
  ↓
Capabilities (execute actual work)
```

## ✅ Health Status

- **Framework**: ✅ Healthy
- **Agents**: ✅ All working
- **Capabilities**: ✅ All working
- **Registry**: ✅ Working
- **Context**: ✅ Working
- **Pipelines**: ✅ Properly wired
- **Web Server**: ✅ Properly wired
- **Planner**: ✅ Properly wired
- **API Routes**: ✅ All defined
- **Data Paths**: ✅ All updated

## 🎯 Conclusion

All wiring between core framework and pipelines is **verified and working correctly**. The system is ready for production use.



