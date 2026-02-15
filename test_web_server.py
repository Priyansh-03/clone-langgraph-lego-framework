#!/usr/bin/env python3
"""
Test script to verify web server can start and all paths are correct
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test all critical imports"""
    print("=== Testing Imports ===")
    try:
        from lego_framework.agents import ResumeParserAgent
        from lego_framework.lib.pdf_reader import PyPDFReader
        from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
        print("✓ Framework imports OK")
    except Exception as e:
        print(f"✗ Framework imports failed: {e}")
        return False
    
    try:
        from pipelines.resume.run import run_production_pipeline
        print("✓ Pipeline imports OK")
    except Exception as e:
        print(f"✗ Pipeline imports failed: {e}")
        return False
    
    return True

def test_paths():
    """Test all data paths exist"""
    print("\n=== Testing Data Paths ===")
    base = Path(".")
    paths = {
        "Profiles": base / "data" / "input" / "profiles",
        "Resumes": base / "data" / "input" / "resumes",
        "Jobs": base / "data" / "input" / "jobs",
        "Results": base / "data" / "output" / "results",
        "Templates LaTeX": base / "templates" / "latex",
        "Templates HTML": base / "templates" / "html"
    }
    
    all_ok = True
    for name, path in paths.items():
        if path.exists():
            count = len(list(path.glob("*"))) if path.is_dir() else 1
            print(f"✓ {name}: {count} items")
        else:
            print(f"✗ {name}: MISSING")
            all_ok = False
    
    return all_ok

def test_web_server_file():
    """Test web server file can be parsed"""
    print("\n=== Testing Web Server File ===")
    serve_file = Path("web/serve.py")
    if not serve_file.exists():
        print("✗ web/serve.py not found")
        return False
    
    with open(serve_file, "r") as f:
        content = f.read()
        
    # Check for old paths
    old_paths = ["input_resume", "input_profile", '/"jobs"', '/"results"']
    found_old = [p for p in old_paths if p in content and "data/input" not in content.split(p)[0][-50:]]
    
    if found_old:
        print(f"⚠ Found potential old paths: {found_old}")
        print("  (Some may be in comments or strings)")
    else:
        print("✓ No obvious old paths found")
    
    # Check for new paths (can be string or Path construction)
    has_resumes = ("data/input/resumes" in content or 
                   '"data" / "input" / "resumes"' in content or
                   "'data' / 'input' / 'resumes'" in content)
    has_profiles = ("data/input/profiles" in content or 
                    '"data" / "input" / "profiles"' in content or
                    "'data' / 'input' / 'profiles'" in content)
    
    if has_resumes and has_profiles:
        print("✓ New paths found in serve.py")
        return True
    else:
        print(f"⚠ Path check: resumes={has_resumes}, profiles={has_profiles}")
        # Still return True if no old paths found
        return len(found_old) == 0

def main():
    print("=" * 60)
    print("WEB SERVER TEST SUITE")
    print("=" * 60)
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("Paths", test_paths()))
    results.append(("Web Server File", test_web_server_file()))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
        if not result:
            all_passed = False
    
    if all_passed:
        print("\n✅ All tests passed! Web server should work.")
        print("\nTo start the web server:")
        print("  cd web")
        print("  python3 serve.py")
        print("\nOr from project root:")
        print("  python3 web/serve.py")
    else:
        print("\n⚠ Some tests failed. Please fix issues before starting server.")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())

