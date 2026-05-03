import fnmatch
import json
import shutil
import sys
import time

from .config import PROFILE_PATH, REPO_ROOT, load_governor, run_command
from .git_state import git


def _normalized(path):
    return str(path).replace("\\", "/")


def path_matches(path, patterns):
    normalized = _normalized(path)
    for pattern in patterns:
        pattern = _normalized(pattern)
        if any(char in pattern for char in "*?["):
            if fnmatch.fnmatch(normalized, pattern):
                return True
        elif pattern.endswith("/"):
            if normalized.startswith(pattern):
                return True
        elif normalized == pattern:
            return True
    return False


def agent_write_paths(gov):
    return gov.get("agent_write_paths") or gov.get("allowed_write_paths", [])


def agent_deny_paths(gov):
    return gov.get("agent_deny_paths", [])


def orchestrator_state_paths(gov):
    return gov.get("orchestrator_state_paths", [])


def ignored_generated_paths(gov):
    return gov.get("ignored_generated_paths", [])


def classify_path(path, gov):
    if path_matches(path, agent_deny_paths(gov)):
        return "agent_deny"
    if path_matches(path, ignored_generated_paths(gov)):
        return "ignored_generated"
    if path_matches(path, agent_write_paths(gov)):
        return "agent_write"
    if path_matches(path, orchestrator_state_paths(gov)):
        return "orchestrator_state"
    return "breach"


def allowlist_breaches(paths, gov, *, allow_state):
    allowed = set()
    if allow_state:
        allowed.add("orchestrator_state")
    allowed.update({"agent_write", "ignored_generated"})
    return [path for path in paths if classify_path(path, gov) not in allowed]


def agent_change_breaches(paths, gov):
    return [
        path
        for path in paths
        if classify_path(path, gov) not in {"agent_write", "ignored_generated"}
    ]


def wall_clock_budget_seconds(gov):
    hours = gov.get("max_wall_clock_hours")
    if hours is None:
        return None
    return max(0.0, float(hours) * 60 * 60)


def wall_clock_deadline(gov, *, started_at=None):
    budget = wall_clock_budget_seconds(gov)
    if budget is None:
        return None
    start = time.monotonic() if started_at is None else started_at
    return start + budget


def remaining_wall_clock_seconds(deadline):
    if deadline is None:
        return None
    return max(0.0, deadline - time.monotonic())


def wall_clock_stop_reason(deadline):
    if deadline is not None and remaining_wall_clock_seconds(deadline) <= 0:
        return "max_wall_clock_hours reached"
    return None


def check_limits(gov, last_eval, *, wall_clock_deadline=None):
    if not last_eval:
        reason = wall_clock_stop_reason(wall_clock_deadline)
        return (False, reason) if reason else (True, None)
    if last_eval.get("stop_reason"):
        return False, last_eval["stop_reason"]
    reason = wall_clock_stop_reason(wall_clock_deadline)
    if reason:
        return False, reason
    if last_eval.get("iteration", 0) >= gov.get("max_iterations", 10):
        return False, "max_iterations reached"
    if last_eval.get("cost_estimate_usd", 0.0) >= gov.get("max_cost_usd", 20.0):
        return False, "max_cost_usd reached"
    if last_eval.get("consecutive_errors", 0) >= gov.get("max_repeated_error", 3):
        return False, "max_repeated_error reached"
    if last_eval.get("no_diff_iterations", 0) >= gov.get("max_no_diff_iterations", 3):
        return False, "max_no_diff_iterations reached"
    return True, None


def _read_settings():
    if not PROFILE_PATH.exists():
        return {}
    with PROFILE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _settings_contains_git_push_deny(settings):
    deny = settings.get("permissions", {}).get("deny", [])
    return any("git push" in item.lower() for item in deny)


def _settings_contains_hook_guard(settings):
    hooks = settings.get("hooks", {}).get("PreToolUse", [])
    material = json.dumps(hooks).lower()
    return "hook-guard.py" in material


def _settings_deny_protected_paths(settings, gov):
    deny = settings.get("permissions", {}).get("deny", [])
    material = "\n".join(item.lower() for item in deny)
    required = [
        "agents.md",
        "claude.md",
        "governor.json",
        ".claude/",
        "harness/",
        "scripts/",
        "state/",
    ]
    configured = [path.lower().rstrip("*") for path in gov.get("agent_deny_paths", [])]
    required.extend(path for path in configured if path)
    return all(path.rstrip("/") in material for path in set(required))


def _hook_guard_blocks_push():
    hook_guard = REPO_ROOT / "scripts" / "hook-guard.py"
    if not hook_guard.exists():
        return False
    return "git\\s+push" in hook_guard.read_text(encoding="utf-8")


def _hook_guard_blocks_protected_edits():
    hook_guard = REPO_ROOT / "scripts" / "hook-guard.py"
    if not hook_guard.exists():
        return False
    text = hook_guard.read_text(encoding="utf-8")
    return "PROTECTED_PATH_PATTERNS" in text and "Blocked protected file edit" in text


def push_guard_configured(gov):
    safety = gov.get("remote_safety", {})
    if not safety.get("block_git_push", False):
        return False, "remote_safety.block_git_push is not enabled"
    settings = _read_settings()
    if safety.get("require_settings_deny", True) and not _settings_contains_git_push_deny(settings):
        return False, ".claude/settings.json does not deny git push"
    if safety.get("require_claude_hook_guard", True):
        if not _settings_contains_hook_guard(settings):
            return False, ".claude/settings.json does not install hook-guard.py"
        if not _hook_guard_blocks_push():
            return False, "scripts/hook-guard.py does not block git push"
    return True, "git push is denied by settings and hook guard"


def preflight_findings(gov=None):
    gov = gov or load_governor()
    findings = []

    claude_path = shutil.which("claude")
    findings.append({"check": "claude_in_path", "ok": bool(claude_path), "detail": claude_path})

    if claude_path:
        version = run_command(["claude", "--version"])
        findings.append({
            "check": "claude_version",
            "ok": version.returncode == 0,
            "detail": version.stdout.strip() or version.stderr.strip(),
        })

    git_path = shutil.which("git")
    findings.append({"check": "git_in_path", "ok": bool(git_path), "detail": git_path})

    findings.append({"check": "python_executable", "ok": bool(sys.executable), "detail": sys.executable})

    if git_path:
        inside = git(["rev-parse", "--is-inside-work-tree"])
        findings.append({
            "check": "git_repository",
            "ok": inside.returncode == 0 and inside.stdout.strip() == "true",
            "detail": inside.stderr.strip() or inside.stdout.strip(),
        })

        head = git(["rev-parse", "--verify", "HEAD"])
        findings.append({
            "check": "git_head_exists",
            "ok": head.returncode == 0,
            "detail": head.stderr.strip() or head.stdout.strip(),
        })

        branch = git(["rev-parse", "--abbrev-ref", "HEAD"])
        branch_name = branch.stdout.strip()
        prefixes = gov.get("allowed_branch_prefixes") or [gov.get("allowed_branch_prefix", "claude/")]
        findings.append({
            "check": "branch_prefix",
            "ok": branch.returncode == 0 and any(branch_name.startswith(prefix) for prefix in prefixes),
            "detail": branch_name or branch.stderr.strip(),
        })

        worktree = git(["worktree", "list", "--porcelain"])
        findings.append({
            "check": "worktree_context",
            "ok": worktree.returncode == 0,
            "detail": worktree.stdout.splitlines()[0] if worktree.stdout else worktree.stderr.strip(),
        })
    else:
        for check in ("git_repository", "git_head_exists", "branch_prefix", "worktree_context"):
            findings.append({"check": check, "ok": False, "detail": "git not found in PATH"})

    findings.append({"check": "settings_file", "ok": PROFILE_PATH.exists(), "detail": str(PROFILE_PATH)})

    settings = _read_settings()
    findings.append({
        "check": "protected_paths_denied",
        "ok": _settings_deny_protected_paths(settings, gov) and _hook_guard_blocks_protected_edits(),
        "detail": "settings deny list and hook guard cover protected paths",
    })

    push_ok, push_detail = push_guard_configured(gov)
    findings.append({"check": "push_guard_configured", "ok": push_ok, "detail": push_detail})

    return findings


def require_preflight(gov=None):
    findings = preflight_findings(gov)
    for finding in findings:
        if not finding["ok"]:
            return False, f"{finding['check']}: {finding['detail']}"
    return True, "preflight ok"


def _json_cost_from_stdout(stdout):
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        for key in ("total_cost_usd", "cost_usd", "usage_cost_usd"):
            value = payload.get(key)
            if isinstance(value, (int, float)):
                return float(value), f"claude_stdout.{key}"
    return None, None


def estimate_iteration_cost(gov, claude_result=None):
    tracking = gov.get("cost_tracking", {})
    mode = tracking.get("mode", "budgeted_cap")
    if mode == "usage_report" and claude_result is not None:
        parsed, source = _json_cost_from_stdout(claude_result.stdout)
        if parsed is not None:
            return parsed, source
    if mode == "fixed" and "per_iteration_usd" in tracking:
        return float(tracking["per_iteration_usd"]), "fixed"
    budget = tracking.get(
        "budgeted_cap_per_iteration_usd",
        gov.get("claude", {}).get("max_budget_usd_per_iteration", 0.0),
    )
    return float(budget), "budgeted_cap"
