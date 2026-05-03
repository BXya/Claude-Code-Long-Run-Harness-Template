# PRD Index

Root `PRD.md` is a human-facing index only. Active autonomous work must use a
feature-scoped PRD under `work/<feature-id>/` so parallel worktrees do not fight
over shared state files.

Current template feature:

- `work/template-feature/PRD.md`

The active feature file is selected by `governor.json` under `feature`.
