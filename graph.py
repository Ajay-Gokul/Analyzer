"""LangGraph orchestration for the sequential AIOps investigation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from agents.git_investigator import run_git_investigation
from agents.investigator import run_investigation
from agents.log_analyzer import run_log_analysis
from agents.report_generator import generate_report


class AIOpsState(TypedDict, total=False):
    log_content: str
    log_file_name: str
    repository_path: str | None
    log_analysis: dict[str, Any]
    investigation: dict[str, Any]
    git_investigation: dict[str, Any]
    report: str
    errors: list[str]


def log_analyzer_node(state: AIOpsState) -> dict[str, Any]:
    return {"log_analysis": run_log_analysis(state.get("log_content", ""), state.get("log_file_name", ""))}


def incident_investigator_node(state: AIOpsState) -> dict[str, Any]:
    return {"investigation": run_investigation(state.get("log_analysis", {}))}


def git_investigation_node(state: AIOpsState) -> dict[str, Any]:
    start, end = _incident_window(state.get("log_analysis", {}).get("entries", []))
    return {
        "git_investigation": run_git_investigation(
            state.get("repository_path"),
            incident_start=start,
            incident_end=end,
        )
    }


def report_generator_node(state: AIOpsState) -> dict[str, Any]:
    return {"report": generate_report(state)}


def build_graph():
    workflow = StateGraph(AIOpsState)
    workflow.add_node("log_analyzer", log_analyzer_node)
    workflow.add_node("incident_investigator", incident_investigator_node)
    workflow.add_node("git_investigation", git_investigation_node)
    workflow.add_node("report_generator", report_generator_node)
    workflow.add_edge(START, "log_analyzer")
    workflow.add_edge("log_analyzer", "incident_investigator")
    workflow.add_edge("incident_investigator", "git_investigation")
    workflow.add_edge("git_investigation", "report_generator")
    workflow.add_edge("report_generator", END)
    return workflow.compile()


def _incident_window(entries: list[dict[str, Any]]) -> tuple[datetime | None, datetime | None]:
    timestamps = []
    for entry in entries:
        try:
            timestamp = datetime.strptime(entry["timestamp"], "%Y-%m-%d %H:%M:%S")
            timestamps.append(timestamp.replace(tzinfo=timezone.utc))
        except (KeyError, TypeError, ValueError):
            continue
    return (min(timestamps), max(timestamps)) if timestamps else (None, None)
