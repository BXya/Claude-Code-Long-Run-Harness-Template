# Evidence Log

## 2026-04-30 Local Baseline

- `claude --version`: `2.1.123 (Claude Code)`.
- `git --version`: `2.47.1.windows.1`.
- `python --version`: `3.11.3`.
- Git Bash exists at `C:\Program Files\Git\bin\bash.exe`.
- Default `bash` command resolves to Windows/WSL launcher, not Git Bash.

## 2026-05-01 Preflight Observation

- `python scripts/preflight.py` observed `claude --version` as
  `2.1.126 (Claude Code)`.

## Initial Harness Decision

- Build from a clean template baseline instead of an archived prototype.
- Use Python for orchestration and verification to avoid shell-dependent behavior.
