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
from dotenv import load_dotenv
from lego_framework.core.config import TEMPLATES_DIR, OUTPUT_BASE_DIR, OUTSPARK_MODEL
from lego_framework.core.registry import Registry
from lego_framework.core.context import Context
from lego_framework.agents import (
    IRCleanerAgent, JobMatchEvaluator, ResumeParserAgent,
    ResumeTailorAgent, JsonStructureGuardAgent, LatexMapperAgent,
    PdfCompilerAgent, ResumeViewModelAgent, HtmlMapperAgent, ProfileManagerAgent,
    DocumentIngestionAgent, WebSearchAgent, DeepResearchAgent,
    JsonToFileAgent, TextToPdfAgent, TextFileSaverAgent, LinkedInFormatterAgent, ProfileToResumeAgent,
    DateTimeAgent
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
from lego_framework.observability.langfuse_client import get_langfuse_client
from lego_framework.observability.trace_context import TraceContext, SpanContext
from lego_framework.observability.llm_wrapper import wrap_llm_provider
from lego_framework.lib.datetime_tool import DateTimeProvider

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
    registry.register_agent("DocumentExtractAgent", DocumentIngestionAgent)
    registry.register_agent("WebSearchAgent", WebSearchAgent)
    registry.register_agent("DeepResearchAgent", DeepResearchAgent)
    registry.register_agent("JsonToFileAgent", JsonToFileAgent)
    registry.register_agent("TextToPdfAgent", TextToPdfAgent)
    registry.register_agent("TextFileSaverAgent", TextFileSaverAgent)
    registry.register_agent("LinkedInFormatterAgent", LinkedInFormatterAgent)
    registry.register_agent("ProfileToResumeAgent", ProfileToResumeAgent)
    registry.register_agent("DateTimeAgent", DateTimeAgent)
    
    # Register capabilities using config paths
    registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
    registry.register_capability("pdf_reader", PyPDFReader)
    registry.register_capability("search_provider", DuckDuckGoSearchProvider)
    registry.register_capability("web_search", DuckDuckGoSearchProvider)
    registry.register_capability("datetime_provider", DateTimeProvider)
    registry.register_capability("latex_renderer", lambda: LatexTemplateMapper(str(TEMPLATES_DIR / "latex")))
    registry.register_capability("latex_compiler", LatexCompiler)
    registry.register_capability("html_renderer", lambda: HtmlTemplateMapper(str(TEMPLATES_DIR / "html")))
    
    # Initialize context
    ctx = Context(run_id=f"planner-{int(__import__('time').time())}", config={}, registry=registry)
    
    # Inject capability instances
    llm = OutsparkOpenAIStagingProvider()
    wrapped_llm = wrap_llm_provider(llm, model_name=OUTSPARK_MODEL)
    dt_provider = DateTimeProvider()
    
    ctx._capability_instances["llm_provider"] = wrapped_llm
    ctx._capability_instances["pdf_reader"] = PyPDFReader()
    ctx._capability_instances["search_provider"] = DuckDuckGoSearchProvider()
    ctx._capability_instances["web_search"] = DuckDuckGoSearchProvider()
    ctx._capability_instances["datetime_provider"] = dt_provider
    ctx._capability_instances["latex_renderer"] = LatexTemplateMapper(str(TEMPLATES_DIR / "latex"))
    ctx._capability_instances["latex_compiler"] = LatexCompiler()
    ctx._capability_instances["html_renderer"] = HtmlTemplateMapper(str(TEMPLATES_DIR / "html"))
    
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
        
        # Initialize router and planner with traced LLM and tools
        dt_provider = ctx.get_capability("datetime_provider")
        router = QueryRouter(llm_provider, AVAILABLE_AGENTS, datetime_provider=dt_provider)
        planner = Planner(llm_provider=llm_provider)
        
        # 1. Start session first to get session_id for executor
        session_manager = SessionManager("data/output/sessions")
        session_id = session_manager.start_session()
        
        # 2. Create root trace for the entire request
        with TraceContext(
            name="User Request",
            session_id=session_id,
            input={"request": user_request}
        ):
            # 3. Route the query
            print("[1/4] Routing query...")
            context_keys = ctx.get_state_keys()
            
            with SpanContext(name="Router", input={"request": user_request, "context_keys": context_keys}) as span:
                route_result = router.route(user_request, context_keys)
                span.set_output(route_result)
                
            route_type = route_result.get("type", "multi_step")
            direct_call_agent = route_result.get("agent")
            direct_inputs = route_result.get("inputs", {})
            chat_response = route_result.get("response")
            
            print(f"   Route Type: {route_type}")
            results = []
            if route_type == "response":
                print(f"\n[CHATBOT] {chat_response}\n")
                # Save chatbot response as an "output" for session records
                session_dir = os.path.join(session_manager.sessions_dir, session_id)
                os.makedirs(session_dir, exist_ok=True)
                with open(os.path.join(session_dir, "summary.txt"), "w") as f:
                    f.write(f"Direct Response:\n{chat_response}")
            else:
                if direct_call_agent:
                    print(f"   Direct Call: {direct_call_agent}")
                    if direct_inputs:
                        print(f"   Injected Inputs: {list(direct_inputs.keys())}")
                        for k, v in direct_inputs.items():
                            ctx.set_state(k, v)
                print()
                
                # 4. Generate Plan or handle direct call
                executor = PlanExecutor(ctx._registry, session_id=session_id, output_base_dir="data/output/sessions")
                
                if route_type == "direct_call" and direct_call_agent:
                    print("[2/4] Executing direct agent...")
                    plan = [{
                        "agent": direct_call_agent,
                        "reasoning": f"Directly execution requested by router: {route_result.get('reasoning')}",
                        "inputs": direct_inputs
                    }]
                    results = executor.execute_plan(plan, ctx)
                else:
                    # Use refined query if available
                    planning_query = route_result.get("refined_query", user_request)
                    if planning_query != user_request:
                        print(f"   [REFINED] Plan Input: {planning_query}")
                    
                    print("[2/4] Generating execution plan...")
                    with SpanContext(name="Planner", input={"request": planning_query}) as span:
                        plan = planner.generate_plan(planning_query)
                        span.set_output({"plan": plan})
                    
                    if not plan:
                        print("   [INFO] Planner returned no steps. Stopping.")
                    else:
                        print(f"   Plan has {len(plan)} steps\n")
                        for i, step in enumerate(plan, 1):
                            print(f"   Step {i}: {step.get('agent', 'unknown')}")
                            print(f"      Reasoning: {step.get('reasoning', 'N/A')}")
                        print()
                    
                    # 5. Execute plan
                    print("[3/4] Executing plan...")
                    results = executor.execute_plan(plan, ctx)
                
                # Update trace metadata
                get_langfuse_client().get_current_trace().update(
                    metadata={
                        "route_type": route_type,
                        "num_steps": len(plan) if 'plan' in locals() else 0,
                        "direct_call": direct_call_agent if route_type == "direct_call" else None,
                    }
                )
        
        print("   Execution complete\n")
        
        # Save session (session_id already created above)
        print("[4/4] Saving session...")
        
        # Prepare context snapshot
        context_keys_before = session_manager.capture_context_snapshot(ctx)
        context_keys_after = context_keys_before + [r.get("output_capabilities", []) for r in results]
        context_keys_after = [item for sublist in context_keys_after for item in (sublist if isinstance(sublist, list) else [sublist])]
        
        # Get final output by aggregating results from all steps
        final_output = {}
        all_pieces = []
        
        # Priority order for display content keys from each agent
        CONTENT_KEYS = ["report_content", "search_summary", "current_time", "text_content", "linkedin_post_text", "html_content", "view_model"]
        
        for record in results:
            output_data = record.get("output_data", {})
            found_piece = False
            for key in CONTENT_KEYS:
                if key in output_data and output_data[key]:
                    val = output_data[key]
                    if isinstance(val, dict):
                         # If it's a dict like view_model, maybe stringify or ignore? 
                         # For now, only strings for rendered_content
                         continue
                    all_pieces.append(str(val))
                    found_piece = True
                    break
            
            # Fallback to any large string if no primary key found
            if not found_piece:
                for val in output_data.values():
                    if isinstance(val, str) and len(val) > 100:
                        all_pieces.append(val)
                        break

        rendered_content = "\n\n---\n\n".join(all_pieces) if all_pieces else None
        
        # Capture the last result's artifacts for backward compatibility in some logic
        if results:
            last_result = results[-1]
            output_files = last_result.get("output_files", {})
            primary_file = (
                output_files.get("report_content") or 
                output_files.get("file_path") or 
                output_files.get("pdf_path") or
                last_result.get("output_ref")
            )
            
            final_output = {
                "capability": last_result.get("output_capabilities", [])[-1] if last_result.get("output_capabilities") else None,
                "output_ref": primary_file,
                "output_files": output_files,
                "rendered_text": rendered_content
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
        
        # Update trace metadata and output now that we have the result
        current_trace = get_langfuse_client().get_current_trace()
        if current_trace:
            current_trace.update(
                output=rendered_content or chat_response or "Action completed",
                metadata={
                    "route_type": route_type,
                    "num_steps": len(plan) if 'plan' in locals() else 0,
                    "direct_call": direct_call_agent if route_type == "direct_call" else None,
                    "session_id": session_id
                }
            )
        
        print("=" * 80)
        print("FINAL RESULT")
        print("=" * 80)
        
        # Add a final span for visibility in the trace tree
        with SpanContext(name="Final Response", input={"route": route_type}) as span:
            final_text = ""
            if rendered_content:
                final_text = rendered_content
            elif route_type == "response":
                final_text = chat_response
            else:
                final_text = "Action executed successfully. See artifact files for output."
            
            print(final_text)
            span.set_output(final_text)
            
        print("=" * 80 + "\n")

        print("EXECUTION SUMMARY")
        print("-" * 20)
        print(f"Session ID: {session_id}")
        print(f"Outcome: {len(results)} steps executed successfully")
        
        # Print output file locations
        if results:
            print(f"\n📁 Artifacts:")
            for i, result in enumerate(results, 1):
                out_files = result.get("output_files", {})
                if out_files:
                    print(f"  Step {i} ({result.get('agent_name')}):")
                    for key, path in out_files.items():
                        print(f"    - {key}: {path}")
            
            # Show primary output location
            if final_output.get("output_ref"):
                print(f"\n✨ Primary Output: {final_output['output_ref']}")
            print(f"📂 Sessions dir: data/output/sessions/{session_id}/outputs/")
        
        # Flush traces to Langfuse
        langfuse_client = get_langfuse_client()
        langfuse_client.flush()
        
        # CRITICAL: Clear trace context to prevent leakage
        langfuse_client.clear_trace_context()
        
        print("\n✅ Traces flushed to Langfuse")
        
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

