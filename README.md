# Claude Code Long-Run Harness Template

Recoverable autonomous engineering is not a long chat. It is a small external harness that makes each Claude Code iteration restartable, verifiable, and governable.

The runtime is split into a reusable `harness/` package. `scripts/run-loop.py`, `scripts/preflight.py`, and `scripts/verify.py` are thin CLI entrypoints.

## Quick Start

1. Prepare the local Windows/Python environment:

   ```powershell
   .\scripts\setup-harness-env.ps1
   python scripts/preflight.py
   python scripts/verify.py
   ```

2. Create a branch-specific worktree for an agent session:

   ```powershell
   python scripts/create-worktree.py feat-auth --base claude/bootstrap --path ..\harness-feat-auth
   cd ..\harness-feat-auth
   ```

   Dry-run first when checking paths:

   ```powershell
   python scripts/create-worktree.py feat-auth --base HEAD --path ..\harness-feat-auth --dry-run
   ```

   Do not run two autonomous agents in the same physical working tree. Branches are merge boundaries; worktrees are execution boundaries.

3. Confirm preflight from inside the agent worktree:

   ```powershell
   python scripts/preflight.py
   ```

4. Run one governed iteration:

   ```powershell
   python scripts/run-loop.py --once
   ```

5. Run up to the configured limit:

   ```powershell
   python scripts/run-loop.py
   ```

The harness fails closed. If Claude Code, git, the branch rule, allowlist checks, or verification are not available, the loop halts instead of recording a false success. The template release branch allows `release/` for clone-time validation and `claude/` for autonomous worktrees.

## Runtime State

Canonical runtime state lives under `state/`:

- `state/evals.jsonl`: append-only iteration records.
- `state/eval.latest.json`: mirror of the latest eval record.
- `state/progress.txt`: human-readable progress log.
- `state/status.latest.md`: orchestrator-owned status mirror.
- `state/runs/`: future per-iteration artifacts, ignored except for `.gitkeep`.

Root-level `evals.jsonl`, `eval.latest.json`, and `progress.txt` are legacy locations and should not be recreated.

## Governance

`governor.json` separates path ownership into:

- `agent_write_paths`: files Claude Code may edit during an iteration.
- `agent_deny_paths`: protected contract/runtime files Claude Code must not edit.
- `orchestrator_state_paths`: files the harness may write while recording state.
- `ignored_generated_paths`: local byproducts ignored by allowlist enforcement.

Preflight also checks that remote push protection is configured through `remote_safety`, `.claude/settings.json`, and `scripts/hook-guard.py`.

## Feature State

Root `PRD.md`, `HANDOFF.md`, and `STATUS.md` are indexes. Active autonomous work uses feature-scoped files selected by `governor.json`:

- `work/<feature-id>/PRD.md`
- `work/<feature-id>/HANDOFF.md`
- `work/<feature-id>/STATUS.md`

The orchestrator writes machine state under `state/`; agents update only the feature-scoped files and allowed product code paths.

## What Is Included

- `harness/`: reusable governed loop, allowlist enforcement, verifier runner, eval logging, and stop decisions.
- `scripts/`: CLI entrypoints, hook guard, preflight, worktree helper, and environment setup.
- `.claude/settings.json`: default Claude Code guardrails for protected paths and blocked commands.
- `work/template-feature/`: a tiny example PRD/HANDOFF/STATUS queue.
- `src/` and `tests/`: a minimal smoke target for `python scripts/verify.py`.

Product-specific packages, integrations, credentials, and fixtures are intentionally not included.

## Evidence Layers

- `docs/validated-runbook.md`: only operational guidance that should be treated as executable.
- `docs/research-notebook.md`: experiments, community patterns, plugin notes, and speculative material.
- `docs/evidence-log.md`: local machine facts and verification observations.
