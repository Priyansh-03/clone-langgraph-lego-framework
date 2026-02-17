#!/usr/bin/env python3
"""
Main entry point for running the Resume Pipeline.

Usage:
    python run_resume_pipeline.py [--resume RESUME_PATH] [--template TEMPLATE_ID] [--all-templates]
    python run_resume_pipeline.py --batch
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from pipelines.resume.run import run_production_pipeline

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Run Resume Pipeline")
    parser.add_argument("--batch", action="store_true", help="Process all resumes in batch mode")
    parser.add_argument("--resume", type=str, help="Path to specific resume PDF")
    parser.add_argument("--template", type=int, default=9, help="Template ID to use")
    parser.add_argument("--all-templates", action="store_true", help="Generate all templates")
    
    args = parser.parse_args()
    
    if args.batch:
        # Set environment variable for batch processing
        os.environ["RESUMES_TO_PROCESS"] = "999"  # Process all
        run_production_pipeline()
    elif args.resume:
        # Single resume processing
        from pipelines.resume.main import run_resume_pipeline
        template = "all" if args.all_templates else args.template
        run_resume_pipeline(args.resume, template)
    else:
        # Default: batch mode
        run_production_pipeline()



