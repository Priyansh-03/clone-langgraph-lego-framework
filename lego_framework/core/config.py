import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Project Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent
DEFAULT_RESUME_DIR = PROJECT_ROOT / "data/input/resumes"
DEFAULT_JOBS_DIR = PROJECT_ROOT / "data/input/jobs"
DEFAULT_TEMPLATES_DIR = PROJECT_ROOT / "templates"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data/output/sessions"

# Model Config
OUTSPARK_MODEL = os.getenv("OUTSPARK_MODEL", "gpt-4o")
TRACE_BACKEND = os.getenv("TRACING_BACKEND", "auto").lower()
LANGFUSE_ENABLED = os.getenv("LANGFUSE_ENABLED", "true").lower() == "true"

# Helper to get paths
def get_path(env_var: str, default: Path) -> Path:
    val = os.getenv(env_var)
    if val:
        return Path(val)
    return default

# Runtime Paths
RESUME_INPUT_DIR = get_path("RESUME_INPUT_DIR", DEFAULT_RESUME_DIR)
JOBS_INPUT_DIR = get_path("JOBS_INPUT_DIR", DEFAULT_JOBS_DIR)
TEMPLATES_DIR = get_path("TEMPLATES_DIR", DEFAULT_TEMPLATES_DIR)
OUTPUT_BASE_DIR = get_path("OUTPUT_BASE_DIR", DEFAULT_OUTPUT_DIR)
