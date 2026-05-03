import hashlib
from pathlib import Path

from .config import REPO_ROOT, run_command


def git(args, *, root=REPO_ROOT):
    return run_command(["git", *args], cwd=root, capture=True)


def parse_status_paths(output):
    paths = []
    for line in output.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip().replace("\\", "/")
        if " -> " in path:
            paths.extend(part.strip().replace("\\", "/") for part in path.split(" -> "))
        else:
            paths.append(path)
    return sorted(set(paths))


def status_paths(*, root=REPO_ROOT):
    result = git(["status", "--porcelain"], root=root)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git status failed")
    return parse_status_paths(result.stdout)


def file_hash(rel_path, *, root=REPO_ROOT):
    path = Path(root) / rel_path
    if not path.exists() or path.is_dir():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(*, root=REPO_ROOT):
    return {path: file_hash(path, root=root) for path in status_paths(root=root)}


def changed_since(before, after):
    paths = sorted(set(before) | set(after))
    return [path for path in paths if before.get(path) != after.get(path)]


def current_branch():
    result = git(["rev-parse", "--abbrev-ref", "HEAD"])
    return result.stdout.strip() if result.returncode == 0 else None


def head_commit(short=False):
    args = ["rev-parse"]
    if short:
        args.append("--short")
    args.append("HEAD")
    result = git(args)
    return result.stdout.strip() if result.returncode == 0 else None


def worktree_path():
    result = git(["rev-parse", "--show-toplevel"])
    return result.stdout.strip() if result.returncode == 0 else str(REPO_ROOT)


def change_set_hash(paths):
    digest = hashlib.sha256()
    for path in sorted(set(paths or [])):
        digest.update(path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(file_hash(path) or "missing").encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()


def commit_if_configured(gov, iteration, paths=None, *, classifier=None):
    if not gov.get("commit_on_pass", False):
        return None, []
    candidates = status_paths() if paths is None else sorted(set(paths or []))
    if classifier:
        committable = sorted(path for path in candidates if classifier(path) == "agent_write")
    else:
        committable = sorted(set(candidates))
    if not committable:
        return None, []
    add = run_command(["git", "add", "--", *committable], capture=True)
    if add.returncode != 0:
        message = add.stderr.strip() or add.stdout.strip() or "git add failed"
        raise RuntimeError(message)
    result = run_command(
        ["git", "commit", "-m", f"harness iteration {iteration}", "--", *committable],
        capture=True,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "git commit failed"
        raise RuntimeError(message)
    commit = git(["rev-parse", "--short", "HEAD"])
    return commit.stdout.strip(), committable
