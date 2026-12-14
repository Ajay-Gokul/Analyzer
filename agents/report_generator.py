"""Deterministic Markdown incident report generation."""

from __future__ import annotations

from typing import Any


def generate_report(state: dict[str, Any]) -> str:
    """Generate the required incident report from structured workflow state."""
    analysis = state.get("log_analysis", {})
    investigation = state.get("investigation", {})
    git_result = state.get("git_investigation", {})
    recurring_errors = analysis.get("recurring_errors", [])
    hypotheses = investigation.get("hypotheses", [])

    lines = [
        "# Incident Report",
        "",
        "## 1. Incident Summary",
        investigation.get("incident_summary", "No incident summary available."),
        "",
        "## 2. Severity Classification",
        investigation.get("severity", "unknown"),
        "",
        "## 3. Affected Services",
        _list_values(analysis.get("affected_services", []), "No services identified."),
        "",
        "## 4. Total Log Entries",
        str(analysis.get("total_entries", 0)),
        "",
        "## 5. Total Errors and Warnings",
        f"Errors: {analysis.get('total_errors', 0)}; Warnings: {analysis.get('total_warnings', 0)}",
        "",
        "## 6. Dominant Error Patterns",
        _patterns(recurring_errors),
        "",
        "## 7. Possible Root Causes",
        _hypotheses(hypotheses),
        "",
        "## 8. Evidence Supporting Each Hypothesis",
        _hypothesis_evidence(hypotheses),
        "",
        "## 9. Relevant Git Changes",
        _git_changes(git_result),
        "",
        "## 10. Recommended Troubleshooting Steps",
        _bullets(investigation.get("recommended_steps", []), "No troubleshooting steps available."),
        "",
        "## 11. Confidence Assessment",
        investigation.get("confidence_assessment", "No confidence assessment available."),
        "",
        "## 12. Suggested Next Actions",
        _bullets(investigation.get("next_actions", []), "No next actions available."),
        "",
    ]
    return "\n".join(lines)


def _list_values(values: list[dict[str, Any]], empty: str) -> str:
    return _bullets([f"{item['value']} ({item['count']})" for item in values], empty)


def _patterns(patterns: list[dict[str, Any]]) -> str:
    return _bullets([f"{item['pattern']} ({item['count']})" for item in patterns], "No recurring errors identified.")


def _hypotheses(hypotheses: list[dict[str, Any]]) -> str:
    return _bullets(
        [f"{item.get('title', 'Unnamed hypothesis')} [{item.get('status', 'hypothesis')}]" for item in hypotheses],
        "No root-cause hypotheses available.",
    )


def _hypothesis_evidence(hypotheses: list[dict[str, Any]]) -> str:
    evidence = []
    for item in hypotheses:
        title = item.get("title", "Unnamed hypothesis")
        evidence.extend(f"{title}: {item['evidence_item']}" for item in _evidence_items(item))
    return _bullets(evidence, "No hypothesis evidence available.")


def _evidence_items(hypothesis: dict[str, Any]) -> list[dict[str, str]]:
    return [{"evidence_item": str(value)} for value in hypothesis.get("evidence", [])]


def _git_changes(git_result: dict[str, Any]) -> str:
    if not git_result.get("available"):
        return git_result.get("error", "Git investigation was not run.")
    commits = git_result.get("relevant_commits", [])
    return _bullets(
        [f"{commit['hash'][:8]} {commit['message']} ({', '.join(commit['changed_files']) or 'no changed files listed'})" for commit in commits],
        "No commits were identified in the incident window.",
    )


def _bullets(values: list[str], empty: str) -> str:
    return "\n".join(f"- {value}" for value in values) if values else empty
