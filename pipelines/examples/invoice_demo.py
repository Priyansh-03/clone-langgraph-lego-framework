import sys
from lego_framework.core.registry import Registry
from lego_framework.pipeline.builder import build_pipeline
from lego_framework.pipeline.schema import PipelineConfig, PipelineNodeConfig
# REUSE: Importing the EXACT SAME class used in the Resume pipeline
from pipelines.examples.resume_tailor.agents import DocumentParseAgent
from pipelines.examples.resume_tailor.tools import MemoryDocumentStore

# --- New Context: Invoice Capability ---
class InvoicePDFReader:
    """A specialized reader for Invoices (Mock)."""
    @property
    def name(self) -> str: return "invoice_pdf_reader"
    def health_check(self) -> bool: return True
    
    def extract_text(self, file_path: str) -> str:
        return f"""
        [INVOICE PARSED: {file_path}]
        Vendor: AWS
        Amount: $500.00
        Date: 2023-10-01
        """

def main():
    print(">>> Demonstrating Agent REUSE (Invoice Context)...")
    
    registry = Registry()
    
    # 1. REGISTER THE SAME AGENT
    # We use the existing class, but we could give it a new string ID if we wanted,
    # or keep the same ID. Let's keep 'document-parser-v1'.
    registry.register_agent("document-parser-v1", DocumentParseAgent)
    
    # 2. SWAP THE CAPABILITY
    # The agent asks for "pdf_reader". 
    # In the Resume app, we gave it MockPDFReader (Resume).
    # Here, we give it InvoicePDFReader.
    # The agent DOES NOT KNOW.
    registry.register_capability("pdf_reader", InvoicePDFReader)
    registry.register_capability("document_store", MemoryDocumentStore)
    
    # 3. DEFINE NEW PIPELINE
    config = PipelineConfig(
        name="invoice_processing_v1",
        entry_point="parse_invoice",
        nodes=[
            PipelineNodeConfig(
                id="parse_invoice",
                agent_id="document-parser-v1",
                inputs_map={
                    "file_path": "context.invoice_file",
                    "document_type": "context.type",
                    "source": "context.source"
                },
                next_node=None # End of this demo flow
            )
        ]
    )
    
    try:
        app = build_pipeline(config, registry)
        
        # 4. RUN
        initial_state = {
            "history": {}, "latest_output": None, "shared_memory": {},
            "__meta__": {
                "run_id": "invoice_run_1",
                "config": {
                    "invoice_file": "aws_bill.pdf",
                    "type": "invoice",
                    "source": "email_bot"
                }
            }
        }
        
        result = app.invoke(initial_state)
        
        doc = result['history']['parse_invoice']
        print("\nSUCCESS! Reused Agent to parse Invoice:")
        print(f"ID: {doc.document_id}")
        print(f"Text Preview: {doc.text.strip()}")
        
    except Exception as e:
        print(f"FAIL: {e}")

if __name__ == "__main__":
    main()
