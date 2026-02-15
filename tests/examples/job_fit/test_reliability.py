import sys
import os
import time
from typing import Type
from pydantic import BaseModel
from lego_ai.core.registry import Registry
from lego_ai.core.context import Context
from lego_ai.core.base_capability import BaseCapability, ToolPolicy
from lego_ai.exceptions import TransientError, DeterministicError, ActionStatus

# 1. Mock Capability that fails
class MockInput(BaseModel):
    cmd: str

class MockOutput(BaseModel):
    result: str

class FlakyCapability(BaseCapability[MockInput, MockOutput]):
    def __init__(self):
        self.attempts = 0

    @property
    def name(self) -> str:
        return "flaky_tool"
        
    @property
    def input_schema(self) -> Type[MockInput]:
        return MockInput

    @property
    def output_schema(self) -> Type[MockOutput]:
        return MockOutput

    @property
    def tool_policy(self) -> ToolPolicy:
        # Retry twice (3 attempts total) on TransientError
        return ToolPolicy(retries=2, retry_on=["TransientError"])

    def invoke(self, payload: MockInput) -> MockOutput:
        self.attempts += 1
        if payload.cmd == "fail_twice" and self.attempts < 3:
            print(f"    [FlakyTool] Attempt {self.attempts}: Simulating TransientError")
            raise TransientError("Service busy")
        
        if payload.cmd == "fail_always":
            print(f"    [FlakyTool] Attempt {self.attempts}: Simulating Persistent Failure")
            raise TransientError("Service dead")

        if payload.cmd == "deterministic_fail":
            raise DeterministicError("Invalid request logic")

        return MockOutput(result="Success!")

def test_reliability():
    print(">>> VERIFYING Phase 2: Reliability Features...")
    
    registry = Registry()
    registry.register_capability("flaky", FlakyCapability)
    ctx = Context(run_id="reliability_run", config={}, registry=registry)
    tool = ctx.get_capability("flaky")

    # TEST A: Successful Retry
    print("\n[TEST A] Successful Retry (fail twice, succeed on 3rd)...")
    res = tool.invoke({"cmd": "fail_twice"})
    print(f"Final Result: {res.result}")
    
    # Check logs for retries
    logs = ctx._tool_logs
    # There should be only ONE log entry for the call, but it should have taken longer 
    # and we should have seen the prints from the tool.
    print(f"Log Status: {logs[-1]['status']}")
    assert logs[-1]["status"] == ActionStatus.SUCCESS

    # TEST B: Circuit Breaker
    print("\n[TEST B] Circuit Breaker (force multiple failures)...")
    # Reset attempts for a clean test
    tool._capability.attempts = 0 
    
    # We set failure_threshold to 5 in tool_api.py. 
    # Let's fail it 5 times.
    for i in range(5):
        try:
            print(f"Call {i+1}...")
            tool.invoke({"cmd": "fail_always"})
        except Exception:
            pass
    
    print("\nChecking if circuit is open for 6th call...")
    try:
        tool.invoke({"cmd": "fail_always"})
    except Exception as e:
        print(f"Caught expected error: {e}")
        assert "Circuit is OPEN" in str(e)
        assert logs[-1]["status"] == ActionStatus.CIRCUIT_OPEN

    # RESET CIRCUIT for next test
    tool._circuit_open = False
    tool._consecutive_failures = 0

    # TEST C: Failure Semantics (Deterministic)
    print("\n[TEST C] Failure Semantics (Deterministic Error)...")
    try:
        tool.invoke({"cmd": "deterministic_fail"})
    except Exception:
        pass
    print(f"Log Status for Deterministic Fail: {logs[-1]['status']}")
    assert logs[-1]["status"] == ActionStatus.PLAN_INVALID

    print("\n>>> ALL RELIABILITY TESTS PASSED!")

if __name__ == "__main__":
    test_reliability()
