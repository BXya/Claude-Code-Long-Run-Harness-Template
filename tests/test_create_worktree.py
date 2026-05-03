import importlib.util
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "create-worktree.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("create_worktree", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_slug_normalizes_unsafe_characters():
    module = _load_module()
    assert module.slug(" feature auth! ") == "feature-auth"


def test_branch_for_normalizes_claude_prefix():
    module = _load_module()
    assert module.branch_for("feature-auth") == "claude/feature-auth"
    assert module.branch_for("claude/feature-auth") == "claude/feature-auth"


def test_dry_run_prints_git_worktree_command(tmp_path):
    target = tmp_path / "harness-template-smoke"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "template-smoke-test",
            "--base",
            "HEAD",
            "--path",
            str(target),
            "--dry-run",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "git worktree add -b claude/template-smoke-test" in result.stdout
    assert str(target) in result.stdout
    assert not target.exists()


def test_dry_run_rejects_existing_target(tmp_path):
    target = tmp_path / "exists"
    target.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "template-existing-target",
            "--path",
            str(target),
            "--dry-run",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "target path already exists" in result.stderr
