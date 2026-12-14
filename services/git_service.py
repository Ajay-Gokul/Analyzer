"""Safe, read-only access to local Git history."""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

FIELD_SEPARATOR = "\x1f"


def inspect_repository(
    repository_path: str | None,
    incident_start: datetime | None = None,
    incident_end: datetime | None = None,
    commit_limit: int = 20,
) -> dict[str, Any]:
    """Return recent Git metadata without changing repository contents."""
    if not repository_path:
        return _unavailable("No Git repository path was provided")

    path = Path(repository_path).expanduser()
    if not path.is_dir():
        return _unavailable("The supplied Git repository path does not exist")

    try:
        root = _run_git(path, "rev-parse", "--show-toplevel").strip()
    except RuntimeError as exc:
        return _unavailable(str(exc))

    try:
        raw_commits = _run_git(
            path,
            "log",
            f"-n{max(1, min(commit_limit, 100))}",
            "--date=iso-strict",
            f"--format=%H{FIELD_SEPARATOR}%aI{FIELD_SEPARATOR}%an{FIELD_SEPARATOR}%s",
        )
    except RuntimeError as exc:
        return _unavailable(str(exc), root)

    commits = []
    for line in raw_commits.splitlines():
        parts = line.split(FIELD_SEPARATOR, maxsplit=3)
        if len(parts) != 4:
            continue
        commit_hash, timestamp, author, message = parts
        commits.append(
            {
                "hash": commit_hash,
                "timestamp": timestamp,
                "author": author,
                "message": message,
                "changed_files": _changed_files(path, commit_hash),
                "near_incident": _is_near_incident(timestamp, incident_start, incident_end),
            }
        )

    return {
        "available": True,
        "repository_path": root,
        "commits": commits,
        "relevant_commits": [commit for commit in commits if commit["near_incident"]],
        "error": None,
    }


def _changed_files(repository_path: Path, commit_hash: str) -> list[str]:
    try:
        output = _run_git(
            repository_path,
            "show",
            "--format=",
            "--name-only",
            "--no-renames",
            commit_hash,
        )
    except RuntimeError:
        return []
    return [line.strip() for line in output.splitlines() if line.strip()]


def _run_git(repository_path: Path, *arguments: str) -> str:
    command = ["git", "-C", str(repository_path), *arguments]
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Git command could not be completed: {exc}") from exc
    return result.stdout


def _is_near_incident(
    timestamp: str,
    incident_start: datetime | None,
    incident_end: datetime | None,
) -> bool:
    if incident_start is None and incident_end is None:
        return False
    try:
        commit_time = datetime.fromisoformat(timestamp)
    except ValueError:
        return False
    if incident_start and commit_time < incident_start.astimezone(commit_time.tzinfo):
        return False
    if incident_end and commit_time > incident_end.astimezone(commit_time.tzinfo):
        return False
    return True


def _unavailable(error: str, repository_path: str | None = None) -> dict[str, Any]:
    return {
        "available": False,
        "repository_path": repository_path,
        "commits": [],
        "relevant_commits": [],
        "error": error,
    }
