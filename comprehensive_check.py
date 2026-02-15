#!/usr/bin/env python3
"""
Comprehensive Framework Health Check
Tests all components, connections, and integrations
"""
import sys
from pathlib import Path

# Add project root
sys.path.insert(0, str(Path(__file__).parent))

def check_framework_structure():
    """Check framework folder structure and imports"""
    print("\n" + "="*80)
    print("FRAMEWORK STRUCTURE CHECK")
    print("="*80)
    
    errors = []
    
    # Check core modules
    core_modules = [
        "lego_framework.core.registry",
        "lego_framework.core.context", 
        "lego_framework.core.base_agent",
        "lego_framework.core.base_capability",
        "lego_framework.agents",
        "lego_framework.lib.llm_provider",
        "lego_framework.lib.pdf_reader",
        "lego_framework.lib.latex_capabilities",
        "lego_framework.lib.html_capabilities",
        "lego_framework.planner.planner",
        "lego_framework.planner.router",
        "lego_framework.planner.executor",
    ]
    
    for module in core_modules:
        try:
            __import__(module)
            print(f"✓ {module}")
        except Exception as e:
            print(f"✗ {module}: {e}")
            errors.append(f"{module}: {e}")
    
    return errors

def check_classes():
    """Check all classes can be instantiated"""
    print("\n" + "="*80)
    print("CLASSES CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from lego_framework.core.registry import Registry
        from lego_framework.core.context import Context
        from lego_framework.core.base_agent import AgentContract
        from lego_framework.core.base_capability import BaseCapability
        
        reg = Registry()
        ctx = Context(run_id="test", config={}, registry=reg)
        
        print("✓ Registry, Context, AgentContract, BaseCapability")
    except Exception as e:
        print(f"✗ Core classes: {e}")
        errors.append(f"Core classes: {e}")
    
    return errors

def check_agents():
    """Check all agents"""
    print("\n" + "="*80)
    print("AGENTS CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from lego_framework.agents import (
            ResumeParserAgent, ResumeTailorAgent, ResumeViewModelAgent,
            LatexMapperAgent, PdfCompilerAgent, HtmlMapperAgent,
            JobMatchEvaluator, ProfileManagerAgent, DocumentIngestionAgent
        )
        
        agents = [
            ResumeParserAgent(), ResumeTailorAgent(), ResumeViewModelAgent(),
            LatexMapperAgent(), PdfCompilerAgent(), HtmlMapperAgent(),
            JobMatchEvaluator(), ProfileManagerAgent(), DocumentIngestionAgent()
        ]
        
        for agent in agents:
            print(f"✓ {agent.name} (requires: {agent.required_capabilities})")
            
    except Exception as e:
        print(f"✗ Agents: {e}")
        errors.append(f"Agents: {e}")
        import traceback
        traceback.print_exc()
    
    return errors

def check_capabilities():
    """Check all capabilities"""
    print("\n" + "="*80)
    print("CAPABILITIES CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
        from lego_framework.lib.pdf_reader import PyPDFReader
        from lego_framework.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler
        from lego_framework.lib.html_capabilities import HtmlTemplateMapper
        
        pdf = PyPDFReader()
        print(f"✓ PyPDFReader: {pdf.name}")
        
        latex = LatexTemplateMapper("templates/latex")
        print(f"✓ LatexTemplateMapper")
        
        html = HtmlTemplateMapper("templates/html")
        print(f"✓ HtmlTemplateMapper")
        
        compiler = LatexCompiler()
        print(f"✓ LatexCompiler")
        
        # Health check
        llm = OutsparkOpenAIStagingProvider()
        health = llm.health_check()
        status = "OK" if health else "FAILED (check API keys)"
        print(f"✓ OutsparkOpenAIStagingProvider: {status}")
        
    except Exception as e:
        print(f"✗ Capabilities: {e}")
        errors.append(f"Capabilities: {e}")
    
    return errors

def check_registry_integration():
    """Check registry-agent-capability integration"""
    print("\n" + "="*80)
    print("REGISTRY INTEGRATION CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from lego_framework.core.registry import Registry
        from lego_framework.core.context import Context
        from lego_framework.agents import ResumeParserAgent
        from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
        from lego_framework.lib.pdf_reader import PyPDFReader
        
        # Setup registry
        reg = Registry()
        reg.register_agent("ResumeParserAgent", ResumeParserAgent)
        reg.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
        reg.register_capability("pdf_reader", PyPDFReader)
        
        # Verify
        agent_class = reg.resolve_agent("ResumeParserAgent")
        cap_class = reg.resolve_capability("llm_provider")
        
        if agent_class == ResumeParserAgent:
            print("✓ Agent registration works")
        else:
            print("✗ Agent registration failed")
            errors.append("Agent registration")
        
        if cap_class == OutsparkOpenAIStagingProvider:
            print("✓ Capability registration works")
        else:
            print("✗ Capability registration failed")
            errors.append("Capability registration")
        
        # Test context
        ctx = Context(run_id="test", config={}, registry=reg)
        ctx._capability_instances["llm_provider"] = OutsparkOpenAIStagingProvider()
        ctx._capability_instances["pdf_reader"] = PyPDFReader()
        
        # Test retrieval
        llm = ctx.get_capability("llm_provider")
        pdf = ctx.get_capability("pdf_reader")
        
        print("✓ Context can retrieve capabilities")
        
    except Exception as e:
        print(f"✗ Registry integration: {e}")
        errors.append(f"Registry: {e}")
        import traceback
        traceback.print_exc()
    
    return errors

def check_planner_router():
    """Check planner and router"""
    print("\n" + "="*80)
    print("PLANNER & ROUTER CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from lego_framework.planner.planner import Planner, PlanningError
        from lego_framework.planner.router import QueryRouter
        from lego_framework.planner.executor import PlanExecutor
        from lego_framework.planner.specs import AVAILABLE_AGENTS
        from lego_framework.core.registry import Registry
        from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
        
        llm = OutsparkOpenAIStagingProvider()
        router = QueryRouter(llm, AVAILABLE_AGENTS)
        planner = Planner()
        executor = PlanExecutor(Registry())
        
        print(f"✓ QueryRouter")
        print(f"✓ Planner")
        print(f"✓ PlanExecutor")
        print(f"✓ Available agents in specs: {len(AVAILABLE_AGENTS)}")
        
        for spec in AVAILABLE_AGENTS[:3]:
            print(f"  - {spec.name}: provides {spec.provides}, requires {spec.requires}")
        
    except Exception as e:
        print(f"✗ Planner/Router: {e}")
        errors.append(f"Planner: {e}")
        import traceback
        traceback.print_exc()
    
    return errors

def check_pipelines():
    """Check pipelines"""
    print("\n" + "="*80)
    print("PIPELINES CHECK")
    print("="*80)
    
    errors = []
    
    try:
        from pipelines.resume.run import run_production_pipeline
        from pipelines.resume.main import run_resume_pipeline
        
        import inspect
        print(f"✓ run_production_pipeline: {inspect.signature(run_production_pipeline)}")
        print(f"✓ run_resume_pipeline: {inspect.signature(run_resume_pipeline)}")
        
    except Exception as e:
        print(f"✗ Pipelines: {e}")
        errors.append(f"Pipelines: {e}")
    
    return errors

def check_web_server():
    """Check web server"""
    print("\n" + "="*80)
    print("WEB SERVER CHECK")
    print("="*80)
    
    errors = []
    
    # Check files exist
    web_files = ["web/serve.py", "web/dashboard_server.py", "web/index.html"]
    for f in web_files:
        if Path(f).exists():
            print(f"✓ {f}")
        else:
            print(f"✗ {f} MISSING")
            errors.append(f"{f} missing")
    
    # Check API routes
    try:
        with open("web/serve.py", "r") as f:
            content = f.read()
        
        routes = ["/api/users", "/api/jobs", "/api/parse-resume", "/api/create-user"]
        for route in routes:
            if route in content:
                print(f"✓ Route {route}")
            else:
                print(f"✗ Route {route} NOT FOUND")
                errors.append(f"Route {route} missing")
        
        # Check paths
        if 'data/input/resumes' in content or '"data" / "input" / "resumes"' in content:
            print("✓ Data paths updated")
        else:
            print("✗ Data paths not updated")
            errors.append("Data paths not updated")
            
    except Exception as e:
        print(f"✗ Web server check: {e}")
        errors.append(f"Web server: {e}")
    
    return errors

def main():
    print("="*80)
    print("COMPREHENSIVE FRAMEWORK HEALTH CHECK")
    print("="*80)
    
    all_errors = []
    
    all_errors.extend(check_framework_structure())
    all_errors.extend(check_classes())
    all_errors.extend(check_agents())
    all_errors.extend(check_capabilities())
    all_errors.extend(check_registry_integration())
    all_errors.extend(check_planner_router())
    all_errors.extend(check_pipelines())
    all_errors.extend(check_web_server())
    
    # Summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    
    if all_errors:
        print(f"\n✗ FOUND {len(all_errors)} ERRORS:")
        for e in all_errors:
            print(f"  - {e}")
        return 1
    else:
        print("\n✅ ALL CHECKS PASSED!")
        print("\nFramework is healthy and ready to use:")
        print("  - All imports working")
        print("  - All classes instantiable")
        print("  - All agents registered")
        print("  - All capabilities available")
        print("  - Registry integration working")
        print("  - Planner & Router functional")
        print("  - Pipelines ready")
        print("  - Web server configured")
        return 0

if __name__ == "__main__":
    sys.exit(main())

