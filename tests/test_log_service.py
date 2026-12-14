from pathlib import Path

from agents.log_analyzer import run_log_analysis
from services.log_service import parse_log_content


SAMPLE_LOG = Path("data/sample_logs.txt").read_text(encoding="utf-8")


def test_sample_logs_have_deterministic_counts() -> None:
    analysis = run_log_analysis(SAMPLE_LOG, "sample_logs.txt")

    assert analysis["total_entries"] == 10
    assert analysis["total_errors"] == 6
    assert analysis["total_warnings"] == 2
    assert analysis["severity_counts"] == {
        "INFO": 2,
        "WARN": 2,
        "ERROR": 6,
        "FATAL": 0,
    }
    assert analysis["recurring_errors"][0] == {
        "pattern": "payment api failed: connection timeout",
        "count": 5,
    }
    assert analysis["parse_errors"] == []
    assert "At least three errors occurred within a five-minute interval" in analysis[
        "unusual_patterns"
    ]


def test_json_records_and_parse_errors_are_retained() -> None:
    content = '[{"timestamp": "2026-12-14 10:30:01", "level": "ERROR", "message": "Timeout", "service": "payments", "endpoint": "/pay"}]'

    entries, errors = parse_log_content(content, "incident.json")

    assert errors == []
    assert entries[0]["severity"] == "ERROR"
    assert entries[0]["service"] == "payments"
    assert entries[0]["endpoint"] == "/pay"


def test_malformed_text_is_reported_without_crashing() -> None:
    analysis = run_log_analysis("not a supported log line\n", "incident.txt")

    assert analysis["total_entries"] == 1
    assert analysis["parse_error_count"] == 1
    assert analysis["parse_errors"] == ["Line 1 does not match the supported text format"]
