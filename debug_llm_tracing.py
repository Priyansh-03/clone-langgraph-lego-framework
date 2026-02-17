
import os
import sys
from dotenv import load_dotenv
from lego_framework.lib.llm_provider import OutsparkOpenAIStagingProvider
from lego_framework.observability.llm_wrapper import wrap_llm_provider
from lego_framework.observability.trace_context import TraceContext
from lego_framework.observability.langfuse_client import get_langfuse_client

# Load env (keys should be in .env now)
load_dotenv()

# Force enable tracing
os.environ["LANGFUSE_ENABLED"] = "true"
os.environ["TRACING_BACKEND"] = "langfuse"

# Setup Client
client = get_langfuse_client()
print(f"Client Enabled: {client.enabled}")
print(f"Backend: {type(client.backend)}")

# Setup Provider WITHOUT wrapper (Simulate current state)
raw_provider = OutsparkOpenAIStagingProvider()
print(f"\nRaw Provider Type: {type(raw_provider)}")

# Setup Provider WITH wrapper (The Fix)
wrapped_provider = wrap_llm_provider(raw_provider, model_name="gpt-4", debug_mode=True)
print(f"Wrapped Provider Type: {type(wrapped_provider)}")

# Debug Output Extraction
# We want to see what the raw provider actually returns to ensure the wrapper can handle it
print("\n--- Testing Raw Output Structure ---")
try:
    raw_response = raw_provider.generate(prompt="Say 'test'")
    print(f"Raw Response Type: {type(raw_response)}")
    print(f"Raw Response Dir: {dir(raw_response)}")
    if hasattr(raw_response, 'usage'):
        print(f"Raw Usage: {raw_response.usage}")
    else:
        print("Raw Usage: Not present as attribute")
except Exception as e:
    print(f"Raw Provider Call Failed: {e}")

# Test Tracing
print("\n--- Testing Wrapped Tracing ---")
with TraceContext("Debug LLM Tracing"):
    try:
        response = wrapped_provider.generate(prompt="Say 'tracing works'", model="gpt-4")
        print(f"Wrapped Response: {response}")
    except Exception as e:
        print(f"Wrapped Call Failed: {e}")

# Flush
client.flush()
print("\nDone. Check Langfuse for 'Debug LLM Tracing' trace.")
