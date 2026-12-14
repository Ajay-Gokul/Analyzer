from agents.report_generator import generate_report


def test_report_contains_all_required_sections() -> None:
    report = generate_report(
        {
            "log_analysis": {
                "total_entries": 10,
                "total_errors": 6,
                "total_warnings": 2,
                "recurring_errors": [{"pattern": "connection timeout", "count": 5}],
                "affected_services": [],
            },
            "investigation": {
                "incident_summary": "Payment failures were observed.",
                "severity": "high",
                "hypotheses": [
                    {
                        "title": "Connection pool exhaustion",
                        "status": "hypothesis",
                        "evidence": ["Repeated connection timeouts"],
                    }
                ],
                "recommended_steps": ["Inspect pool metrics."],
                "confidence_assessment": "Medium",
                "next_actions": ["Review database health."],
            },
            "git_investigation": {"available": False, "error": "No repository provided"},
        }
    )

    for section in (
        "Incident Summary",
        "Severity Classification",
        "Affected Services",
        "Total Log Entries",
        "Total Errors and Warnings",
        "Dominant Error Patterns",
        "Possible Root Causes",
        "Evidence Supporting Each Hypothesis",
        "Relevant Git Changes",
        "Recommended Troubleshooting Steps",
        "Confidence Assessment",
        "Suggested Next Actions",
    ):
        assert section in report