import argparse
import subprocess
import sys
import time

from .claude_runner import run_claude
from .config import ensure_state_layout, feature_id, load_governor, now_iso
from .eval_log import append_progress, read_last_eval, write_eval
from .git_state import (
    change_set_hash,
    changed_since,
    commit_if_configured,
    current_branch,
    head_commit,
    snapshot,
    status_paths,
    worktree_path,
)
from .governor import (
    agent_change_breaches,
    allowlist_breaches,
    check_limits,
    classify_path,
    estimate_iteration_cost,
    push_guard_configured,
    remaining_wall_clock_seconds,
    require_preflight,
    wall_clock_deadline,
    wall_clock_stop_reason,
)
from .status import update_status
from .task_queue import active_task_id
from .verifier import error_signature, run_verifier


def _last_or_empty():
    return read_last_eval() or {}


def _timeout_tail(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return str(value)[-4000:]


def _run_identity(iteration, gov, *, base_commit=None, changed_files=None):
    stamp = now_iso().replace(":", "").replace("+0000", "Z").replace("+00:00", "Z")
    feature = feature_id(gov)
    return {
        "run_id": f"{stamp}_{feature}_{int(iteration):04d}",
        "feature_id": feature,
        "branch": current_branch(),
        "worktree": worktree_path(),
        "base_commit": base_commit,
        "head_commit": head_commit(),
        "change_set_hash": change_set_hash(changed_files or []),
    }


def _halt_for_preflight(reason):
    last_eval = _last_or_empty()
    record = {
        "iteration": last_eval.get("iteration", 0),
        "timestamp": now_iso(),
        "status": "halt",
        "tests": {"verify": "not_run"},
        "changed_files": [],
        "cost_estimate_usd": last_eval.get("cost_estimate_usd", 0.0),
        "cost_source": last_eval.get("cost_source", "not_recorded"),
        "consecutive_errors": last_eval.get("consecutive_errors", 0),
        "no_diff_iterations": last_eval.get("no_diff_iterations", 0),
        "stop_reason": reason,
    }
    write_eval(record)
    update_status(record)
    append_progress(f"{record['iteration']:04d} halt preflight: {reason}")
    print(reason, file=sys.stderr)
    return 1


def _halt_record(iteration, last_eval, status, reason, changed_files, extra=None):
    gov = load_governor()
    record = {
        "iteration": iteration,
        "timestamp": now_iso(),
        "status": status,
        "task": active_task_id(gov),
        "tests": {"verify": "not_run"},
        "changed_files": changed_files,
        "cost_estimate_usd": float(last_eval.get("cost_estimate_usd", 0.0)),
        "cost_source": last_eval.get("cost_source", "not_recorded"),
        "consecutive_errors": int(last_eval.get("consecutive_errors", 0)),
        "no_diff_iterations": int(last_eval.get("no_diff_iterations", 0)),
        "stop_reason": reason,
    }
    record.update(_run_identity(iteration, gov, changed_files=changed_files))
    if extra:
        record.update(extra)
    write_eval(record)
    update_status(record)
    append_progress(f"{iteration:04d} halt {reason}")
    return record


def run_loop(*, once=False):
    ensure_state_layout()
    gov = load_governor()
    deadline = wall_clock_deadline(gov)

    ok, reason = require_preflight(gov)
    if not ok:
        return _halt_for_preflight(reason)

    while True:
        last_eval = _last_or_empty()
        safe, stop_reason = check_limits(gov, last_eval, wall_clock_deadline=deadline)
        if not safe:
            print(f"GOVERNOR HALT: {stop_reason}")
            return 0

        iteration = int(last_eval.get("iteration", 0)) + 1
        task_id = active_task_id(gov)
        if task_id in {"missing_feature_prd", "no_unchecked_task"}:
            _halt_record(
                iteration,
                last_eval,
                "halt",
                task_id.replace("_", " "),
                [],
            )
            return 0 if task_id == "no_unchecked_task" else 1

        base_commit = head_commit()
        before = snapshot()
        existing_breaches = allowlist_breaches(status_paths(), gov, allow_state=True)
        if existing_breaches:
            raise SystemExit(f"Existing allowlist breach before iteration: {existing_breaches}")

        try:
            claude_result = run_claude(
                gov,
                timeout_seconds=remaining_wall_clock_seconds(deadline),
            )
        except subprocess.TimeoutExpired as exc:
            changed_files = changed_since(before, snapshot())
            _halt_record(
                iteration,
                last_eval,
                "halt",
                "max_wall_clock_hours reached",
                changed_files,
                {
                    "claude_timeout_seconds": exc.timeout,
                    "claude_stdout_tail": _timeout_tail(exc.stdout),
                    "claude_stderr_tail": _timeout_tail(exc.stderr),
                },
            )
            return 1
        if claude_result.returncode != 0:
            changed_files = changed_since(before, snapshot())
            _halt_record(
                iteration,
                last_eval,
                "halt",
                "claude invocation failed",
                changed_files,
                {
                    "claude_returncode": claude_result.returncode,
                    "claude_stdout_tail": claude_result.stdout[-4000:],
                    "claude_stderr_tail": claude_result.stderr[-4000:],
                },
            )
            return 1

        after_claude = snapshot()
        changed_files = changed_since(before, after_claude)
        safe, stop_reason = check_limits(gov, last_eval, wall_clock_deadline=deadline)
        if not safe:
            _halt_record(iteration, last_eval, "halt", stop_reason, changed_files)
            return 1

        breaches = sorted(set(agent_change_breaches(changed_files, gov)))
        unknown_existing = sorted(set(allowlist_breaches(status_paths(), gov, allow_state=True)))
        if breaches or unknown_existing:
            record = _halt_record(
                iteration,
                last_eval,
                "halt",
                "allowlist breach",
                changed_files,
                {"allowlist_breaches": breaches or unknown_existing},
            )
            append_progress(f"{iteration:04d} halt allowlist breach: {record['allowlist_breaches']}")
            return 1

        push_ok, push_detail = push_guard_configured(gov)
        if not push_ok:
            _halt_record(
                iteration,
                last_eval,
                "halt",
                f"push guard disabled: {push_detail}",
                changed_files,
            )
            return 1

        verify_result = run_verifier(
            gov,
            timeout_seconds=remaining_wall_clock_seconds(deadline),
        )
        after_verify = snapshot()
        changed_files = changed_since(before, after_verify)
        post_verify_breaches = sorted(set(allowlist_breaches(status_paths(), gov, allow_state=True)))
        if post_verify_breaches:
            record = _halt_record(
                iteration,
                last_eval,
                "halt",
                "post-verifier allowlist breach",
                changed_files,
                {"allowlist_breaches": post_verify_breaches},
            )
            append_progress(
                f"{iteration:04d} halt post-verifier allowlist breach: "
                f"{record['allowlist_breaches']}"
            )
            return 1

        verify_passed = bool(verify_result.get("ok"))
        signature = error_signature(verify_result)
        last_signature = last_eval.get("error_signature")
        if verify_passed:
            consecutive_errors = 0
        elif signature and signature == last_signature:
            consecutive_errors = int(last_eval.get("consecutive_errors", 0)) + 1
        else:
            consecutive_errors = 1

        no_diff_iterations = 0 if changed_files else int(last_eval.get("no_diff_iterations", 0)) + 1
        cost_delta, cost_source = estimate_iteration_cost(gov, claude_result)
        cost = float(last_eval.get("cost_estimate_usd", 0.0)) + cost_delta

        stop_reason = wall_clock_stop_reason(deadline)
        if not stop_reason and consecutive_errors >= gov.get("max_repeated_error", 3):
            stop_reason = "max_repeated_error reached"
        elif not stop_reason and no_diff_iterations >= gov.get("max_no_diff_iterations", 3):
            stop_reason = "max_no_diff_iterations reached"
        elif not stop_reason and cost >= gov.get("max_cost_usd", 20.0):
            stop_reason = "max_cost_usd reached"

        commit = None
        committed_files = []
        if verify_passed and changed_files and not stop_reason:
            try:
                commit, committed_files = commit_if_configured(
                    gov,
                    iteration,
                    classifier=lambda path: classify_path(path, gov),
                )
            except RuntimeError as exc:
                stop_reason = f"commit failed: {exc}"

        record = {
            "iteration": iteration,
            "timestamp": now_iso(),
            "status": "pass" if verify_passed and not stop_reason else "fail",
            "task": active_task_id(gov),
            "tests": {"verify": "pass" if verify_passed else "fail"},
            "verify_result": verify_result,
            "changed_files": changed_files,
            "cost_estimate_usd": round(cost, 4),
            "cost_source": cost_source,
            "consecutive_errors": consecutive_errors,
            "no_diff_iterations": no_diff_iterations,
            "error_signature": signature,
            "last_commit": commit,
            "committed_files": committed_files,
            "stop_reason": stop_reason,
        }
        record.update(_run_identity(iteration, gov, base_commit=base_commit, changed_files=changed_files))
        write_eval(record)
        update_status(record)
        append_progress(
            f"{iteration:04d} {record['status']} changed={len(changed_files)} "
            f"verify={record['tests']['verify']} stop={stop_reason or 'none'}"
        )

        if once or stop_reason:
            return 0 if record["status"] == "pass" else 1
        time.sleep(2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Run one governed iteration.")
    args = parser.parse_args()
    return run_loop(once=args.once)
