import sys
import os
import uuid
from lego_ai.core.registry import Registry
from lego_ai.pipeline.builder import build_pipeline
from lego_ai.lib.agents import JsonToPdfAgent
from lego_ai.lib.capabilities import MockPdfRenderer, LocalFileDocumentStore
from lego_ai.pipeline.schema import PipelineConfig, PipelineNodeConfig

def main():
    print(">>> TEST: PDF Generation Block (Isolated)...")
    
    # 1. Setup Registry
    registry = Registry()
    
    # Register the single agent
    registry.register_agent("json-to-pdf-generator-v1", JsonToPdfAgent)
    
    # Configure Store to use 'results' folder
    class ConfiguredDocumentStore(LocalFileDocumentStore):
        def __init__(self):
            super().__init__(base_dir="results")

    # Register capabilities (Isolated Mock + Local File Store)
    registry.register_capability("pdf_renderer", MockPdfRenderer)
    registry.register_capability("document_store", ConfiguredDocumentStore)
    
    print(">>> Registry initialized.")
    
    # 2. Define Single-Node Pipeline
    config = PipelineConfig(
        name="isolated_pdf_test",
        entry_point="pdf_node",
        nodes=[
            PipelineNodeConfig(
                id="pdf_node",
                agent_id="json-to-pdf-generator-v1",
                # Direct Map: Pipeline Input -> Agent Input
                inputs_map={
                    "document_id": "context.document_id",
                    "content_json": "context.data",
                    "template_id": "context.template"
                },
                next_node=None
            )
        ]
    )
    
    # 3. Create Dummy Data (Production-like JSON)
    dummy_invoice_data = {
        "invoice_id": "INV-2026-001",
        "date": "2026-02-04",
        "customer": {
            "name": "Acme Corp",
            "address": "123 Tech Lane"
        },
        "items": [
            {"desc": "Lego AI Consultation", "amount": 5000},
            {"desc": "PDF Generation Service", "amount": 100}
        ],
        "total": 5100,
        "currency": "USD"
    }
    
    # 4. Invoke
    doc_id = str(uuid.uuid4())
    initial_state = {
        "history": {},
        "latest_output": None,
        "shared_memory": {},
        "__meta__": {
            "run_id": "test_run_001",
            "config": {
                "document_id": doc_id,
                "data": dummy_invoice_data,
                "template": "invoice_template_v1"
            }
        }
    }
    
    print(f">>> Invoking agent with Doc ID: {doc_id}")
    
    app = build_pipeline(config, registry)
    result = app.invoke(initial_state)
    
    # 5. Verify Output
    output = result["history"].get("pdf_node")
    if output:
        print("\n>>> Success! Agent Output:")
        print(output.model_dump_json(indent=2))
        print(f"\n>>> Verify file exists at: {output.pdf_path}")
        if os.path.exists(output.pdf_path):
             print("    [CHECK] File exists on disk.")
        else:
             print("    [FAIL] File not found.")
    else:
        print("\n>>> FAILED: No output from agent.")

if __name__ == "__main__":
    main()
