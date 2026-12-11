# TOKEN_USAGE — EvoTune v0.1.0-rc build (2026-12-12, NZDT)

Costs below are **API list-price equivalents computed by the tools**, not amounts billed: Claude Code, Codex and Antigravity ran on existing subscriptions/sign-ins. No paid model APIs were called by EvoTune itself (benchmarks used the mock provider and local Ollama only).

## Per job (job log: /workspace/claude-jobs/log.jsonl)
| Job | Tool / model | Purpose | Wall time | Measured usage |
|---|---|---|---|---|
| T01 | Antigravity (default) | research & dependency audit | 6 min | not separable per job (see day total) |
| T02 | Claude Code, Opus | architecture + core engine + 5 engines + tests | 14 min | measured (claude JSON): 49 turns, 106.5k output, 4.41M cache-read, 152.7k cache-write tokens, $4.23 equiv. |
| T03 | Codex (medium) | storage, migrations, REST API, SDK | 14 min | in Codex day total |
| T04 | Codex (low) | Ollama / LiteLLM / llama.cpp / OpenAI-compat providers | 4 min | in Codex day total |
| T05 | Antigravity (default) | Next.js dashboard | 11 min | in Antigravity day total |
| T06 | Codex (medium) | benchmarks + real Ollama runs | 13 min | in Codex day total |
| T06b | Codex (low) | qwen2.5:1.5b benchmark | 5 min | in Codex day total |
| T07 | Codex (medium) | Playwright e2e + screenshots | 7 min | in Codex day total |
| T08 | Antigravity (default) | docs, LICENSE, Docker (untested), CI | 8 min | in Antigravity day total |
| T09 | Claude Code, Sonnet | security + QA review and fixes | 5 min | measured (claude JSON): 70 turns, $0.90 equiv. |
| T10 | Codex (low) | ManaEd/ManaSim adapters | 3 min | in Codex day total |
| T11 | Codex (low) | docs sync | 1 min | in Codex day total |

Claude Code jobs today for this build: 2 (cap 3).

## Day totals from ccusage (measured from local session logs, 2026-12-12)
| Tool | Model | Input | Output | Cache read | Equiv. USD |
|---|---|---:|---:|---:|---:|
| Codex (`ccusage codex daily`) | gpt-6.2-sol | 475,197 | 109,900 | 13,609,728 | 3.41 |
| Antigravity | gemini-4-neon | 447,332 | 145,356 | 4,157,914 | 4.67 |
| Claude Code | opus | 92 | 106,513 | 4,407,105 | 4.23 |
| Claude Code | sonnet | 152 | 59,508 | 4,037,561 | 1.74 |
| Claude Code | haiku | 4 | 10,783 | 4,216 | 0.01 |
| **All** | | | | | **14.07** |

Caveat: ccusage day totals cover **every** session on this box today. They include at least one non-EvoTune-build job (an Antigravity "EvoTune 90-day stars marketing plan" job run by another bot at 07:13–07:18) and some Claude Sonnet usage beyond T09 (T09's own JSON reports $0.90 of the $1.74). So the EvoTune build share is **estimated** at roughly $12–13 equivalent.

## Grok Bot (orchestrator) usage
Not measurable from the box. Grok Bot only planned, wrote the briefs, merged the branches, ran tests and made small integration fixes. It wrote the coordination files and two one-line test fixes, but none of the product code.
