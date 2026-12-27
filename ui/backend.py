"""Thin C-module adapter to A's public analysis entry point.

The UI must consume A's nine-field result rather than reimplement risk rules.
The import is lazy so a backend problem can be shown as a safe error instead of
preventing the Streamlit page from loading.
"""
from __future__ import annotations

from typing import Any


def analyze_text(text: str) -> dict[str, Any]:
    """Run A's analyze_message(text) and return its nine-field dictionary."""
    from agent import analyze_message

    result = analyze_message(text)
    if hasattr(result, "to_dict"):
        return result.to_dict()
    if isinstance(result, dict):
        return result
    raise TypeError("analyze_message must return a dict or expose to_dict()")
