#!/usr/bin/env python3
"""
Intelligent Planner Mode - Uses the Lego Framework planner to dynamically
determine and execute the best pipeline for a user request.

Usage:
    python run_with_planner.py "Parse my resume and generate a PDF"
    python run_with_planner.py "Tailor my resume for this job description"
"""

import sys
import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from lego_framework.core.registry import Registry
from lego_framework.core.context import Context
from lego_framework.agents import (
    IRCleanerAgent, JobMatchEvaluator, ResumeParserAgent,
    ResumeTailorAgent, JsonStructureGuardAgent, LatexMapperAgent,
    PdfCompilerAgent, ResumeViewModelAgent, HtmlMapperAgent, ProfileManagerAgent,
    DocumentIngestionAgent, WebSearchAgent, DeepResearchAgent
)
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.lib.pdf_reader import PyPDFReader
from lego_framework.lib.search_tools import DuckDuckGoSearchProvider
from lego_framework.lib.latex_capabilities import LatexTemplateMapper, LatexCompiler
from lego_framework.lib.html_capabilities import HtmlTemplateMapper
from lego_framework.lib.session_manager import SessionManager
from lego_framework.planner.planner import Planner, PlanningError
from lego_framework.planner.executor import PlanExecutor
from lego_framework.planner.router import QueryRouter

def setup_environment() -> Context:
    """Setup registry and context with all agents and capabilities."""
    load_dotenv()
    registry = Registry()
    
    # Register all agents
    registry.register_agent("IRCleanerAgent", IRCleanerAgent)
    registry.register_agent("ResumeParserAgent", ResumeParserAgent)
    registry.register_agent("JobMatchEvaluator", JobMatchEvaluator)
    registry.register_agent("ResumeTailorAgent", ResumeTailorAgent)
    registry.register_agent("JsonStructureGuardAgent", JsonStructureGuardAgent)
    registry.register_agent("LatexMapperAgent", LatexMapperAgent)
    registry.register_agent("PdfCompilerAgent", PdfCompilerAgent)
    registry.register_agent("ResumeViewModelAgent", ResumeViewModelAgent)
    registry.register_agent("HtmlMapperAgent", HtmlMapperAgent)
    registry.register_agent("ProfileManagerAgent", ProfileManagerAgent)
    registry.register_agent("DocumentIngestionAgent", DocumentIngestionAgent)
    registry.register_agent("WebSearchAgent", WebSearchAgent)
    registry.register_agent("DeepResearchAgent", DeepResearchAgent)
    
    # Register capabilities
    registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("search_provider", DuckDuckGoSearchProvider)
    registry.register_capability("web_search", DuckDuckGoSearchProvider)  # Alias for DeepResearchAgent
    registry.register_capability("latex_renderer", lambda: LatexTemplateMapper("templates/latex"))
    registry.register_capability("latex_compiler", LatexCompiler)
    registry.register_capability("html_renderer", lambda: HtmlTemplateMapper("templates/html"))
    
    # Initialize context
    ctx = Context(run_id=f"planner-{int(__import__('time').time())}", config={}, registry=registry)
    
    # Inject capability instances
    ctx._capability_instances["llm_provider"] = OutsparkOpenAIStagingProvider()
    ctx._capability_instances["pdf_reader"] = PyPDFReader()
    ctx._capability_instances["search_provider"] = DuckDuckGoSearchProvider()
    ctx._capability_instances["web_search"] = DuckDuckGoSearchProvider()  # Alias for DeepResearchAgent
    ctx._capability_instances["latex_renderer"] = LatexTemplateMapper("templates/latex")
    ctx._capability_instances["latex_compiler"] = LatexCompiler()
    ctx._capability_instances["html_renderer"] = HtmlTemplateMapper("templates/html")
    
    return ctx

def main():
    if len(sys.argv) < 2:
        print("Usage: python run_with_planner.py \"<user request>\"")
        print("\nExample:")
        print('  python run_with_planner.py "Parse my resume from data/input/resumes/John_Doe.pdf and generate a PDF"')
        sys.exit(1)
    
    user_request = " ".join(sys.argv[1:])
    
    print("=" * 80)
    print("LEGO FRAMEWORK - INTELLIGENT PLANNER MODE")
    print("=" * 80)
    print(f"User Request: {user_request}\n")
    
    try:
        # Setup
        ctx = setup_environment()
        
        # Get LLM provider and available agents for router
        llm_provider = ctx.get_capability("llm_provider")
        from lego_framework.planner.specs import AVAILABLE_AGENTS
        
        # Initialize router and planner
        router = QueryRouter(llm_provider, AVAILABLE_AGENTS)
        planner = Planner()
        
        # Start session first to get session_id for executor
        session_manager = SessionManager("data/output/sessions")
        session_id = session_manager.start_session()
        
        # Create executor with session_id for organized output
        executor = PlanExecutor(ctx._registry, session_id=session_id, output_base_dir="data/output/sessions")
        
        # Route the query
        print("[1/4] Routing query...")
        context_keys = ctx.get_state_keys()
        route_result = router.route(user_request, context_keys)
        route_type = route_result.get("type", "multi_step")
        direct_call_agent = route_result.get("agent")
        
        print(f"   Route Type: {route_type}")
        if direct_call_agent:
            print(f"   Direct Call: {direct_call_agent}")
        print()
        
        # Generate plan if needed
        if route_type == "multi_step":
            print("[2/4] Generating execution plan...")
            plan = planner.generate_plan(user_request)
            print(f"   Plan has {len(plan)} steps\n")
            for i, step in enumerate(plan, 1):
                print(f"   Step {i}: {step.get('agent', 'unknown')}")
                print(f"      Reasoning: {step.get('reasoning', 'N/A')}")
        else:
            # Direct call - create simple plan
            plan = [{
                "agent": direct_call_agent,
                "inputs": route_result.get("inputs", {}),
                "reasoning": route_result.get("reasoning", "Direct call based on router decision")
            }]
            print("[2/4] Using direct call (no planning needed)\n")
        
        # Execute plan
        print("[3/4] Executing plan...")
        results = executor.execute_plan(plan, ctx)
        print("   Execution complete\n")
        
        # Save session (session_id already created above)
        print("[4/4] Saving session...")
        
        # Prepare context snapshot
        context_keys_before = session_manager.capture_context_snapshot(ctx)
        context_keys_after = context_keys_before + [r.get("output_capabilities", []) for r in results]
        context_keys_after = [item for sublist in context_keys_after for item in (sublist if isinstance(sublist, list) else [sublist])]
        
        # Get final output from last result
        final_output = {}
        if results:
            last_result = results[-1]
            output_files = last_result.get("output_files", {})
            # Get the most relevant output file
            primary_file = (
                output_files.get("report_content") or 
                output_files.get("file_path") or 
                output_files.get("pdf_path") or
                last_result.get("output_ref")
            )
            
            final_output = {
                "capability": last_result.get("output_capabilities", [])[-1] if last_result.get("output_capabilities") else None,
                "output_ref": primary_file,
                "output_files": output_files,  # Include all output files
                "rendered_text": str(last_result.get("output_data", {}).get("report_content", ""))[:500] if "report_content" in str(last_result.get("output_data", {})) else None
            }
        
        # Log transaction
        msg_id = session_manager.log_transaction(
            user_query={
                "raw": user_request,
                "normalized": route_result.get("normalized_query", user_request),
                "detected_intent": route_result.get("detected_intent", "UNKNOWN")
            },
            routing={
                "llm_used": "OutsparkOpenAIStagingProvider",
                "planner_used": route_type == "multi_step",
                "reason": route_result.get("reasoning", "")
            },
            agents=results,
            context={
                "capabilities_before": context_keys_before,
                "capabilities_after": list(set(context_keys_after))
            },
            final_output=final_output
        )
        print(f"   Session saved: {session_id} (message: {msg_id})\n")
        
        print("=" * 80)
        print("EXECUTION COMPLETE")
        print("=" * 80)
        print(f"Session ID: {session_id}")
        print(f"Results: {len(results)} steps executed")
        
        # Print output file locations
        if results:
            print(f"\n📁 Output Files:")
            for i, result in enumerate(results, 1):
                output_files = result.get("output_files", {})
                if output_files:
                    print(f"  Step {i} ({result.get('agent_name')}):")
                    for key, path in output_files.items():
                        print(f"    - {key}: {path}")
                elif result.get("output_ref"):
                    print(f"  Step {i} ({result.get('agent_name')}):")
                    print(f"    - output: {result.get('output_ref')}")
            
            # Show primary output location
            if final_output.get("output_ref"):
                print(f"\n✨ Primary Output: {final_output['output_ref']}")
            print(f"\n📂 All outputs saved in: data/output/sessions/{session_id}/outputs/")
        
    except PlanningError as e:
        print(f"\n❌ Planning Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

