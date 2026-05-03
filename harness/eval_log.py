import json

from .config import RUNS_ROOT, STATE_ROOT, ensure_state_layout


EVALS = STATE_ROOT / "evals.jsonl"
LATEST = STATE_ROOT / "eval.latest.json"
PROGRESS = STATE_ROOT / "progress.txt"


def read_last_eval():
    ensure_state_layout()
    if not EVALS.exists():
        return None
    last = None
    for line in EVALS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            last = json.loads(line)
    return last


def write_eval(record):
    ensure_state_layout()
    with EVALS.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    tmp = LATEST.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(LATEST)


def append_progress(message):
    ensure_state_layout()
    with PROGRESS.open("a", encoding="utf-8") as handle:
        handle.write(f"{message}\n")


def run_artifact_dir(iteration):
    ensure_state_layout()
    path = RUNS_ROOT / f"{int(iteration):04d}"
    path.mkdir(parents=True, exist_ok=True)
    return path

