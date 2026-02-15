from typing import List, Dict, Any, Optional
from lego_framework.core.context import Context
from lego_framework.core.registry import Registry
from pathlib import Path
import json
import os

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
        import time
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
                    if isinstance(v, str) and context.get_state(v) is not None:
                        print(f"    [PIPING] Mapping Input '{k}' <- Context['{v}']")
                        payload_data[k] = context.get_state(v)
                    elif k not in payload_data: 
                        payload_data[k] = v
                
                payload = input_schema(**payload_data)
                
                # 3. Execute Agent
                output = agent_instance.run(context, payload)
                
                # 4. Store Outputs in Context
                output_dict = output.model_dump()
                record["output_capabilities"] = list(output_dict.keys())
                
                # 5. Save outputs to files with descriptive names
                saved_files = {}
                if self.session_output_dir:
                    # Create descriptive filename
                    agent_short_name = agent_name.replace("Agent", "").lower()
                    step_num = f"step_{step_idx + 1:02d}"
                    timestamp = int(time.time())
                    
                    # Save different output types
                    for key, value in output_dict.items():
                        if key in ["file_path", "pdf_path", "output_path"]:
                            # These are already file paths, just record them
                            saved_files[key] = str(value)
                        elif isinstance(value, str) and len(value) > 100:
                            # Large text content - save to file
                            if key in ["report_content", "search_summary", "text_content"]:
                                ext = ".md" if key == "report_content" else ".txt"
                                filename = f"{step_num}_{agent_short_name}_{key}{ext}"
                                file_path = self.session_output_dir / filename
                                
                                with open(file_path, "w", encoding="utf-8") as f:
                                    f.write(value)
                                saved_files[key] = str(file_path.relative_to(Path.cwd()))
                                print(f"    -> Saved {key} to: {saved_files[key]}")
                        elif isinstance(value, dict):
                            # JSON data - save to file
                            filename = f"{step_num}_{agent_short_name}_{key}.json"
                            file_path = self.session_output_dir / filename
                            
                            with open(file_path, "w", encoding="utf-8") as f:
                                json.dump(value, f, indent=2, ensure_ascii=False)
                            saved_files[key] = str(file_path.relative_to(Path.cwd()))
                            print(f"    -> Saved {key} to: {saved_files[key]}")
                
                # Set output_ref if file_path or pdf_path is produced
                record["output_ref"] = output_dict.get("file_path", output_dict.get("pdf_path", output_dict.get("output_path")))
                record["output_files"] = saved_files  # Add all saved file paths
                
                for key, value in output_dict.items():
                    context.set_state(key, value)
                    print(f"    -> Produced: {key}")
                
                record["output_data"] = output_dict
                record["status"] = "success"
                    
            except Exception as e:
                print(f"  FAILED at Step {step_idx + 1} ({agent_name}): {e}")
                record["status"] = "failed"
                record["error"] = str(e)
                execution_records.append(record)
                record["duration_ms"] = int((time.perf_counter() - start_time) * 1000)
                raise e
            
            record["duration_ms"] = int((time.perf_counter() - start_time) * 1000)
            execution_records.append(record)
        
        print("[PLANNER] Execution Complete.\n")
        return execution_records
