#!/usr/bin/env python3
"""
Flask Backend for Premium Dashboard
Provides API endpoints for user/job listing and agent execution
"""

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import os
import json
import subprocess
from pathlib import Path
import glob

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).parent.parent  # Go to project root

@app.route('/api/users', methods=['GET'])
def get_users():
    """Get list of available users from data/input/resumes/"""
    input_dir = BASE_DIR / "data" / "input" / "resumes"
    if not input_dir.exists():
        return jsonify({"users": []})
    
    pdf_files = list(input_dir.glob("*.pdf"))
    users = [{
        "id": pdf.stem,
        "name": pdf.stem.replace("_", " ").title(),
        "filename": pdf.name,
        "path": str(pdf)
    } for pdf in pdf_files]
    
    return jsonify({"users": users, "count": len(users)})

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    """Get list of available jobs from data/input/jobs/job_descriptions.json"""
    jobs_file = BASE_DIR / "data" / "input" / "jobs" / "job_descriptions.json"
    if not jobs_file.exists():
        return jsonify({"jobs": [], "count": 0})
    
    with open(jobs_file, 'r') as f:
        jobs_data = json.load(f)
    
    jobs_list = jobs_data if isinstance(jobs_data, list) else [jobs_data]
    
    # Enrich with metadata
    jobs = [{
        "id": f"job{i+1}",
        "title": job.get("job_title", f"Job {i+1}"),
        "company": job.get("company_name", "Unknown"),
        "description_preview": job.get("job_description", "")[:150] + "..."
    } for i, job in enumerate(jobs_list)]
    
    return jsonify({"jobs": jobs, "count": len(jobs)})

@app.route('/api/dashboard-data', methods=['GET'])
def get_dashboard_data():
    """Get existing dashboard results"""
    data_file = BASE_DIR / "data" / "output" / "results" / "dashboard_data.json"
    if not data_file.exists():
        return jsonify({"users": [], "stats": {"total_users": 0, "total_jobs": 0, "total_resumes": 0}})
    
    with open(data_file, 'r') as f:
        return jsonify(json.load(f))

@app.route('/api/start-agent', methods=['POST'])
def start_agent():
    """Execute the multi-user batch processor"""
    try:
        # Run the processor in the background
        process = subprocess.Popen(
            ['python3', 'scripts/process_all_users.py', '--mock'],
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        return jsonify({
            "status": "started",
            "message": "Agent processing initiated. This may take a few minutes.",
            "pid": process.pid
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/')
def index():
    """Serve the unified dashboard"""
    return send_from_directory(str(BASE_DIR), 'index.html')

@app.route('/results/<path:filename>')
def serve_results(filename):
    """Serve result files"""
    return send_from_directory(str(BASE_DIR / 'data' / 'output' / 'results'), filename)

if __name__ == '__main__':
    print("="*80)
    print("🚀 PREMIUM RESUME DASHBOARD SERVER")
    print("="*80)
    print("\nServer starting on: http://localhost:5000")
    print("\nAPI Endpoints:")
    print("  GET  /api/users          - List available users")
    print("  GET  /api/jobs           - List available jobs")
    print("  GET  /api/dashboard-data - Get processed results")
    print("  POST /api/start-agent    - Start batch processing")
    print("\n" + "="*80 + "\n")
    
    app.run(debug=True, port=5000)
