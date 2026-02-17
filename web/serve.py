#!/usr/bin/env python3
"""
Production-ready HTTP server for resume dashboard
Handles resume parsing, user management, and job processing
"""
import http.server
import socketserver
import os
import json
import subprocess
import logging
import traceback
import tempfile
from pathlib import Path
from datetime import datetime
import sys

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('server.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Ensure we are in the right directory - go to project root
BASE_DIR = Path(__file__).parent.parent
os.chdir(BASE_DIR)

# Add project root to path for imports
sys.path.insert(0, str(BASE_DIR))

# Import job matching and tailoring utilities
try:
    from scripts.utils.job_matcher import fetch_jobs_for_user, save_user_jobs, load_user_jobs
    from scripts.utils.resume_tailor import tailor_resume_for_job, compute_dummy_score
    from scripts.utils.resume_transformer import ResumeTransformer
except ImportError:
    # Fallback: try old paths if scripts.utils doesn't exist
    try:
        from src.utils.job_matcher import fetch_jobs_for_user, save_user_jobs, load_user_jobs
        from src.utils.resume_tailor import tailor_resume_for_job, compute_dummy_score
        from src.utils.resume_transformer import ResumeTransformer
    except ImportError:
        # Last resort: define minimal stubs
        def fetch_jobs_for_user(profile, jobs_dir):
            return []
        def save_user_jobs(user_id, jobs, base_dir):
            pass
        def load_user_jobs(user_id, base_dir):
            return []
        def tailor_resume_for_job(resume_data, job_description, base_dir, template_id=None):
            return resume_data
        def compute_dummy_score(resume_data, job_description):
            return 0.5
        class ResumeTransformer:
            @staticmethod
            def to_profile_format(resume_data):
                return {}
            @staticmethod
            def from_profile_format(profile):
                return {}

from urllib.parse import unquote

class DashboardRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP request handler for the resume dashboard"""
    
    def log_message(self, format, *args):
        """Override to use proper logging"""
        logger.info(f"{self.address_string()} - {format % args}")
    
    def do_GET(self):
        # Handle API endpoints
        if self.path == '/api/users':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            # Get PDF Resume Users
            input_dir = BASE_DIR / "data" / "input" / "resumes"
            pdf_files = list(input_dir.glob("*.pdf")) if input_dir.exists() else []
            
            # Get JSON Profile Users
            profile_dir = BASE_DIR / "data" / "input" / "profiles"
            json_files = list(profile_dir.glob("*.json")) if profile_dir.exists() else []
            
            # Merge Users (Prefer PDF if exists)
            users_map = {}
            
            # 1. Add PDF users
            for pdf in pdf_files:
                user_id = pdf.stem  # raw id as used in filenames/directories
                display_name = unquote(user_id).replace("_", " ").title()
                
                # Check for processed results
                processed_count = 0
                results_dir = BASE_DIR / "data" / "output" / "results" / user_id
                if results_dir.exists():
                    # Count job subdirectories (job1, job2, etc.)
                    processed_count = len([d for d in results_dir.iterdir() if d.is_dir() and d.name.startswith("job")])

                users_map[user_id] = {
                    "id": user_id,
                    "name": display_name,
                    "filename": pdf.name,
                    "path": str(pdf),
                    "has_resume": True,
                    "has_profile": False,  # Will update in next loop
                    "processed_count": processed_count,
                    "completed": False,
                    "status": "pending"
                }
                
            # 2. Add/Update with JSON profiles
            for json_file in json_files:
                if json_file.name == "user_profile.json":
                    continue  # Skip template
                if json_file.name.endswith("_jobs.json"):
                    continue  # Skip per-user jobs files
                
                raw_name_id = json_file.stem  # raw id from filename
                name_id = raw_name_id        # keep raw for ids/paths
                display_name = unquote(raw_name_id).replace("_", " ").title()
                
                # Load profile data to determine completion/status
                profile_data = {}
                try:
                    with open(json_file, "r") as pf:
                        profile_data = json.load(pf)
                except Exception as e:
                    logger.warning(f"Failed to read profile {json_file}: {e}")
                
                completed = bool(profile_data.get("completed", False))
                status = profile_data.get("status", "completed" if completed else "pending")
                
                # Check for processed results (duplicate check logic but safe)
                processed_count = 0
                results_dir = BASE_DIR / "data" / "output" / "results" / name_id
                if results_dir.exists():
                    processed_count = len([d for d in results_dir.iterdir() if d.is_dir() and d.name.startswith("job")])

                if name_id in users_map:
                    users_map[name_id]["has_profile"] = True
                    # Update processed count if it was 0 (though likely same)
                    if users_map[name_id]["processed_count"] == 0:
                        users_map[name_id]["processed_count"] = processed_count
                    users_map[name_id]["completed"] = completed
                    users_map[name_id]["status"] = status
                else:
                    users_map[name_id] = {
                        "id": name_id,
                        "name": display_name,
                        "filename": "",  # No PDF
                        "path": str(json_file),
                        "has_resume": False,
                        "has_profile": True,
                        "processed_count": processed_count,
                        "completed": completed,
                        "status": status
                    }
            
            users = list(users_map.values())
            # Sort by name
            users.sort(key=lambda x: x["name"])
            
            self.wfile.write(json.dumps({"users": users, "count": len(users)}).encode())
            return
            
        elif self.path == '/api/gallery':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            all_resumes = []
            results_base = BASE_DIR / "data" / "output" / "results"
            
            if results_base.exists():
                for user_dir in results_base.iterdir():
                    if not user_dir.is_dir(): continue
                    user_id = user_dir.name
                    display_name = unquote(user_id).replace("_", " ").title()
                    
                    for job_dir in user_dir.iterdir():
                        if not job_dir.is_dir() or not job_dir.name.startswith("job"): continue
                        
                        resume_file = job_dir / "resume.json"
                        meta_file = job_dir / "meta.json"
                        
                        if resume_file.exists():
                            score = None
                            role = "Tailored Resume"
                            if meta_file.exists():
                                with open(meta_file, 'r') as mf:
                                    meta = json.load(mf)
                                    score = meta.get("dummy_score")
                            
                            # Try to get role from resume.json
                            try:
                                with open(resume_file, 'r') as rf:
                                    res_data = json.load(rf)
                                    role = res_data.get("identity", {}).get("current_role", role)
                                    if not role and "basics" in res_data:
                                        role = res_data["basics"].get("role", role)
                            except: pass

                            all_resumes.append({
                                "user_id": user_id,
                                "user": display_name,
                                "role": role,
                                "filename": f"Tailored_{user_id}_{job_dir.name}.json",
                                "path": f"/api/download/{user_id}/{job_dir.name}/resume.json",
                                "score": score,
                                "summary": f"Match Score: {score}%" if score else "Tailored for this job"
                            })
            
            self.wfile.write(json.dumps({"resumes": all_resumes, "count": len(all_resumes)}).encode())
            return

        elif self.path.startswith('/api/download/'):
            # Security check: only allow files from output/results
            parts = self.path.split('/api/download/')[1].split('/')
            if len(parts) >= 3:
                user_id, job_id, filename = parts[0], parts[1], parts[2]
                file_path = BASE_DIR / "data" / "output" / "results" / user_id / job_id / filename
                
                # Check if it's within results dir
                try:
                    results_dir = (BASE_DIR / "data" / "output" / "results").resolve()
                    if file_path.resolve().is_relative_to(results_dir) and file_path.exists():
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
                        self.end_headers()
                        with open(file_path, 'rb') as f:
                            self.wfile.write(f.read())
                        return
                except: pass
            
            self.send_response(404)
            self.end_headers()
            return
            
        elif self.path == '/api/jobs':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            jobs_file = BASE_DIR / "data" / "input" / "jobs" / "job_descriptions.json"
            jobs_list = []
            if jobs_file.exists():
                with open(jobs_file, 'r') as f:
                    jobs_data = json.load(f)
                    jobs_list = jobs_data if isinstance(jobs_data, list) else [jobs_data]
            
            jobs = [{
                "id": f"job{i+1}",
                "title": job.get("job_title", f"Job {i+1}"),
                "company": job.get("company_name", "Unknown")
            } for i, job in enumerate(jobs_list)]
            
            self.wfile.write(json.dumps({"jobs": jobs, "count": len(jobs)}).encode())
            return
            
        elif self.path == '/api/dashboard-data':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            data_file = BASE_DIR / "data" / "output" / "results" / "dashboard_data.json"
            if data_file.exists():
                with open(data_file, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.wfile.write(json.dumps({"users": []}).encode())
            return
            
        elif self.path.startswith('/api/user/') and '/jobs' in self.path:
            # GET /api/user/<user_id>/jobs - Fetch jobs for specific user
            # Extract user_id and URL decode it
            user_id = self.path.split('/api/user/')[1].split('/jobs')[0]
            user_id = unquote(user_id)
            
            logger.info(f"Fetching jobs for user: '{user_id}'")
            
            try:
                jobs = load_user_jobs(user_id, str(BASE_DIR))
                logger.info(f"Loaded {len(jobs)} jobs for user '{user_id}'")
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"jobs": jobs, "count": len(jobs)}).encode())
            except Exception as e:
                logger.error(f"Error loading jobs for {user_id}: {e}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e), "jobs": [], "count": 0}).encode())
            return
            
        elif self.path.startswith('/api/user/'):
            # GET /api/user/<user_id> - Fetch user profile
            user_id = unquote(self.path.split('/api/user/')[1])
            profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
            
            if not profile_path.exists():
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "User profile not found"}).encode())
                return
            
            try:
                with open(profile_path, 'r') as f:
                    profile_data = json.load(f)
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(profile_data).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return
            
        elif self.path == '/api/stream-logs':
            self.send_response(200)
            self.send_header('Content-type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.end_headers()
            
            try:
                # Remove --mock to use real LLM
                process = subprocess.Popen(
                    ['python3', 'process_all_users.py'],
                    cwd=str(BASE_DIR),
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
                
                for line in process.stdout:
                    data = json.dumps({"log": line.strip()})
                    self.wfile.write(f"data: {data}\n\n".encode())
                    self.wfile.flush()
                    
                process.wait()
                self.wfile.write(f"data: {json.dumps({'done': True})}\n\n".encode())
                self.wfile.flush()
                
            except Exception as e:
                self.wfile.write(f"data: {json.dumps({'error': str(e)})}\n\n".encode())
                
            return

        # Default static file serving
        # Handle static file serving from web directory
        if self.path == '/':
            self.path = '/index.html'
        
        # Serve static files from web directory
        if not self.path.startswith('/api/'):
            # Map request to web directory
            file_path = BASE_DIR / "web" / self.path.lstrip('/')
            
            # Security: prevent directory traversal
            try:
                file_path = file_path.resolve()
                web_dir = (BASE_DIR / "web").resolve()
                if not str(file_path).startswith(str(web_dir)):
                    self.send_response(403)
                    self.end_headers()
                    return
            except Exception:
                self.send_response(403)
                self.end_headers()
                return
            
            if file_path.exists() and file_path.is_file():
                # Determine content type
                content_type = 'text/html'
                if file_path.suffix == '.js':
                    content_type = 'application/javascript'
                elif file_path.suffix == '.css':
                    content_type = 'text/css'
                elif file_path.suffix == '.json':
                    content_type = 'application/json'
                elif file_path.suffix == '.png':
                    content_type = 'image/png'
                elif file_path.suffix == '.jpg' or file_path.suffix == '.jpeg':
                    content_type = 'image/jpeg'
                elif file_path.suffix == '.svg':
                    content_type = 'image/svg+xml'
                
                try:
                    with open(file_path, 'rb') as f:
                        content = f.read()
                    
                    self.send_response(200)
                    self.send_header('Content-type', content_type)
                    self.send_header('Content-length', str(len(content)))
                    self.end_headers()
                    self.wfile.write(content)
                except Exception as e:
                    logger.error(f"Error serving file {file_path}: {e}")
                    self.send_response(500)
                    self.end_headers()
            else:
                # File not found
                self.send_response(404)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(f"<h1>404 - File not found</h1><p>{self.path}</p>".encode())
            return
            
        # Fallback to parent handler for any other cases
        super().do_GET()

    def _parse_multipart_pdf(self, content_type: str, content_length: int) -> bytes:
        """
        Parse PDF file from multipart/form-data request.
        
        Args:
            content_type: Content-Type header value
            content_length: Content-Length header value
            
        Returns:
            PDF file bytes
            
        Raises:
            ValueError: If PDF data cannot be extracted
        """
        if 'boundary=' not in content_type:
            raise ValueError("Missing boundary in Content-Type")
        
        boundary = content_type.split("boundary=")[1].encode()
        post_data = self.rfile.read(content_length)
        
        # Parse file from multipart data
        parts = post_data.split(b'--' + boundary)
        for part in parts:
            if b'filename=' in part and b'.pdf' in part.lower():
                # Extract PDF binary data
                header_end = part.find(b'\r\n\r\n')
                if header_end != -1:
                    pdf_data = part[header_end+4:]
                    # Remove trailing boundary markers
                    if pdf_data.endswith(b'\r\n'):
                        pdf_data = pdf_data[:-2]
                    
                    # Validate PDF header
                    if pdf_data.startswith(b'%PDF'):
                        logger.info(f"Extracted PDF file: {len(pdf_data)} bytes")
                        return pdf_data
        
        raise ValueError("No valid PDF file found in request")
    
    def _parse_resume_from_pdf(self, pdf_path: str) -> dict:
        """
        Parse resume from PDF file using the lego framework.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Parsed resume data in profile format
            
        Raises:
            Exception: If parsing fails
        """
        logger.info(f"Parsing resume from: {pdf_path}")
        
        try:
            # Import required components
            from lego_framework.core.registry import Registry
            from lego_framework.core.context import Context
            from lego_framework.agents import ResumeParserAgent
            from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
            from lego_framework.lib.pdf_reader import PyPDFReader
            try:
                from src.utils.resume_transformer import ResumeTransformer
            except ImportError:
                # Create a simple transformer if not available
                class ResumeTransformer:
                    @staticmethod
                    def transform_to_profile(parsed_data):
                        return parsed_data  # Return as-is for now
            from dotenv import load_dotenv
            
            from lego_framework.observability.trace_context import TraceContext
            
            load_dotenv()
            
            with TraceContext(name="UI: Resume Ingestion", input={"pdf_path": pdf_path}):
                # Setup registry and capabilities
                registry = Registry()
                registry.register_agent("ResumeParserAgent", ResumeParserAgent)
                registry.register_capability("llm_provider", OutsparkOpenAIStagingProvider)
                registry.register_capability("pdf_reader", PyPDFReader)
                
                llm_provider = OutsparkOpenAIStagingProvider()
                pdf_reader = PyPDFReader()
                
                # Create context
                ctx = Context(run_id=f"parse-resume-{datetime.now().strftime('%Y%m%d-%H%M%S')}", 
                             config={}, 
                             registry=registry)
                ctx._capability_instances["llm_provider"] = llm_provider
                ctx._capability_instances["pdf_reader"] = pdf_reader
                
                # Extract text from PDF
                logger.info("Extracting text from PDF...")
                text = pdf_reader.extract_text(pdf_path)
                logger.info(f"Extracted {len(text)} characters from PDF")
                
                if not text or len(text) < 50:
                    raise ValueError("PDF appears to be empty or contains insufficient text")
                
                # Parse with agent
                logger.info("Parsing resume with ResumeParserAgent...")
                parser_agent = ResumeParserAgent()
                parse_input = parser_agent.input_schema(resume_text=text)
                parse_output = parser_agent.run(ctx, parse_input)
                parsed_data = parse_output.resume_json
                
                logger.info("Resume parsed successfully")
                
                # Transform to profile format
                logger.info("Transforming to profile format...")
                profile = ResumeTransformer.transform_to_profile(parsed_data)
                
                logger.info(f"Transformation complete: "
                           f"{len(profile.get('workExperience', []))} experiences, "
                           f"{len(profile.get('education', []))} education, "
                           f"{len(profile.get('projects', []))} projects, "
                           f"{len(profile.get('skills', {}).get('technicalSkills', []))} skills")
                
                # Flush traces to Langfuse
                try:
                    from lego_framework.observability.langfuse_client import get_langfuse_client
                    get_langfuse_client().flush()
                except: pass
                
                return profile
            
        except Exception as e:
            logger.error(f"Error parsing resume: {str(e)}", exc_info=True)
            raise
    
    def do_POST(self):
        import re
        
        # Handle User Completion Toggle
        if self.path.startswith('/api/user/') and self.path.endswith('/complete'):
            try:
                user_id = unquote(self.path.split('/')[3])
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
                
                profile = {}
                if profile_path.exists():
                    with open(profile_path, 'r') as f:
                        profile = json.load(f)
                
                # Update completion status
                profile["completed"] = data.get("completed", False)
                # Keep a simple string status for easier filtering
                if profile["completed"]:
                    profile["status"] = "completed"
                else:
                    # Only reset to pending if it was previously completed
                    if profile.get("status") == "completed":
                        profile["status"] = "pending"
                
                # Save
                with open(profile_path, 'w') as f:
                    json.dump(profile, f, indent=4)
                    
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "completed": profile.get("completed", False),
                    "user_status": profile.get("status", "pending")
                }).encode())
                
            except Exception as e:
                logger.error(f"Error toggling complete for {user_id}: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        # Handle move to trash (soft delete)
        if self.path.startswith('/api/user/') and self.path.endswith('/trash'):
            try:
                user_id = unquote(self.path.split('/')[3])
                profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
                
                profile = {}
                if profile_path.exists():
                    with open(profile_path, 'r') as f:
                        profile = json.load(f)
                
                # Mark as trash (soft delete)
                profile["status"] = "trash"
                # Completed flag no longer relevant once trashed
                profile["completed"] = False
                
                with open(profile_path, 'w') as f:
                    json.dump(profile, f, indent=4)
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "user_status": "trash",
                    "completed": False
                }).encode())
            except Exception as e:
                logger.error(f"Error moving {user_id} to trash: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        # Handle restore from trash back to pending
        if self.path.startswith('/api/user/') and self.path.endswith('/restore'):
            try:
                user_id = unquote(self.path.split('/')[3])
                profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"

                profile = {}
                if profile_path.exists():
                    with open(profile_path, 'r') as f:
                        profile = json.load(f)

                # Restore to pending state
                profile["status"] = "pending"
                # Restored users are not completed by default
                profile["completed"] = False

                with open(profile_path, 'w') as f:
                    json.dump(profile, f, indent=4)

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "user_status": "pending",
                    "completed": False
                }).encode())
            except Exception as e:
                logger.error(f"Error restoring {user_id} from trash: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        # Handle per-job resume generation (tailoring)
        # POST /api/user/<user_id>/jobs/<job_index>/generate
        if self.path.startswith('/api/user/') and '/jobs/' in self.path and self.path.endswith('/generate'):
            try:
                # Extract user_id and job_index
                # Path format: /api/user/<user_id>/jobs/<job_index>/generate
                after_user = self.path.split('/api/user/')[1]
                user_part, _, rest = after_user.partition('/jobs/')
                user_id = unquote(user_part)
                job_index_str = rest.split('/')[0]
                job_index = int(job_index_str)

                from lego_framework.observability.trace_context import TraceContext
                from lego_framework.observability.langfuse_client import get_langfuse_client

                with TraceContext(
                    name="UI: Resume Tailoring",
                    user_id=user_id,
                    session_id=f"session_{user_id}",
                    tags=["ui-request", "resume-tailoring"],
                    input={"job_title": rest.split('/')[0]} # temporary placeholder until loaded
                ) as trace:
                    logger.info(f"Generating tailored resume for user '{user_id}', job index {job_index}")

                # Load base profile
                profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
                if not profile_path.exists():
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "User profile not found"}).encode())
                    return

                with open(profile_path, 'r') as f:
                    profile = json.load(f)

                # Load jobs for this user
                jobs = load_user_jobs(user_id, str(BASE_DIR))
                if job_index < 0 or job_index >= len(jobs):
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Invalid job index"}).encode())
                    return

                job = jobs[job_index]

                # Convert profile to resume_data format if needed
                # The tailor function expects resume_data format, so transform profile if it's in profile format
                resume_data = profile
                if "basics" in profile and "identity" not in profile:
                    # Profile is in profile format, convert to resume_data format
                    resume_data = ResumeTransformer.from_profile_format(profile)

                # Get template_id from query params if provided, otherwise default to None
                template_id = None
                if '?' in self.path:
                    query_string = self.path.split('?')[1]
                    if 'template_id=' in query_string:
                        try:
                            template_id = int(query_string.split('template_id=')[1].split('&')[0])
                        except ValueError:
                            template_id = None
                
                # Tailor resume for this job
                tailored = tailor_resume_for_job(resume_data, job, str(BASE_DIR), template_id)

                # Ensure results directory exists
                user_results_dir = BASE_DIR / "data" / "output" / "results" / user_id
                job_dir = user_results_dir / f"job{job_index}"
                job_dir.mkdir(parents=True, exist_ok=True)

                # Write tailored resume.json
                resume_out = job_dir / "resume.json"
                with open(resume_out, 'w') as f:
                    json.dump(tailored, f, indent=4, ensure_ascii=False)

                # Write meta.json with dummy score
                dummy_score = compute_dummy_score(tailored, job)
                meta_out = job_dir / "meta.json"
                with open(meta_out, 'w') as f:
                    json.dump(
                        {
                            "user_id": user_id,
                            "job_index": job_index,
                            "dummy_score": dummy_score,
                            "generated_at": datetime.utcnow().isoformat() + "Z",
                        },
                        f,
                        indent=4,
                        ensure_ascii=False,
                    )

                # Recalculate processed_count based on existing job dirs with resume.json
                processed_count = 0
                if user_results_dir.exists():
                    for d in user_results_dir.iterdir():
                        if d.is_dir() and d.name.startswith("job"):
                            if (d / "resume.json").exists():
                                processed_count += 1

                # Load jobs again to determine total jobs for this user
                total_jobs = len(jobs)

                # Update completion status in profile if all jobs are processed
                completed = False
                if total_jobs > 0 and processed_count >= total_jobs:
                    profile["completed"] = True
                    profile["status"] = "completed"
                    completed = True
                else:
                    # Only mark as pending if not already completed/trashed
                    if profile.get("status") not in ("trash", "completed"):
                        profile["status"] = "pending"

                # Persist updated profile
                with open(profile_path, 'w') as f:
                    json.dump(profile, f, indent=4)

                # Respond with updated counters
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(
                    json.dumps(
                        {
                            "status": "ok",
                            "user_id": user_id,
                            "job_index": job_index,
                            "processed_count": processed_count,
                            "total_jobs": total_jobs,
                            "completed": completed,
                            "dummy_score": dummy_score,
                        }
                    ).encode()
                )
                
                # Flush traces to Langfuse
                try:
                    get_langfuse_client().flush()
                except: pass

            except Exception as e:
                logger.error(f"Error generating tailored resume: {e}", exc_info=True)
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        # Handle Image Upload
        if self.path.startswith('/api/user/') and self.path.endswith('/image'):
            try:
                user_id = unquote(self.path.split('/')[3])
                content_type = self.headers.get('Content-Type', '')
                content_length = int(self.headers['Content-Length'])
                
                if 'boundary=' not in content_type:
                    raise ValueError("Missing boundary")
                    
                boundary = content_type.split("boundary=")[1].encode()
                post_data = self.rfile.read(content_length)
                
                # Manual multipart parsing
                parts = post_data.split(b'--' + boundary)
                for part in parts:
                    if b'filename=' in part:
                        header_end = part.find(b'\r\n\r\n')
                        if header_end != -1:
                            file_data = part[header_end+4:]
                            if file_data.endswith(b'\r\n'):
                                file_data = file_data[:-2]
                            
                            # Determine extension
                            filename_line = [l for l in part[:header_end].split(b'\r\n') if b'filename=' in l][0]
                            filename_str = filename_line.decode('utf-8', errors='ignore')
                            match = re.search(r'filename="([^"]+)"', filename_str)
                            
                            ext = ".png" # Default
                            if match:
                                original_name = match.group(1)
                                suffix = Path(original_name).suffix
                                if suffix: ext = suffix
                            
                            images_dir = BASE_DIR / "input_images"
                            images_dir.mkdir(exist_ok=True)
                            target_path = images_dir / f"{user_id}{ext}"
                            
                            with open(target_path, 'wb') as f:
                                f.write(file_data)
                                
                            self.send_response(200)
                            self.send_header('Content-type', 'application/json')
                            self.end_headers()
                            self.wfile.write(json.dumps({"status": "success", "path": str(target_path)}).encode())
                            return
                            
                raise ValueError("No file found")
                
            except Exception as e:
                logger.error(f"Error uploading image: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

        if self.path == '/api/parse-resume':
            """
            Handle resume PDF upload and parsing.
            Expects multipart/form-data with 'resume' field containing PDF file.
            Returns parsed profile data in user_profile.json format.
            """
            tmp_path = None
            
            try:
                logger.info("Received parse-resume request")
                
                # Validate content type
                content_type = self.headers.get('Content-Type', '')
                if not content_type or 'multipart/form-data' not in content_type:
                    logger.warning("Invalid content type")
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "error": "Expected multipart/form-data with PDF file"
                    }).encode())
                    return
                
                # Get content length
                content_length_str = self.headers.get('Content-Length')
                if not content_length_str:
                    logger.warning("Missing Content-Length header")
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "error": "Missing Content-Length header"
                    }).encode())
                    return
                
                content_length = int(content_length_str)
                logger.info(f"Content length: {content_length} bytes")
                
                # Extract PDF data
                pdf_data = self._parse_multipart_pdf(content_type, content_length)
                
                # Save to temporary file
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf', prefix='resume_') as tmp:
                    tmp.write(pdf_data)
                    tmp_path = tmp.name
                
                logger.info(f"Saved PDF to temporary file: {tmp_path}")
                
                # Parse resume
                profile = self._parse_resume_from_pdf(tmp_path)
                
                # Return success response
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "profile": profile,
                    "message": "Resume parsed successfully"
                }).encode())
                
                logger.info("Resume parsing completed successfully")
                
            except ValueError as e:
                logger.error(f"Validation error: {str(e)}")
                self.send_response(400)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "error": str(e),
                    "status": "error"
                }).encode())
                
            except Exception as e:
                logger.error(f"Error parsing resume: {str(e)}", exc_info=True)
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "error": f"Failed to parse resume: {str(e)}",
                    "status": "error"
                }).encode())
                
            finally:
                # Cleanup temporary file
                if tmp_path and os.path.exists(tmp_path):
                    try:
                        os.unlink(tmp_path)
                        logger.info(f"Cleaned up temporary file: {tmp_path}")
                    except Exception as e:
                        logger.warning(f"Failed to cleanup temp file: {e}")
            
            return
        
        if self.path == '/api/create-user':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            name = data.get("name", "").strip()
            if not name:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Name is required"}).encode())
                return
                
            # Sanitize filename
            safe_name = "".join([c if c.isalnum() else "_" for c in name])
            filename = f"{safe_name}.json"
            filepath = BASE_DIR / "data" / "input" / "profiles" / filename
            
            if filepath.exists():
                self.send_response(400)
                self.end_headers()
                self.wfile.write(json.dumps({"error": "User already exists"}).encode())
                return
                
            # Copy template or create empty
            template_path = BASE_DIR / "data" / "input" / "profiles" / "user_profile.json"
            new_profile = {}
            if template_path.exists():
                with open(template_path, 'r') as f:
                    new_profile = json.load(f)
                    
            # Update with provided data
            if "basics" not in new_profile: 
                new_profile["basics"] = {}
            
            # If basics object was provided in request, use it
            if "basics" in data:
                new_profile["basics"].update(data["basics"])
            else:
                # Fallback: just set the name
                new_profile["basics"]["fullName"] = name
            
            # Update other sections if provided
            for section in ["workExperience", "education", "projects", "skills", "certifications", "hobbies", "languages"]:
                if section in data:
                    new_profile[section] = data[section]
            
            # Save
            with open(filepath, 'w') as f:
                json.dump(new_profile, f, indent=4)
            
            # Fetch and save jobs for this user
            try:
                jobs = fetch_jobs_for_user(new_profile, str(BASE_DIR / "data" / "input" / "jobs"))
                save_user_jobs(safe_name, jobs, str(BASE_DIR))
                logger.info(f"Fetched {len(jobs)} jobs for user {safe_name}")
            except Exception as e:
                logger.error(f"Failed to fetch jobs for {safe_name}: {e}")
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "created", "id": safe_name}).encode())
            return

        # Deprecated: processing now triggered via GET /api/stream-logs
        if self.path == '/api/start-agent':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "message": "Use /api/stream-logs for real-time output"}).encode())
            return
    
    def do_DELETE(self):
        if self.path.startswith('/api/user/'):
            user_id = self.path.split('/api/user/')[1]
            try:
                # 1. Delete PDF if exists
                pdf_path = BASE_DIR / "data" / "input" / "resumes" / f"{user_id}.pdf"
                if pdf_path.exists():
                    os.remove(pdf_path)
                
                # 2. Delete JSON if exists
                json_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
                if json_path.exists():
                    os.remove(json_path)
                    
                # 3. Delete Results Directory if exists
                results_dir = BASE_DIR / "data" / "output" / "results" / user_id
                if results_dir.exists():
                    import shutil
                    shutil.rmtree(results_dir)
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": f"User {user_id} deleted"}).encode())
                
            except Exception as e:
                logger.error(f"Error deleting user {user_id}: {str(e)}")
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return
            
    def do_PUT(self):
        if self.path.startswith('/api/user/'):
            # PUT /api/user/<user_id> - Update user profile
            user_id = self.path.split('/api/user/')[1]
            profile_path = BASE_DIR / "data" / "input" / "profiles" / f"{user_id}.json"
            
            if not profile_path.exists():
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "User profile not found"}).encode())
                return
            
            try:
                content_length = int(self.headers['Content-Length'])
                put_data = self.rfile.read(content_length)
                updated_profile = json.loads(put_data.decode('utf-8'))
                
                # Save updated profile
                with open(profile_path, 'w') as f:
                    json.dump(updated_profile, f, indent=4)
                
                # Fetch and update jobs for this user
                try:
                    jobs = fetch_jobs_for_user(updated_profile, str(BASE_DIR / "data" / "input" / "jobs"))
                    save_user_jobs(user_id, jobs, str(BASE_DIR))
                    logger.info(f"Updated {len(jobs)} jobs for user {user_id}")
                except Exception as e:
                    logger.error(f"Failed to fetch jobs for {user_id}: {e}")
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "Profile updated successfully"}).encode())
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return

PORT = 8000

print("="*80)
print(f"🚀 RESUME DASHBOARD SERVER (Native Python)")
print("="*80)
print(f"\nServer running at: http://localhost:{PORT}")
print("Press Ctrl+C to stop")
print("="*80 + "\n")

# Use ReuseAddress to avoid "Address already in use" errors on restart
socketserver.ThreadingTCPServer.allow_reuse_address = True

with socketserver.ThreadingTCPServer(("", PORT), DashboardRequestHandler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nUsing KeyboardInterrupt to stop server")

