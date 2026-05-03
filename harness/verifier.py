import hashlib
import json
import subprocess
import sys

from .config import load_governor, run_command


def expand_command(command):
    expanded = []
    for part in command:
        expanded.append(sys.executable if part == "{python}" else part)
    return expanded


def tail(text, max_lines=30):
    lines = text.splitlines()
    return "\n".join(lines[-max_lines:])


def _timeout_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def run_check(command, *, timeout_seconds=None):
    expanded = expand_command(command)
    try:
        result = run_command(expanded, capture=True, timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        return {
            "command": expanded,
            "status": "fail",
            "returncode": None,
            "stdout_tail": tail(_timeout_text(exc.stdout)),
            "stderr_tail": tail(_timeout_text(exc.stderr)),
            "timeout_seconds": timeout_seconds,
        }
    return {
        "command": expanded,
        "status": "pass" if result.returncode == 0 else "fail",
        "returncode": result.returncode,
        "stdout_tail": tail(result.stdout),
        "stderr_tail": tail(result.stderr),
    }


def run_verifier(gov=None, *, timeout_seconds=None):
    gov = gov or load_governor()
    checks = gov.get("required_checks") or [["{python}", "-m", "pytest", "tests"]]
    results = [run_check(command, timeout_seconds=timeout_seconds) for command in checks]
    ok = all(item["status"] == "pass" for item in results)
    return {"ok": ok, "checks": results}


def verifier_process_result():
    result = run_verifier()
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


def error_signature(verify_result):
    if verify_result.get("ok"):
        return None
    material = json.dumps(verify_result.get("checks", []), sort_keys=True)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


def main():
    return verifier_process_result()
