# DECISIONS
- D001 (2026-12-12) Agent split for token spread: Claude Code = architecture + core engine/engines + final security review (highest leverage, used early because the Claude login may expire 12-15 Dec; max 3 Claude jobs/day). Codex (low effort default) = backend API/storage/SDK, providers, benchmarks, e2e tests. Antigravity = research audit, dashboard, docs. Grok Bot = plan, brief, integrate, test, report.
- D002 Each workstream on its own git branch/worktree under .worktrees/; Grok Bot merges into main.
- D003 Single shared venv at .venv (Python 3.13) pre-installed by Grok Bot so agents don't pip-install concurrently.
- D004 No GitHub remote created/pushed (no approval; manaed-ai org does not exist). See docs/PUBLISHING.md.
- D005 Claude T02 used Opus (justified: architecture + core engine is the highest-leverage, hardest task; done in one 14-min session). Later jobs default to cheaper settings (Codex low/medium effort, Antigravity default).
- D006 EvoModel uses a small hand-written Gaussian numeric search for temperature/top_p instead of Nevergrad (simplest viable; Nevergrad left as optional, not a required dependency).
- D007 LiteLLM is an optional extra (`evotune[litellm]`), pinned; 2026 supply-chain incidents (1.82.7/1.82.8 Mar 2026; 1.107.0 21 Oct 2026, verified against LiteLLM's own incident post) make it unsuitable as a core dependency. Local venv (1.113.2) checked for known IOCs (cook.pth, sitecustomize.py): none found.
- D008 Ollama installed in user space (~/opt/ollama, v0.40.22, CPU libs only). `ollama pull` failed on this box (registry redirect to a host resolving to a non-public IP through the box proxy), so the official Qwen2.5 0.5B/1.5B Instruct Q4_K_M GGUFs were downloaded from Hugging Face and registered with `ollama create` as qwen2.5:0.5b / qwen2.5:1.5b.
- D009 Provider lookup lives in evotune/runtime/registry.py (lazy imports) so provider modules stay optional.
