import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.config import load_governor
from harness.governor import preflight_findings


def main():
    gov = load_governor()
    findings = preflight_findings(gov)
    ok = all(item["ok"] for item in findings)
    print(json.dumps({"ok": ok, "root": str(ROOT), "findings": findings}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
