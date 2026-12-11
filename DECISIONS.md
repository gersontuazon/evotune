# DECISIONS
- D001 (2026-12-12) Agent split for token spread: Claude Code = architecture + core engine/engines + final security review (highest leverage, used early because the Claude login may expire 12-15 Dec; max 3 Claude jobs/day). Codex (low effort default) = backend API/storage/SDK, providers, benchmarks, e2e tests. Antigravity = research audit, dashboard, docs. Grok Bot = plan, brief, integrate, test, report.
- D002 Each workstream on its own git branch/worktree under .worktrees/; Grok Bot merges into main.
- D003 Single shared venv at .venv (Python 3.13) pre-installed by Grok Bot so agents don't pip-install concurrently.
- D004 No GitHub remote created/pushed (no approval; manaed-ai org does not exist). See docs/PUBLISHING.md.
