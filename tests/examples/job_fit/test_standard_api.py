import sys
import os
from pydantic import BaseModel, Field
from typing import Type
from lego_ai.core.registry import Registry
from lego_ai.core.context import Context
from lego_ai.core.base_capability import BaseCapability
from lego_ai.exceptions import ActionStatus

# 1. Define a Mock Capability with Schema
class MockInput(BaseModel):
    name: str
    age: int

class MockOutput(BaseModel):
    greeting: str

class MyMockCapability(BaseCapability[MockInput, MockOutput]):
    @property
    def name(self) -> str:
        return "my_mock_tool"
        
    @property
    def input_schema(self) -> Type[MockInput]:
        return MockInput

    @property
    def output_schema(self) -> Type[MockOutput]:
        return MockOutput

    def invoke(self, payload: MockInput) -> MockOutput:
        return MockOutput(greeting=f"Hello {payload.name}, you are {payload.age} years old.")

def test_tool_api():
    print(">>> VERIFYING ToolApi Implementation...")
    
    # Setup Registry
    registry = Registry()
    registry.register_capability("mock_tool", MyMockCapability)
    
    # Setup Context
    ctx = Context(run_id="test_run", config={}, registry=registry)
    
    # 2. Test Success Flow
    print("\n[TEST] Success Flow with valid data...")
    tool = ctx.get_capability("mock_tool")
    
    # Test 'invoke' with dict (should be auto-validated)
    result = tool.invoke({"name": "Alice", "age": 30})
    print(f"Result: {result.greeting}")
    assert result.greeting == "Hello Alice, you are 30 years old."
    
    # 3. Test Schema Enforcement (Input Validation Error)
    print("\n[TEST] Input validation fails for invalid data...")
    try:
        tool.invoke({"name": "Bob", "age": "not-an-int"})
        print("FAIL: Should have raised a validation error")
    except Exception as e:
        print(f"SUCCESS: Caught expected error: {e}")

    # 4. Test Logging
    print("\n[TEST] Verifying context logs...")
    logs = ctx._tool_logs
    print(f"Total Logs: {len(logs)}")
    for log in logs:
        print(f"Log: {log['tool']}.{log['method']} | Status: {log['status']} | Duration: {log['duration_ms']:.2f}ms")
    
    assert len(logs) >= 2
    assert logs[0]["status"] == ActionStatus.SUCCESS
    assert logs[1]["status"] == ActionStatus.PLAN_INVALID

    print("\n>>> ALL TESTS PASSED!")

if __name__ == "__main__":
    test_tool_api()
