"""
Unit tests for Langfuse client.
"""

import pytest
import os
from unittest.mock import Mock, patch, MagicMock
from lego_framework.observability.langfuse_client import LangfuseClient, get_langfuse_client


class TestLangfuseClient:
    """Test suite for LangfuseClient."""
    
    def test_singleton_pattern(self):
        """Test that LangfuseClient follows singleton pattern."""
        client1 = LangfuseClient()
        client2 = LangfuseClient()
        assert client1 is client2
    
    def test_get_langfuse_client(self):
        """Test get_langfuse_client returns singleton."""
        client1 = get_langfuse_client()
        client2 = get_langfuse_client()
        assert client1 is client2
    
    @patch.dict(os.environ, {"LANGFUSE_ENABLED": "false"})
    def test_disabled_client(self):
        """Test client is disabled when LANGFUSE_ENABLED=false."""
        # Reset singleton
        LangfuseClient._instance = None
        LangfuseClient._initialized = False
        
        client = LangfuseClient()
        assert client.enabled is False
        assert client.client is None
    
    @patch.dict(os.environ, {
        "LANGFUSE_ENABLED": "true",
        "LANGFUSE_PUBLIC_KEY": "pk-test",
        "LANGFUSE_SECRET_KEY": "sk-test",
        "LANGFUSE_HOST": "http://localhost:3000"
    })
    @patch('lego_framework.observability.langfuse_client.Langfuse')
    def test_enabled_client(self, mock_langfuse):
        """Test client is enabled with proper credentials."""
        # Reset singleton
        LangfuseClient._instance = None
        LangfuseClient._initialized = False
        
        client = LangfuseClient()
        assert client.enabled is True
        mock_langfuse.assert_called_once_with(
            public_key="pk-test",
            secret_key="sk-test",
            host="http://localhost:3000"
        )
    
    @patch.dict(os.environ, {"LANGFUSE_ENABLED": "true"})
    def test_missing_credentials(self):
        """Test client is disabled when credentials are missing."""
        # Reset singleton
        LangfuseClient._instance = None
        LangfuseClient._initialized = False
        
        # Remove credentials
        os.environ.pop("LANGFUSE_PUBLIC_KEY", None)
        os.environ.pop("LANGFUSE_SECRET_KEY", None)
        
        client = LangfuseClient()
        assert client.enabled is False
    
    def test_start_trace_when_disabled(self):
        """Test start_trace returns None when client is disabled."""
        client = LangfuseClient()
        client.enabled = False
        
        trace = client.start_trace("Test Trace")
        assert trace is None
    
    @patch.dict(os.environ, {
        "LANGFUSE_ENABLED": "true",
        "LANGFUSE_PUBLIC_KEY": "pk-test",
        "LANGFUSE_SECRET_KEY": "sk-test"
    })
    @patch('lego_framework.observability.langfuse_client.Langfuse')
    def test_start_trace_when_enabled(self, mock_langfuse):
        """Test start_trace creates trace when enabled."""
        # Reset singleton
        LangfuseClient._instance = None
        LangfuseClient._initialized = False
        
        mock_client = MagicMock()
        mock_trace = MagicMock()
        mock_client.trace.return_value = mock_trace
        mock_langfuse.return_value = mock_client
        
        client = LangfuseClient()
        trace = client.start_trace(
            "Test Trace",
            session_id="session-123",
            metadata={"key": "value"}
        )
        
        assert trace is mock_trace
        mock_client.trace.assert_called_once()
    
    def test_flush_when_disabled(self):
        """Test flush does nothing when client is disabled."""
        client = LangfuseClient()
        client.enabled = False
        
        # Should not raise an error
        client.flush()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
