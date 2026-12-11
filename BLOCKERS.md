# BLOCKERS / open items
- GitHub publication: no remote created (needs owner approval; `gh` not signed in; manaed-ai org does not exist). See docs/PUBLISHING.md.
- Docker Compose untested: Docker is not installed on the build box.
- `ollama pull` fails on the build box (registry redirect to a non-public IP through the box proxy); worked around by importing official Qwen2.5 GGUFs from Hugging Face. Not a product issue.
- Remote (LiteLLM) provider tested with mocked billing only; no live paid test (no budget approved).
- Cost-reduction target on a paid workload (PRD §28.1) not measured, for the same reason.
- bandit reports 11 low-severity items, not yet triaged.
- Rate limiting is in-memory and covers only the create endpoints. The tool allowlist is enforced in-process, not by an OS sandbox.
- SDK remote `base_url` path used by the integration adapters is not exercised against a separately running server.
