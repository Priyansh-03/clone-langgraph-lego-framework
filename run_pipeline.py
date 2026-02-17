#!/usr/bin/env python3
"""
Universal pipeline runner - Run any pipeline by name.

Usage:
    python run_pipeline.py resume [options]
    python run_pipeline.py job_fit [options]
    python run_pipeline.py resume_tailor [options]
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_pipeline.py <pipeline_name> [options]")
        print("\nAvailable pipelines:")
        print("  - resume: Resume generation pipeline")
        print("  - job_fit: Job fit analysis pipeline")
        print("  - resume_tailor: Resume tailoring pipeline")
        sys.exit(1)
    
    pipeline_name = sys.argv[1]
    remaining_args = sys.argv[2:]
    
    if pipeline_name == "resume":
        from pipelines.resume.run import run_production_pipeline
        run_production_pipeline()
    elif pipeline_name == "job_fit":
        from pipelines.examples.job_fit.main import main
        main()
    elif pipeline_name == "resume_tailor":
        from pipelines.examples.resume_tailor.main import main
        main()
    else:
        print(f"Unknown pipeline: {pipeline_name}")
        sys.exit(1)



