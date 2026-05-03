import argparse
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)


def slug(value):
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", value.strip()).strip("-")
    if not cleaned:
        raise ValueError("feature id must contain at least one safe character")
    return cleaned


def branch_for(feature_id):
    feature = slug(feature_id.strip().removeprefix("claude/"))
    return f"claude/{feature}"


def _branch_exists(branch):
    result = run(["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"])
    return result.returncode == 0


def _default_target(feature):
    return ROOT.parent / f"{ROOT.name}-{feature}"


def _validate_repo():
    inside = run(["git", "rev-parse", "--is-inside-work-tree"])
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return inside.stderr.strip() or "not inside a git repository"
    return None


def build_command(feature_id, base, target):
    branch = branch_for(feature_id)
    return ["git", "worktree", "add", "-b", branch, str(target), base], branch


def main():
    parser = argparse.ArgumentParser(
        description="Create a branch-specific git worktree for one autonomous agent."
    )
    parser.add_argument("feature_id", help="Feature id, for example feat-auth.")
    parser.add_argument("--base", default="HEAD", help="Base branch or commit. Default: HEAD.")
    parser.add_argument("--path", help="Target worktree path. Defaults beside this repo.")
    parser.add_argument("--dry-run", action="store_true", help="Print the git command without creating a worktree.")
    args = parser.parse_args()

    try:
        feature = slug(args.feature_id.strip().removeprefix("claude/"))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    branch = f"claude/{feature}"
    target = Path(args.path) if args.path else _default_target(feature)
    command, _ = build_command(args.feature_id, args.base, target)

    repo_error = _validate_repo()
    if repo_error:
        print(repo_error, file=sys.stderr)
        return 1
    if not branch.startswith("claude/"):
        print(f"refusing to create non-claude branch: {branch}", file=sys.stderr)
        return 2
    if _branch_exists(branch):
        print(f"branch already exists: {branch}", file=sys.stderr)
        return 2
    if target.exists():
        print(f"target path already exists: {target}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(" ".join(command))
        print(f"Would create {target} on {branch}")
        return 0

    result = run(command)
    if result.returncode != 0:
        print(result.stderr.strip() or result.stdout.strip(), file=sys.stderr)
        return result.returncode

    print(result.stdout.strip())
    print(f"Created {target} on {branch}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
