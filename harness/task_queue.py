import re

from .config import REPO_ROOT, feature_file_labels, feature_file_paths, load_governor


def active_task_id(gov=None):
    gov = gov or load_governor()
    prd = REPO_ROOT / feature_file_paths(gov)["prd"]
    if not prd.exists():
        return "missing_feature_prd"
    for line in prd.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*-\s*\[\s\]\s*([A-Za-z0-9_.:-]+)", line)
        if match:
            return match.group(1).rstrip(":")
    return "no_unchecked_task"


def claude_iteration_prompt(gov=None):
    gov = gov or load_governor()
    files = feature_file_labels(gov)
    return (
        f"Read CLAUDE.md, AGENTS.md, {files['prd']}, {files['handoff']}, "
        f"and {files['status']}. "
        "Pick exactly one unchecked PRD task. Make the smallest safe edit. "
        f"You may run targeted local checks for feedback, but final verification "
        f"is owned by the orchestrator. Update {files['handoff']} and "
        f"{files['status']}. Do not edit state logs. "
        "Stop after one task and yield to the orchestrator."
    )
