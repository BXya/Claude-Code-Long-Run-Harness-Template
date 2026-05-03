# Agent Memory

## Project Rules

- This harness is fail-closed by design.
- Verification is external to Claude Code.
- `state/evals.jsonl` is append-only.
- `state/eval.latest.json` is a convenience mirror of the last eval line.
- `state/progress.txt` is the canonical progress log.
- The current branch must start with `claude/`.
- Git history is part of the recovery substrate.
- Claude Code writes only `agent_write_paths`; the orchestrator writes
  `orchestrator_state_paths`.
- `agent_deny_paths` are protected contract/runtime files and must not be
  changed by an autonomous coding iteration.
- Parallel agents must use separate git worktrees. Branches are merge
  boundaries; worktrees are execution boundaries.
- Feature work state belongs under `work/<feature-id>/`, not in shared root
  PRD/HANDOFF/STATUS files.

## Lessons

- Do not let Claude both perform work and judge whether work passed.
- Do not use shell string joins for Claude prompts.
- Do not simulate a successful iteration when Claude CLI is missing.
- Do not treat community or leaked-source analysis as executable configuration.
- Do not push. Preflight must fail if the configured push guard is missing.
- `CLAUDE.md` imports this file for Claude Code. Keep canonical rules here and
  Claude-specific adapter rules there to avoid drift.
