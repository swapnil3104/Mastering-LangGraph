"""Shared pytest fixtures for Mastering LangGraph tests."""

from __future__ import annotations

import uuid
from typing import Any

import pytest


@pytest.fixture
def thread_config() -> dict[str, Any]:
    """Return a unique LangGraph RunnableConfig scoped to an isolated thread."""
    return {"configurable": {"thread_id": f"test-{uuid.uuid4().hex}"}}


@pytest.fixture
def make_thread_config():
    """Factory fixture returning isolated thread configs for multi-user tests."""

    def _factory(prefix: str = "thread") -> dict[str, Any]:
        return {"configurable": {"thread_id": f"{prefix}-{uuid.uuid4().hex}"}}

    return _factory
