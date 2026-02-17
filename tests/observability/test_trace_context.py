"""
Unit tests for trace context managers.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from lego_framework.observability.trace_context import TraceContext, SpanContext


class TestTraceContext:
    """Test suite for TraceContext."""
    
    @patch('lego_framework.observability.trace_context.get_langfuse_client')
    def test_trace_context_success(self, mock_get_client):
        """Test TraceContext creates and ends trace successfully."""
        mock_client = MagicMock()
        mock_trace = MagicMock()
        mock_client.start_trace.return_value = mock_trace
        mock_get_client.return_value = mock_client
        
        with TraceContext("Test Trace", session_id="123") as trace:
            assert trace is mock_trace
        
        mock_client.start_trace.assert_called_once()
        mock_trace.update.assert_called_once()
    
    @patch('lego_framework.observability.trace_context.get_langfuse_client')
    def test_trace_context_with_error(self, mock_get_client):
        """Test TraceContext captures errors."""
        mock_client = MagicMock()
        mock_trace = MagicMock()
        mock_client.start_trace.return_value = mock_trace
        mock_get_client.return_value = mock_client
        
        with pytest.raises(ValueError):
            with TraceContext("Test Trace") as trace:
                raise ValueError("Test error")
        
        # Verify error was captured in metadata
        call_args = mock_trace.update.call_args
        assert call_args[1]["level"] == "ERROR"


class TestSpanContext:
    """Test suite for SpanContext."""
    
    @patch('lego_framework.observability.trace_context.get_langfuse_client')
    def test_span_context_success(self, mock_get_client):
        """Test SpanContext creates and ends span successfully."""
        mock_client = MagicMock()
        mock_span = MagicMock()
        mock_client.start_span.return_value = mock_span
        mock_get_client.return_value = mock_client
        
        with SpanContext("Test Span", input={"key": "value"}) as span_ctx:
            span_ctx.set_output({"result": "success"})
        
        mock_client.start_span.assert_called_once()
        mock_client.end_span.assert_called_once()
    
    @patch('lego_framework.observability.trace_context.get_langfuse_client')
    def test_span_context_with_error(self, mock_get_client):
        """Test SpanContext captures errors."""
        mock_client = MagicMock()
        mock_span = MagicMock()
        mock_client.start_span.return_value = mock_span
        mock_get_client.return_value = mock_client
        
        with pytest.raises(RuntimeError):
            with SpanContext("Test Span") as span_ctx:
                raise RuntimeError("Test error")
        
        # Verify error was captured
        call_args = mock_client.end_span.call_args
        assert call_args[1]["level"] == "ERROR"
    
    @patch('lego_framework.observability.trace_context.get_langfuse_client')
    def test_span_context_add_metadata(self, mock_get_client):
        """Test adding metadata to span."""
        mock_client = MagicMock()
        mock_span = MagicMock()
        mock_client.start_span.return_value = mock_span
        mock_get_client.return_value = mock_client
        
        with SpanContext("Test Span") as span_ctx:
            span_ctx.add_metadata("key1", "value1")
            span_ctx.add_metadata("key2", "value2")
        
        # Verify metadata was added
        call_args = mock_client.end_span.call_args
        metadata = call_args[1]["metadata"]
        assert "key1" in metadata
        assert "key2" in metadata


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
