import subprocess
from datetime import datetime, timezone

from agents.git_investigator import run_git_investigation
from services.git_service import inspect_repository


def test_missing_repository_is_handled_gracefully(tmp_path) -> None:
    result = inspect_repository(str(tmp_path / "missing-repository"))

    assert result["available"] is False
    assert result["commits"] == []
    assert "does not exist" in result["error"]


def test_repository_history_and_changed_files_are_read(tmp_path) -> None:
    repository = tmp_path / "repo"
    repository.mkdir()
    _run(repository, "init")
    _run(repository, "config", "user.email", "test@example.com")
    _run(repository, "config", "user.name", "Test User")
    (repository / "payment.py").write_text("timeout = True\n", encoding="utf-8")
    _run(repository, "add", "payment.py")
    _run(repository, "commit", "-m", "Investigate payment timeout")

    result = run_git_investigation(
        str(repository),
        incident_start=datetime(2020, 1, 1, tzinfo=timezone.utc),
        incident_end=datetime(2030, 1, 1, tzinfo=timezone.utc),
    )

    assert result["available"] is True
    assert len(result["commits"]) == 1
    assert result["commits"][0]["message"] == "Investigate payment timeout"
    assert result["commits"][0]["changed_files"] == ["payment.py"]
    assert result["commits"][0]["near_incident"] is True
    assert "Possible correlation only" in result["commits"][0]["relationship"]


def _run(repository, *arguments: str) -> None:
    subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        capture_output=True,
        text=True,
    )
