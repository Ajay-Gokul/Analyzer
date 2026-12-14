from agents.investigator import run_investigation


class FakeStructuredModel:
    def invoke(self, prompt: str) -> dict:
        assert "Never invent log entries" in prompt
        return {
            "incident_summary": "Repeated payment timeouts were observed.",
            "severity": "high",
            "observations": ["Five payment timeout errors were recorded."],
            "hypotheses": [
                {
                    "title": "Database connection pool exhaustion",
                    "status": "hypothesis",
                    "evidence": ["Connection timeout errors recurred five times."],
                    "reasoning": "The repeated connection failures are consistent with pool pressure.",
                    "confidence": "medium",
                }
            ],
            "recommended_steps": ["Inspect database pool utilization."],
            "confidence_assessment": "Medium because pool exhaustion is not directly confirmed.",
            "next_actions": ["Check database connection metrics."],
        }


def sample_analysis() -> dict:
    return {
        "total_entries": 10,
        "total_errors": 6,
        "total_warnings": 2,
        "severity_counts": {"INFO": 2, "WARN": 2, "ERROR": 6, "FATAL": 0},
        "recurring_errors": [{"pattern": "payment api failed: connection timeout", "count": 5}],
        "unusual_patterns": ["At least three errors occurred within a five-minute interval"],
    }


def test_investigation_validates_structured_model_output() -> None:
    result = run_investigation(sample_analysis(), llm=FakeStructuredModel())

    assert result["severity"] == "high"
    assert result["hypotheses"][0]["status"] == "hypothesis"
    assert result["hypotheses"][0]["confidence"] == "medium"


def test_investigation_falls_back_without_inventing_hypotheses() -> None:
    class FailingModel:
        def invoke(self, prompt: str) -> dict:
            raise RuntimeError("Ollama unavailable")

    result = run_investigation(sample_analysis(), llm=FailingModel())

    assert result["hypotheses"] == []
    assert result["severity"] == "high"
    assert "Ollama unavailable" in result["confidence_assessment"]
