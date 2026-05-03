# Research Notebook

This file is intentionally not executable configuration.

## Material Allowed Here

- Ralph Loop plugin notes and local command experiments.
- Agent Teams experiments and coordination limits.
- Community patterns for long-running coding agents.
- Karpathy-style edit/evaluate/keep-or-revert loops.
- Prompt caching scenarios and measured cost comparisons.
- Public reporting or community discussion about leaked Claude Code source maps, summarized as product-pattern research only.

## Rules

- Do not copy leaked implementation details, internal prompts, internal names, or feature flags into production files.
- Mark every unverified claim as unverified.
- Promote an idea to `validated-runbook.md` only after it has a reproducible local command and a clear failure boundary.

## Candidate Experiments

- Test Ralph Loop only after the base orchestrator passes 10 local iterations.
- Test `claude agents` only for parallel read-only exploration or review, not as the default coding path.
- Add MCP servers only when a task has a concrete external system need.

