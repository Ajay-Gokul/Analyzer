from pathlib import Path

import graph


class FakeInvestigator:
    def __call__(self, analysis):
        return {
            "incident_summary": "Test incident",
            "severity": "medium",
            "observations": ["A timeout was observed."],
            "hypotheses": [],
            "recommended_steps": ["Inspect dependency health."],
            "confidence_assessment": "Medium",
            "next_actions": ["Review metrics."],
        }


def test_graph_runs_nodes_in_order_without_live_llm(monkeypatch) -> None:
    monkeypatch.setattr(graph, "run_investigation", FakeInvestigator())
    monkeypatch.setattr(
        graph,
        "run_git_investigation",
        lambda repository_path, incident_start=None, incident_end=None: {
            "available": False,
            "error": "No Git repository path was provided",
            "commits": [],
            "relevant_commits": [],
        },
    )
    workflow = graph.build_graph()
    initial_state = {
        "log_content": Path("data/sample_logs.txt").read_text(encoding="utf-8"),
        "log_file_name": "sample_logs.txt",
        "repository_path": None,
    }

    result = workflow.invoke(initial_state)

    assert result["log_analysis"]["total_entries"] == 10
    assert result["investigation"]["severity"] == "medium"
    assert result["git_investigation"]["available"] is False
    assert "## 12. Suggested Next Actions" in result["report"]
