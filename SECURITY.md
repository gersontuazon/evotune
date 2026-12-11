# Security Policy

## Supported Versions

EvoTune is currently at **v0.1.0-rc** (release candidate). Security fixes are applied to the `main` branch.

| Version | Supported |
| :--- | :--- |
| `0.1.x` (release candidate) | Yes |

## Reporting a Vulnerability

Please **do not** disclose suspected security vulnerabilities in public issues or pull requests.

Until a dedicated security contact is published with the GitHub repository, report vulnerabilities privately to the repository owner (see [docs/PUBLISHING.md](docs/PUBLISHING.md) for publication status). Include:

- A clear description of the vulnerability and its potential impact.
- Minimal reproduction steps or proof-of-concept using synthetic data.
- Affected file paths, endpoints, or dependency versions.

We aim to acknowledge reports promptly, validate the issue, prepare a fix, and coordinate disclosure once a patch is available.

## Implemented Security Controls

EvoTune implements the following controls in the codebase (`evotune/api/main.py`, `evotune/api/schemas/security.py`, `evotune/api/routes/`, `evotune/engines/tools.py`, `evotune/providers/`):

- **Localhost binding by default:** `EVOTUNE_HOST` defaults to `127.0.0.1`.
- **Mandatory authentication for non-local binding:** Starting the API with a non-loopback `EVOTUNE_HOST` without `EVOTUNE_API_KEY` raises a `RuntimeError` at startup. When `EVOTUNE_API_KEY` is configured, all API requests require a matching `X-API-Key` header verified with constant-time comparison (`secrets.compare_digest`).
- **Explicit CORS allowlist:** `EVOTUNE_CORS_ORIGINS` defaults to `http://localhost:3000`. Wildcard `*` origins are rejected at startup.
- **Upload size and format controls:** Streaming body size limits enforced via `EVOTUNE_MAX_UPLOAD_MB` (default `5` MB); unsupported file extensions return HTTP 422; oversized payloads return HTTP 413.
- **Safe YAML parsing:** All YAML configuration loading uses `yaml.safe_load()`. Dataset YAML uploads use a custom `SafeLoader` subclass (`DatasetYamlLoader`) that rejects YAML aliases to mitigate alias-expansion attacks.
- **Rate limiting:** In-memory sliding-window rate limiting on `POST /v1/datasets` and `POST /v1/experiments` controlled by `EVOTUNE_RATE_LIMIT_PER_MINUTE` (default `60`).
- **Credential isolation and redaction:** Provider secrets are read exclusively from environment variables. Uploaded datasets and experiment configurations containing credential-like keys, embedded URL credentials, or configured environment secret values are rejected or redacted (`[redacted]`).
- **Opt-in remote transmission and spend controls:** Paid or non-local providers require explicit `allow_remote: true` and `budget.max_cost_usd > 0`, plus a known per-model price entry before any request is issued.
- **Sandboxed tool stubs:** `EvoAgent` and `EvoFlow` tools (`kb_lookup`, `order_status`, `calculator`) are deterministic, side-effect-free stubs in `evotune/engines/tools.py` with no shell, filesystem, or network access. Mutations cannot expand tools beyond `baseline.tools ∩ constraints.tool_allowlist`.
- **Safe error responses:** Unhandled API exceptions return generic HTTP 500 JSON responses without leaking stack traces or environment secrets.

## Supply-Chain Advisory: Optional `litellm` Extra

`litellm` is **not** a core dependency of EvoTune. It is an optional extra (`pip install ".[litellm]"`) pinned to `litellm==1.113.2` in `pyproject.toml`.

In 2026, `litellm` experienced two PyPI supply-chain compromises:
- **March 24, 2026:** Malicious PyPI releases `1.82.7` and `1.82.8`.
- **October 21, 2026:** Malicious PyPI release `1.107.0` and affected container tags (`v1.107.0`, `latest`, `main-latest`, `main-stable`).

Never install unpinned `litellm` versions or floating container tags. If you enable `evotune[litellm]`, pin exact audited versions with integrity hashes and isolate API credentials. See [research/dependency_audit.md](research/dependency_audit.md) and [docs/providers.md](docs/providers.md) for details.

## Operational Guidance

- Keep local model servers (`Ollama`, `llama.cpp`) bound to `127.0.0.1` and up to date with security patches.
- Never load untrusted GGUF model files into `llama.cpp` or `Ollama`.
- Require explicit human review and approval before deploying any exported EvoTune configuration to production.
- Run security scans regularly (`bandit -r evotune`, `pip-audit`, `npm --prefix dashboard audit --audit-level=high`).
