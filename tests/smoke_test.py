import os
import sys
from pathlib import Path

# Add project root to PYTHONPATH
sys.path.append(str(Path(__file__).parent.parent))

from lego_ai.core.registry import Registry
from lego_ai.production.resume_agents import (
    DocumentIngestionAgent,
    ResumeParserAgent,
    ResumeViewModelAgent,
    LatexMapperAgent,
    PdfCompilerAgent
)

def test_registry():
    print("Testing Registry Registration...")
    registry = Registry()
    
    agents = [
        ("DocumentIngestionAgent", DocumentIngestionAgent),
        ("ResumeParserAgent", ResumeParserAgent),
        ("ResumeViewModelAgent", ResumeViewModelAgent),
        ("LatexMapperAgent", LatexMapperAgent),
        ("PdfCompilerAgent", PdfCompilerAgent)
    ]
    
    for name, cls in agents:
        registry.register_agent(name, cls)
        print(f"  ✓ {name} registered.")
        assert registry.resolve_agent(name) == cls

    print("\nRegistry test PASSED!")

if __name__ == "__main__":
    try:
        test_registry()
    except Exception as e:
        print(f"\nRegistry test FAILED: {e}")
        sys.exit(1)
