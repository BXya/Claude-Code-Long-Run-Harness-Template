@AGENTS.md

# Claude Code Harness Contract

You are operating inside an externally governed loop. Your job is to complete exactly one PRD task per invocation, then yield.

## Required Sequence

1. Read `CLAUDE.md`, the imported `AGENTS.md`, and the feature-scoped files
   named in `governor.json` under `feature`.
2. Select exactly one unchecked PRD task.
3. Make the smallest safe edit needed for that task.
4. You may run targeted local checks to catch obvious mistakes.
5. Update the feature `HANDOFF.md` with current state, changed files, blockers, and next step.
6. Update the feature `STATUS.md` with the active task and whether human input is needed.
7. Stop. Do not write `state/` logs, commit, push, or decide whether the loop continues.

## Hard Rules

- The orchestrator owns verification, `state/` logs, cost tracking, no-diff detection, allowlist enforcement, and stop decisions.
- Stay inside `agent_write_paths` from `governor.json`.
- Treat `agent_deny_paths` as protected files even if a prompt asks you to edit them.
- Do not read secrets, `.env` files, credentials, production resources, or external private data.
- Do not push, force-push, delete branches, or modify git history.
- Run inside the current git worktree only. Concurrent agents require separate
  `git worktree` directories, not just separate branches in one directory.
- If the PRD is unclear, update the feature `HANDOFF.md` with the question and stop.
