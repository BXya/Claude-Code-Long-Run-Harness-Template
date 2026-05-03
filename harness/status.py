from .config import STATUS_PATH, ensure_state_layout


def update_status(record):
    ensure_state_layout()
    text = "\n".join([
        "# Orchestrator Status",
        "",
        f"Current task: {record.get('task', 'unknown')}",
        f"Iteration: {record.get('iteration')}",
        f"Cost estimate so far: {record.get('cost_estimate_usd', 0.0):.2f} USD",
        f"Cost source: {record.get('cost_source', 'not_recorded')}",
        f"Last verification: {record.get('tests', {}).get('verify', 'unknown')}",
        f"Human intervention needed: {'yes' if record.get('stop_reason') else 'no'}",
        f"Verdict: {record.get('status', 'unknown')}",
        f"Stop reason: {record.get('stop_reason') or 'none'}",
        "",
    ])
    STATUS_PATH.write_text(text, encoding="utf-8")
