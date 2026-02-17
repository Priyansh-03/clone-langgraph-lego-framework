
import os
import sys
import time
from dotenv import load_dotenv
from typing import Optional, Dict, Any

# Mock class to simulate the LLM response structure expected by LLMWrapper
class MockLLMResponse(str):
    def __new__(cls, content, usage=None, model=None):
        return super().__new__(cls, content)
    
    def __init__(self, content, usage=None, model="mock-model"):
        self.usage = usage or {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
        self.model = model

class MockProvider:
    @property
    def name(self) -> str:
        return "mock-provider"
    
    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> MockLLMResponse:
        print(f"MockProvider generating for: {prompt}")
        time.sleep(0.1) # Simulate some latency
        return MockLLMResponse("This is a mock response tracing works!", model=model or "mock-model")

from lego_framework.observability.llm_wrapper import wrap_llm_provider
from lego_framework.observability.trace_context import TraceContext
from lego_framework.observability.langfuse_client import get_langfuse_client

# Load env
load_dotenv()

# Setup Client
client = get_langfuse_client()
print(f"Client Enabled: {client.enabled}")
print(f"Backend: {type(client.backend)}")

# Setup Provider
raw_provider = MockProvider()
wrapped_provider = wrap_llm_provider(raw_provider, model_name="mock-model", debug_mode=True)

# Test Tracing
print("\n--- Testing Mock Tracing ---")
with TraceContext("Debug Mock Tracing", metadata={"test": "mock"}):
    try:
        response = wrapped_provider.generate(prompt="Say 'tracing works'", model="mock-model")
        print(f"Wrapped Response: {response}")
        print(f"Usage: {response.usage}")
    except Exception as e:
        print(f"Call Failed: {e}")

# Flush
print("\nFlushing traces...")
client.flush()
print("Done. Check Langfuse for 'Debug Mock Tracing' trace.")
