from typing import List, Dict, Any, Optional
from lego_framework.core.context import Context
from lego_framework.core.registry import Registry
from lego_framework.observability.langfuse_client import get_langfuse_client
from lego_framework.observability.trace_context import SpanContext
from pathlib import Path
import json
import os
import time

class PlanExecutor:
    def __init__(self, registry: Registry, session_id: Optional[str] = None, output_base_dir: str = "data/output/sessions"):
        self.registry = registry
        self.session_id = session_id
        self.output_base_dir = Path(output_base_dir)
        if session_id:
            self.session_output_dir = self.output_base_dir / session_id / "outputs"
            self.session_output_dir.mkdir(parents=True, exist_ok=True)
        else:
            self.session_output_dir = None

    def execute_plan(self, plan: List[Dict[str, Any]], context: Context) -> List[Dict[str, Any]]:
        """
        Executes the JSON plan sequentially and returns execution records.
        """
        print("\n[PLANNER] Executing Plan...")
        execution_records = []
        
        for step_idx, step in enumerate(plan):
            agent_name = step.get("agent")
            print(f"  Step {step_idx + 1}: Running {agent_name}...")
            
            record = {
                "agent_name": agent_name,
                "status": "pending",
                "duration_ms": 0,
                "input_capabilities": [],
                "output_capabilities": [],
                "output_ref": None
            }
            
            start_time = time.perf_counter()
            try:
                # 1. Resolve Agent Class
                agent_cls = self.registry.resolve_agent(agent_name)
                agent_instance = agent_cls()
                
                # 2. Prepare Input Payload
                input_schema = agent_instance.input_schema
                record["input_capabilities"] = list(input_schema.model_fields.keys())
                
                payload_data = {}
                for field_name, field_info in input_schema.model_fields.items():
                    if context.get_state(field_name) is not None:
                        payload_data[field_name] = context.get_state(field_name)
                
                step_inputs = step.get("inputs", {})
                for k, v in step_inputs.items():
                    # Handle Piping from context
                    if isinstance(v, str) and context.get_state(v) is not None:
                        print(f"    [PIPING] Mapping Input '{k}' <- Context['{v}']")
                        payload_data[k] = context.get_state(v)
                    elif k not in payload_data:
                        # SMART LOAD: If field expects dict/list but got path string to .json, load it
                        expected_type = input_schema.model_fields[k].annotation
                        if isinstance(v, str) and v.endswith(".json") and os.path.exists(v):
                            if "dict" in str(expected_type).lower() or "list" in str(expected_type).lower() or "any" in str(expected_type).lower():
                                print(f"    [SMART-LOAD] Loading JSON from: {v}")
                                try:
                                    with open(v, "r", encoding="utf-8") as f:
                                        payload_data[k] = json.load(f)
                                except Exception as e:
                                    print(f"    [ERROR] Failed to smart-load JSON {v}: {e}")
                                    payload_data[k] = v
                            else:
                                payload_data[k] = v
                        else:
                            payload_data[k] = v
                
                payload = input_schema(**payload_data)
                
                # 3. Execute Agent (auto-traced via @traceable_agent)
                output = agent_instance.run(context, payload)
                
                # 4. Store Outputs in Context
                output_dict = output.model_dump()
                record["output_capabilities"] = list(output_dict.keys())
                
                # 5. Save outputs to files (Point 5 - Explicit Artifact Detection)
                saved_files = {}
                if self.session_output_dir:
                    agent_short_name = agent_name.replace("Agent", "").lower()
                    step_num = f"step_{step_idx + 1:02d}"
                    
                    # ARTIFACT DETECTION: Move away from guessing
                    ARTIFACT_KEYS = [
                        "file_path", "pdf_path", "output_path", "latex_content", 
                        "html_content", "report_content", "search_summary", 
                        "text_content", "resume_json", "tailored_json", "view_model", "merged_json"
                    ]
                    
                    for key, value in output_dict.items():
                        is_artifact = key in ARTIFACT_KEYS
                        is_large_text = isinstance(value, str) and len(value) > 200
                        is_structured = isinstance(value, (dict, list)) and key not in ["status", "error"]
                        
                        if not (is_artifact or is_large_text or is_structured):
                            continue
                            
                        # Determine Extension
                        ext = ".txt"
                        if key in ["latex_content"]: ext = ".tex"
                        elif key in ["html_content"]: ext = ".html"
                        elif key in ["report_content"]: ext = ".md"
                        elif isinstance(value, (dict, list)): ext = ".json"
                        elif key in ["file_path", "pdf_path", "output_path"]:
                            saved_files[key] = str(value)
                            continue
                        
                        filename = f"{step_num}_{agent_short_name}_{key}{ext}"
                        file_path = self.session_output_dir / filename
                        
                        try:
                            if ext == ".json":
                                with open(file_path, "w", encoding="utf-8") as f:
                                    json.dump(value, f, indent=2, ensure_ascii=False)
                            else:
                                with open(file_path, "w", encoding="utf-8") as f:
                                    f.write(str(value))
                            
                            try:
                                saved_files[key] = str(file_path.relative_to(Path.cwd()))
                            except ValueError:
                                saved_files[key] = str(file_path.absolute())
                            
                            print(f"    -> Saved {key} to: {saved_files[key]}")
                        except Exception as save_err:
                            print(f"    [WARNING] Failed to save artifact {key}: {save_err}")
                
                # Set output_ref if file_path or pdf_path is produced
                record["output_ref"] = output_dict.get("file_path", output_dict.get("pdf_path", output_dict.get("output_path")))
                record["output_files"] = saved_files
                
                for key, value in output_dict.items():
                    context.set_state(key, value)
                    print(f"    -> Produced: {key}")
                
                record["output_data"] = output_dict
                record["status"] = "success"
                    
            except Exception as e:
                print(f"  FAILED at Step {step_idx + 1} ({agent_name}): {e}")
                record["status"] = "failed"
                record["error"] = str(e)
                record["duration_ms"] = int((time.perf_counter() - start_time) * 1000)
                execution_records.append(record)
                raise e
            
            record["duration_ms"] = int((time.perf_counter() - start_time) * 1000)
            execution_records.append(record)
        
        print("[PLANNER] Execution Complete.\n")
        return execution_records
