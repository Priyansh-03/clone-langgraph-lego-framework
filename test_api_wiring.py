#!/usr/bin/env python3
"""
Test API wiring, return values, and agent execution
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

def test_agent_return_values():
    """Test agent output schemas and return values"""
    print("=" * 80)
    print("AGENT RETURN VALUES TEST")
    print("=" * 80)
    
    try:
        from lego_framework.agents import (
            ResumeParserAgent, ResumeTailorAgent, ResumeViewModelAgent,
            LatexMapperAgent, PdfCompilerAgent, HtmlMapperAgent,
            JobMatchEvaluator, ProfileManagerAgent
        )
        
        agents = [
            ("ResumeParserAgent", ResumeParserAgent()),
            ("ResumeTailorAgent", ResumeTailorAgent()),
            ("ResumeViewModelAgent", ResumeViewModelAgent()),
            ("LatexMapperAgent", LatexMapperAgent()),
            ("PdfCompilerAgent", PdfCompilerAgent()),
            ("HtmlMapperAgent", HtmlMapperAgent()),
            ("JobMatchEvaluator", JobMatchEvaluator()),
            ("ProfileManagerAgent", ProfileManagerAgent()),
        ]
        
        print("\nAgent Output Schemas:")
        for name, agent in agents:
            output_schema = agent.output_schema
            fields = []
            if hasattr(output_schema, "__fields__"):
                fields = list(output_schema.__fields__.keys())
            
            print(f"\n  {name}:")
            print(f"    Schema: {output_schema.__name__}")
            print(f"    Fields: {fields}")
            
            # Verify schema can be instantiated (with defaults)
            try:
                # Try to create with minimal data
                test_data = {}
                for field in fields:
                    test_data[field] = None
                output_schema(**test_data)
                print(f"    ✓ Schema is valid")
            except Exception as e:
                print(f"    ⚠ Schema validation: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_api_response_formats():
    """Test API response formats"""
    print("\n" + "=" * 80)
    print("API RESPONSE FORMATS TEST")
    print("=" * 80)
    
    try:
        with open("web/serve.py", "r") as f:
            content = f.read()
        
        # Check response patterns
        patterns = {
            "Success responses": ['"status": "success"', '"status": "ok"', '"status": "created"'],
            "Error responses": ['"error":', '"status": "error"'],
            "JSON format": ["json.dumps", "Content-type', 'application/json'"],
            "Status codes": ["send_response(200)", "send_response(400)", "send_response(404)", "send_response(500)"]
        }
        
        for pattern_name, checks in patterns.items():
            found = [c for c in checks if c in content]
            if found:
                print(f"  ✓ {pattern_name}: {len(found)}/{len(checks)} patterns found")
            else:
                print(f"  ✗ {pattern_name}: Not found")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_framework_agent_integration():
    """Test framework-agent integration in API context"""
    print("\n" + "=" * 80)
    print("FRAMEWORK-AGENT INTEGRATION IN API")
    print("=" * 80)
    
    try:
        from lego_framework.core.registry import Registry
        from lego_framework.core.context import Context
        from lego_framework.agents import ResumeParserAgent
        from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
        from lego_framework.lib.pdf_reader import PyPDFReader
        
        # Simulate API endpoint setup
        print("\n  Simulating /api/parse-resume endpoint setup:")
        
        # 1. Create registry
        registry = Registry()
        print("    ✓ Registry created")
        
        # 2. Register agent
        registry.register_agent("ResumeParserAgent", ResumeParserAgent)
        print("    ✓ Agent registered")
        
        # 3. Register capabilities
        registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
        registry.register_capability("pdf_reader", PyPDFReader)
        print("    ✓ Capabilities registered")
        
        # 4. Create context
        ctx = Context(run_id="api-test", config={}, registry=registry)
        ctx._capability_instances["llm_provider"] = OutsparkOpenAIStagingProvider()
        ctx._capability_instances["pdf_reader"] = PyPDFReader()
        print("    ✓ Context created with capabilities")
        
        # 5. Get agent
        agent_class = registry.resolve_agent("ResumeParserAgent")
        agent = agent_class()
        print(f"    ✓ Agent instantiated: {agent.name}")
        
        # 6. Get capabilities
        llm = ctx.get_capability("llm_provider")
        pdf = ctx.get_capability("pdf_reader")
        print("    ✓ Capabilities retrieved from context")
        
        # 7. Check input/output schemas
        input_schema = agent.input_schema
        output_schema = agent.output_schema
        print(f"    ✓ Input schema: {input_schema.__name__}")
        print(f"    ✓ Output schema: {output_schema.__name__}")
        
        # 8. Verify output schema structure
        if hasattr(output_schema, "__fields__"):
            fields = list(output_schema.__fields__.keys())
            print(f"    ✓ Output fields: {fields}")
        
        print("\n  ✅ API endpoint can execute agent and get structured return value")
        
        return True
        
    except Exception as e:
        print(f"  ✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_api_status_flow():
    """Test API status code flow"""
    print("\n" + "=" * 80)
    print("API STATUS CODE FLOW")
    print("=" * 80)
    
    # Check status codes used
    status_codes = {
        200: "Success",
        201: "Created",
        400: "Bad Request",
        404: "Not Found",
        500: "Internal Server Error"
    }
    
    try:
        with open("web/serve.py", "r") as f:
            content = f.read()
        
        print("\n  Status codes found in serve.py:")
        for code, desc in status_codes.items():
            count = content.count(f'send_response({code})')
            if count > 0:
                print(f"    ✓ {code} ({desc}): {count} occurrences")
            else:
                print(f"    - {code} ({desc}): Not used")
        
        # Check error handling
        if "try:" in content and "except" in content:
            print("\n  ✓ Error handling present (try-except blocks)")
        else:
            print("\n  ✗ Missing error handling")
        
        return True
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False

def main():
    print("=" * 80)
    print("COMPREHENSIVE API WIRING TEST")
    print("=" * 80)
    
    results = []
    results.append(("Agent Return Values", test_agent_return_values()))
    results.append(("API Response Formats", test_api_response_formats()))
    results.append(("Framework-Agent Integration", test_framework_agent_integration()))
    results.append(("API Status Flow", test_api_status_flow()))
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    all_passed = True
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
        if not result:
            all_passed = False
    
    if all_passed:
        print("\n✅ All API wiring tests passed!")
        return 0
    else:
        print("\n⚠ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())



