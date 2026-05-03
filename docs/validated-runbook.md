# Validated Runbook

This file is the executable layer. It should contain only behavior we are willing to rely on for the harness.

## Local Facts

- Claude Code is installed locally as `claude`.
- Current observed version: `2.1.126`.
- Git and Python are available on this Windows machine.
- Git Bash exists at `C:\Program Files\Git\bin\bash.exe`, but PowerShell plus Python scripts are the primary supported path.

## Operating Model

- Use one git worktree per concurrent agent session.
- A feature branch whose name starts with `claude/` is required inside each autonomous worktree. Template release branches may use `release/` for clone-time validation.
- Keep production secrets outside the harness.
- Treat git history, PRD checkboxes, handoff notes, and eval logs as the recovery substrate.
- Claude Code performs one task and yields.
- The `harness/` package owns verification, allowlist checks, cost estimates, state writes, and stop decisions.
- Canonical runtime state is `state/evals.jsonl`, `state/eval.latest.json`, `state/progress.txt`, `state/status.latest.md`, and `state/runs/`.
- Active feature state is selected by `governor.json` and lives under `work/<feature-id>/`.

## Supported Commands

Prepare the local environment:

```powershell
.\scripts\setup-harness-env.ps1
python scripts/preflight.py
python scripts/verify.py
```

Create a feature worktree:

```powershell
python scripts/create-worktree.py feat-auth --base claude/bootstrap --path ..\harness-feat-auth
```

Preview a worktree command without changing disk:

```powershell
python scripts/create-worktree.py feat-auth --base HEAD --path ..\harness-feat-auth --dry-run
```

Single iteration:

```powershell
python scripts/run-loop.py --once
```

Verifier only:

```powershell
python scripts/verify.py
```

## Failure Policy

The harness must halt when:

- Claude Code is missing.
- The directory is not a git repository.
- The current branch does not start with the configured prefix.
- There is no initial git commit.
- Push protection is not configured in `governor.json`, `.claude/settings.json`, and `scripts/hook-guard.py`.
- Protected contract/runtime paths are not denied in settings and hook guard.
- A Claude-created path is outside `agent_write_paths`.
- A Claude-created path matches `agent_deny_paths`.
- An orchestrator-written path is outside `orchestrator_state_paths`.
- The same verifier error repeats too many times.
- There are too many consecutive no-diff iterations.
- Cost or iteration limits are reached.

## Research Boundary

Ralph Loop, Agent Teams, MCP expansion, prompt-cache cost scenarios, and public leaked-source analysis are not default production dependencies. They belong in `docs/research-notebook.md` until validated locally.
