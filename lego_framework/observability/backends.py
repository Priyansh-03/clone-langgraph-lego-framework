"""
Tracing backends for the Lego Framework.
"""
import abc
import json
import logging
import os
import time
import uuid
from typing import Any, Dict, Optional, List
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class BaseTraceBackend(abc.ABC):
    """Abstract base class for tracing backends."""

    @abc.abstractmethod
    def start_trace(self, name: str, **kwargs) -> Any:
        pass

    @abc.abstractmethod
    def flush(self):
        pass

class LangfuseBackend(BaseTraceBackend):
    """Backend for Langfuse."""

    def __init__(self, client):
        self.client = client

    def start_trace(self, name: str, **kwargs) -> Any:
        return self.client.trace(name=name, **kwargs)

    def flush(self):
        self.client.flush()

class LocalTrace:
    """Local implementation of a Trace."""
    def __init__(self, backend, name: str, **kwargs):
        self.backend = backend
        self.id = kwargs.get("id", str(uuid.uuid4()))
        self.name = name
        self.metadata = kwargs.get("metadata", {})
        self.tags = kwargs.get("tags", [])
        self.input = kwargs.get("input")
        self.start_time = time.time()
        
        self.backend._write("trace_create", {
            "id": self.id,
            "name": self.name,
            "metadata": self.metadata,
            "tags": self.tags,
            "input": self.input,
            "start_time": self.start_time
        })

    def span(self, name: str, **kwargs) -> 'LocalSpan':
        return LocalSpan(self.backend, trace_id=self.id, parent_id=None, name=name, **kwargs)

    def generation(self, name: str, **kwargs) -> 'LocalGeneration':
        return LocalGeneration(self.backend, trace_id=self.id, parent_id=None, name=name, **kwargs)

    def update(self, **kwargs):
        self.backend._write("trace_update", {
            "id": self.id,
            **kwargs
        })

class LocalSpan:
    """Local implementation of a Span."""
    def __init__(self, backend, trace_id: str, parent_id: Optional[str], name: str, **kwargs):
        self.backend = backend
        self.id = str(uuid.uuid4())
        self.trace_id = trace_id
        self.parent_id = parent_id
        self.name = name
        self.start_time = time.time()
        self.metadata = kwargs.get("metadata", {})
        
        self.backend._write("span_create", {
            "id": self.id,
            "trace_id": self.trace_id,
            "parent_id": self.parent_id,
            "name": self.name,
            "start_time": self.start_time,
            "input": kwargs.get("input"),
            "metadata": self.metadata
        })

    def span(self, name: str, **kwargs) -> 'LocalSpan':
        return LocalSpan(self.backend, trace_id=self.trace_id, parent_id=self.id, name=name, **kwargs)

    def generation(self, name: str, **kwargs) -> 'LocalGeneration':
        return LocalGeneration(self.backend, trace_id=self.trace_id, parent_id=self.id, name=name, **kwargs)

    def end(self, **kwargs):
        duration = time.time() - self.start_time
        self.backend._write("span_end", {
            "id": self.id,
            "trace_id": self.trace_id,
            "duration": duration,
            **kwargs
        })

class LocalGeneration:
    """Local implementation of a Generation."""
    def __init__(self, backend, trace_id: str, parent_id: Optional[str], name: str, **kwargs):
        self.backend = backend
        self.id = str(uuid.uuid4())
        self.trace_id = trace_id
        self.parent_id = parent_id
        self.name = name
        
        # Use passed start_time or current time
        passed_start = kwargs.get("start_time")
        if passed_start:
            if hasattr(passed_start, "timestamp"):
                self.start_time = passed_start.timestamp()
            else:
                self.start_time = float(passed_start)
        else:
            self.start_time = time.time()
        
        self.backend._write("generation_create", {
            "id": self.id,
            "trace_id": self.trace_id,
            "parent_id": self.parent_id,
            "name": self.name,
            "start_time": self.start_time,
            "model": kwargs.get("model"),
            "model_parameters": kwargs.get("model_parameters"),
            "input": kwargs.get("input"),
            "metadata": kwargs.get("metadata", {})
        })
        
        # If output is already provided (synchronous generation), log end immediately
        if "output" in kwargs:
             passed_end = kwargs.get("end_time")
             self.end(output=kwargs["output"], usage=kwargs.get("usage"), end_time=passed_end)

    def end(self, **kwargs):
        passed_end = kwargs.get("end_time")
        if passed_end:
            if hasattr(passed_end, "timestamp"):
                end_ts = passed_end.timestamp()
            else:
                end_ts = float(passed_end)
            duration = end_ts - self.start_time
        else:
            duration = time.time() - self.start_time
            
        self.backend._write("generation_end", {
            "id": self.id,
            "trace_id": self.trace_id,
            "duration": duration,
            **{k: v for k, v in kwargs.items() if k != "end_time"}
        })
    
    def update(self, **kwargs):
        self.backend._write("generation_update", {
            "id": self.id,
            **kwargs
        })

class LocalBackend(BaseTraceBackend):
    """Backend that logs traces to a local JSONL file."""

    def __init__(self, log_dir: str = "data/traces"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        # One file per day to correspond to a "session" roughly, or just append
        self.log_file = self.log_dir / f"trace.jsonl" 
        self._buffer = []
        logger.info(f"Local tracing enabled. Writing to {self.log_file}")

    def _write(self, event_type: str, data: Dict[str, Any]):
        # Helper to make data JSON serializable
        def json_serializable(obj):
            if isinstance(obj, (datetime,)):
                return obj.isoformat()
            return str(obj)

        processed_data = {}
        for k, v in data.items():
            if isinstance(v, (datetime,)):
                processed_data[k] = v.isoformat()
            elif hasattr(v, 'model_dump'): # Pydantic
                processed_data[k] = v.model_dump()
            else:
                processed_data[k] = v

        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            **processed_data
        }
        # Append immediately for now to ensure persistence on crash
        try:
            with open(self.log_file, "a") as f:
                f.write(json.dumps(entry, default=json_serializable) + "\n")
        except Exception as e:
            logger.error(f"Failed to write trace: {e}")

    def start_trace(self, name: str, **kwargs) -> Any:
        return LocalTrace(self, name, **kwargs)

    def flush(self):
        pass
