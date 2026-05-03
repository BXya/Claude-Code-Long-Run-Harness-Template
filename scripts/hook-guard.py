import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

BLOCK_PATTERNS = [
    r"\bgit\s+push\b",
    r"\bgit\s+reset\s+--hard\b",
    r"\bgit\s+checkout\s+--\b",
    r"\brm\s+-rf\b",
    r"\bRemove-Item\b.*\b-Recurse\b",
    r"\bcurl\b",
    r"\bwget\b",
    r"\.env",
    r"secrets[/\\]",
    r"credentials[/\\]",
]

PROTECTED_PATH_PATTERNS = [
    "AGENTS.md",
    "CLAUDE.md",
    "governor.json",
    ".claude/",
    "harness/",
    "scripts/",
    "state/",
    ".git/",
]


def _norm(path):
    raw = str(path).replace("\\", "/")
    candidate = Path(raw)
    try:
        if candidate.is_absolute():
            candidate = candidate.resolve().relative_to(ROOT)
            raw = str(candidate).replace("\\", "/")
    except (OSError, ValueError):
        pass
    return raw.lstrip("./")


def _is_protected(path):
    path = _norm(path)
    for pattern in PROTECTED_PATH_PATTERNS:
        pattern = _norm(pattern)
        if pattern.endswith("/"):
            if path.startswith(pattern):
                return True
        elif path == pattern:
            return True
    return False


def _candidate_paths(tool_input):
    if not isinstance(tool_input, dict):
        return []
    paths = []
    for key in ("file_path", "path", "notebook_path"):
        value = tool_input.get(key)
        if value:
            paths.append(value)
    return paths


def main():
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_name = str(payload.get("tool_name", ""))
    command = ""
    tool_input = payload.get("tool_input") or {}
    if isinstance(tool_input, dict):
        command = str(tool_input.get("command", ""))

    if tool_name.lower() in {"edit", "write", "multiedit"}:
        for path in _candidate_paths(tool_input):
            if _is_protected(path):
                print(f"Blocked protected file edit: {path}", file=sys.stderr)
                return 2

    for pattern in BLOCK_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            print(f"Blocked by harness hook guard: {pattern}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
