import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


HARNESS_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = HARNESS_ROOT
STATE_ROOT = HARNESS_ROOT / "state"
RUNS_ROOT = STATE_ROOT / "runs"
PROFILE_PATH = HARNESS_ROOT / ".claude" / "settings.json"
GOVERNOR_PATH = HARNESS_ROOT / "governor.json"
STATUS_PATH = STATE_ROOT / "status.latest.md"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def run_command(args, *, cwd=REPO_ROOT, capture=True, timeout=None):
    return subprocess.run(
        args,
        cwd=cwd,
        capture_output=capture,
        text=True,
        check=False,
        timeout=timeout,
    )


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_governor(path=GOVERNOR_PATH):
    return load_json(path)


def feature_id(gov):
    return str(gov.get("feature_id") or gov.get("feature", {}).get("id") or "default")


def feature_work_dir(gov):
    configured = gov.get("feature_work_dir") or gov.get("feature", {}).get("work_dir")
    if configured:
        return Path(configured)
    return Path("work") / feature_id(gov)


def feature_file_paths(gov):
    feature = gov.get("feature", {})
    work_dir = feature_work_dir(gov)
    return {
        "prd": Path(feature.get("prd", work_dir / "PRD.md")),
        "handoff": Path(feature.get("handoff", work_dir / "HANDOFF.md")),
        "status": Path(feature.get("status", work_dir / "STATUS.md")),
    }


def feature_file_labels(gov):
    return {key: str(path).replace("\\", "/") for key, path in feature_file_paths(gov).items()}


def ensure_state_layout(state_root=STATE_ROOT):
    state_root.mkdir(exist_ok=True)
    (state_root / "runs").mkdir(exist_ok=True)
    for name in ("evals.jsonl", "progress.txt"):
        (state_root / name).touch(exist_ok=True)
    latest = state_root / "eval.latest.json"
    if not latest.exists():
        latest.write_text("{}\n", encoding="utf-8")
    status = state_root / "status.latest.md"
    if not status.exists():
        status.write_text("# Orchestrator Status\n\nNo iterations recorded yet.\n", encoding="utf-8")
    return state_root
