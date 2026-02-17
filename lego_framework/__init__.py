"""
Lego Framework - Core AI Agent Framework

A modular, production-grade framework for building agentic AI applications.
"""

from lego_framework.core.registry import Registry
from lego_framework.core.context import Context
from lego_framework.core.base_agent import AgentContract
from lego_framework.core.base_capability import BaseCapability, ICapability

__all__ = [
    "Registry",
    "Context",
    "AgentContract",
    "BaseCapability",
    "ICapability",
]

__version__ = "1.0.0"



