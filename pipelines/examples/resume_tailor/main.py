import sys
from lego_framework.core.registry import Registry
from lego_framework.pipeline.builder import build_pipeline
from pipelines.examples.resume_tailor.agents import DocumentParseAgent, JobAnalyzerAgent, ResumeTailorAgent
from pipelines.examples.resume_tailor.tools import MockPDFReader, MockLLM, MemoryDocumentStore
from pipelines.examples.resume_tailor.pipeline_def import get_hiring_pipeline_config

def main():
    print(">>> Initializing Lego AI Framework (V2)...")
    
    # 1. Setup Registry
    registry = Registry()
    
    # Register Agents
    registry.register_agent("document-parser-v1", DocumentParseAgent) # <--- NEW
    registry.register_agent("job_analyzer_v1", JobAnalyzerAgent)
    registry.register_agent("resume_tailor_v1", ResumeTailorAgent)
    
    # Register Capabilities
    registry.register_capability("pdf_reader", MockPDFReader)
    registry.register_capability("document_store", MemoryDocumentStore) # <--- NEW
    registry.register_capability("llm", MockLLM)
    
    print(">>> Registry populated.")
    
    # 2. Load Blueprint
    config = get_hiring_pipeline_config()
    print(f">>> Blueprint: {config.name}")
    
    # 3. Build Pipeline
    try:
        app = build_pipeline(config, registry)
        print(">>> Pipeline compiled successfully.")
    except Exception as e:
        print(f"ERROR: Build Failed: {e}")
        sys.exit(1)
        
    # 4. Run execution
    print(">>> Starting Execution...")
    
    initial_state = {
        "history": {},
        "latest_output": None,
        "shared_memory": {},
        "__meta__": {
            "run_id": "prod_run_v2_001",
            "config": {
                # Mapped inputs for DocumentParseAgent
                "input_file": "candidate_cv.pdf",
                "doc_type": "resume",
                "doc_source": "upload_api",
                
                # Mapped input for JobAnalyzer
                "job_description": "We need a Principal agent architect."
            }
        }
    }
    
    try:
        result = app.invoke(initial_state)
        
        print("\n>>> Execution Complete!")
        
        # Check Document Artifact
        doc_node = result["history"].get("parse_doc_node")
        if doc_node:
            print(f"[Document Artifact] ID: {doc_node.document_id}")
            print(f"[Document Artifact] Meta: {doc_node.metadata}")
            
        # Check Tailor Output
        tailor_node = result["history"].get("tailor_node")
        if tailor_node:
            print(f"\n[Final Output] {tailor_node.refined_resume}")
            
    except Exception as e:
        print(f"Runtime Error: {e}")

if __name__ == "__main__":
    main()
