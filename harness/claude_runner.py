from .config import run_command
from .task_queue import claude_iteration_prompt


def run_claude(gov, *, timeout_seconds=None):
    claude_cfg = gov.get("claude", {})
    cmd = [
        "claude",
        "--print",
        "--permission-mode",
        claude_cfg.get("permission_mode", "auto"),
        "--model",
        claude_cfg.get("model", "sonnet"),
        "--effort",
        claude_cfg.get("effort", "high"),
        "--max-budget-usd",
        str(claude_cfg.get("max_budget_usd_per_iteration", 2.0)),
        claude_iteration_prompt(gov),
    ]
    timeout = float(claude_cfg.get("timeout_seconds", 1800))
    if timeout_seconds is not None:
        timeout = min(timeout, max(0.001, float(timeout_seconds)))
    return run_command(cmd, capture=True, timeout=timeout)
