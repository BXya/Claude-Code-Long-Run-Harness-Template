from types import SimpleNamespace

from harness import git_state


def test_commit_if_configured_restages_current_status_with_classifier(monkeypatch):
    calls = []

    def fake_status_paths():
        return [
            "src/app.py",
            "state/eval.latest.json",
            "tests/test_app.py",
        ]

    def fake_run_command(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def fake_git(args):
        return SimpleNamespace(returncode=0, stdout="abc123\n", stderr="")

    def classify(path):
        return "agent_write" if path.startswith(("src/", "tests/")) else "orchestrator_state"

    monkeypatch.setattr(git_state, "status_paths", fake_status_paths)
    monkeypatch.setattr(git_state, "run_command", fake_run_command)
    monkeypatch.setattr(git_state, "git", fake_git)

    commit, committed = git_state.commit_if_configured(
        {"commit_on_pass": True},
        7,
        classifier=classify,
    )

    assert commit == "abc123"
    assert committed == ["src/app.py", "tests/test_app.py"]
    assert calls[0] == ["git", "add", "--", *committed]
    assert calls[1] == ["git", "commit", "-m", "harness iteration 7", "--", *committed]


def test_commit_if_configured_skips_when_disabled(monkeypatch):
    monkeypatch.setattr(git_state, "status_paths", lambda: ["src/app.py"])
    commit, committed = git_state.commit_if_configured({"commit_on_pass": False}, 1)
    assert commit is None
    assert committed == []


def test_commit_if_configured_skips_when_no_agent_files(monkeypatch):
    monkeypatch.setattr(git_state, "status_paths", lambda: ["state/eval.latest.json"])
    commit, committed = git_state.commit_if_configured(
        {"commit_on_pass": True},
        1,
        classifier=lambda path: "orchestrator_state",
    )
    assert commit is None
    assert committed == []
