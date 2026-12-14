"""Workflow-facing wrapper for safe local Git investigation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from services.git_service import inspect_repository


def run_git_investigation(
    repository_path: str | None,
    incident_start: datetime | None = None,
    incident_end: datetime | None = None,
) -> dict[str, Any]:
    """Inspect local Git history and return correlations as non-confirmed hypotheses."""
    result = inspect_repository(repository_path, incident_start, incident_end)
    if not result["available"]:
        return result

    for commit in result["commits"]:
        commit["relationship"] = (
            "Possible correlation only; commit timing does not confirm causation."
            if commit["near_incident"]
            else "No incident-time correlation identified."
        )
    return result
