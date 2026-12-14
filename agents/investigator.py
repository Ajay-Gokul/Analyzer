"""Evidence-constrained incident investigation using a local Ollama model."""

from __future__ import annotations

import json
from typing import Any, Protocol

from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

DEFAULT_MODEL = "qwen2.5:3b"


class RootCauseHypothesis(BaseModel):
    title: str
    status: str = Field(description="hypothesis, observation, or confirmed")
    evidence: list[str]
    reasoning: str
    confidence: str


class InvestigationResult(BaseModel):
    incident_summary: str
    severity: str
    observations: list[str]
    hypotheses: list[RootCauseHypothesis]
    recommended_steps: list[str]
    confidence_assessment: str
    next_actions: list[str]


class StructuredInvoker(Protocol):
    def invoke(self, prompt: str) -> Any:
        """Invoke a model with a text prompt."""


def run_investigation(
    analysis: dict[str, Any],
    model_name: str = DEFAULT_MODEL,
    llm: StructuredInvoker | None = None,
) -> dict[str, Any]:
    """Investigate structured log evidence without allowing unsupported facts."""
    if llm is None:
        llm = ChatOllama(model=model_name, temperature=0).with_structured_output(
            InvestigationResult
        )

    prompt = _build_prompt(analysis)
    try:
        result = llm.invoke(prompt)
        return _validate_result(result).model_dump()
    except Exception as exc:
        return _fallback_result(analysis, str(exc))


def _build_prompt(analysis: dict[str, Any]) -> str:
    evidence = {
        "total_entries": analysis.get("total_entries", 0),
        "severity_counts": analysis.get("severity_counts", {}),
        "total_errors": analysis.get("total_errors", 0),
        "total_warnings": analysis.get("total_warnings", 0),
        "recurring_errors": analysis.get("recurring_errors", []),
        "affected_services": analysis.get("affected_services", []),
        "affected_endpoints": analysis.get("affected_endpoints", []),
        "unusual_patterns": analysis.get("unusual_patterns", []),
    }
    return f"""You are an incident investigator for a local engineering operations tool.
Use only the supplied deterministic log analysis as evidence.
Never invent log entries, metrics, deployments, Git changes, or remediation results.
Separate direct observations from hypotheses. Root causes must remain hypotheses unless
this evidence directly proves them. Use confidence values of low, medium, or high and
explain the reason. Recommend only non-destructive troubleshooting steps.

Return the requested structured incident investigation.

Deterministic log analysis:
{json.dumps(evidence, indent=2)}
"""


def _validate_result(result: Any) -> InvestigationResult:
    if isinstance(result, InvestigationResult):
        return result
    if isinstance(result, dict):
        return InvestigationResult.model_validate(result)
    if hasattr(result, "content") and isinstance(result.content, dict):
        return InvestigationResult.model_validate(result.content)
    raise ValueError("The model returned an unsupported structured result")


def _fallback_result(analysis: dict[str, Any], error: str) -> dict[str, Any]:
    recurring_errors = analysis.get("recurring_errors", [])
    dominant = recurring_errors[0]["pattern"] if recurring_errors else "No dominant error pattern detected"
    return InvestigationResult(
        incident_summary=(
            f"The log analysis contains {analysis.get('total_errors', 0)} errors and "
            f"{analysis.get('total_warnings', 0)} warnings."
        ),
        severity=_severity_from_analysis(analysis),
        observations=[
            f"Dominant recurring error pattern: {dominant}.",
            "AI interpretation was unavailable; this result contains deterministic observations only.",
        ],
        hypotheses=[],
        recommended_steps=[
            "Review the affected service and endpoint telemetry outside this POC.",
            "Inspect the underlying dependency health before taking remediation action.",
        ],
        confidence_assessment=f"AI investigation unavailable: {error}",
        next_actions=["Retry the investigation after confirming the local Ollama service is running."],
    ).model_dump()


def _severity_from_analysis(analysis: dict[str, Any]) -> str:
    if analysis.get("total_errors", 0) > 0:
        return "high" if analysis.get("total_errors", 0) >= 5 else "medium"
    if analysis.get("total_warnings", 0) > 0:
        return "low"
    return "informational"
