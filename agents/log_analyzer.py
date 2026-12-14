"""Agent wrapper for deterministic log analysis."""

from __future__ import annotations

from typing import Any

from services.log_service import analyze_log_entries, parse_log_content


def run_log_analysis(content: str, file_name: str = "") -> dict[str, Any]:
    """Parse and analyze uploaded log content without using an LLM."""
    entries, parse_errors = parse_log_content(content, file_name)
    analysis = analyze_log_entries(entries)
    analysis["parse_errors"] = parse_errors
    analysis["entries"] = entries
    return analysis
