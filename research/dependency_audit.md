# EvoTune Dependency Audit

- **Audit Date:** 2026-12-12
- **Target Project Licence:** Apache-2.0 (per PRD §12.1)
- **Target Runtime:** Python 3.11+ (workspace venv: Python 3.13, CPU-first, zero-key mock provider required for tests)
- **Policy:** Prefer the smallest viable dependency set; verify availability, SPDX licence, maintenance, CPU compatibility, security advisories, Apache-2.0 compatibility, and overlap before adopting any dependency. Any field that could not be directly verified on 2026-12-12 is explicitly marked `unverified`.

---

## 1. Executive Summary of Decisions

| Category | Adopt | Optional | Reference-Only | Reject |
| :--- | :--- | :--- | :--- | :--- |
| **PRD §12 Repositories (12)** | Nevergrad | Optuna, llama.cpp, Ollama, LiteLLM | ES-at-Scale, GEPA, DSPy, OpenAI ES | EvoTorch, CAMEL-AI, OASIS |
| **Python Libraries (11)** | fastapi, uvicorn, sqlalchemy, alembic, pydantic, pyyaml, numpy, nevergrad, httpx, pytest | litellm (installed `1.113.2` in current venv; move to optional extra) | — | — |
| **Dashboard Stack (6)** | next, react, tailwindcss, recharts, shadcn/ui, playwright | — | — | — |

Key governance findings:
1. **Licence blocker (`ES-at-Scale`):** `VsonicV/es-at-scale` uses the **Academic Public License** (non-commercial / academic research only). It is **incompatible with Apache-2.0 commercial distribution** and must never be vendored or linked as a dependency.
2. **Supply-chain risk (`LiteLLM`):** `litellm` suffered **two separate malicious PyPI/container supply-chain compromises in 2026** (`1.82.7`, `1.82.8` on 2026-03-24; `1.107.0` on 2026-10-21). See [Section 5: LiteLLM 2026 Security Incidents & Mitigation](#5-litellm-2026-security-incidents--mitigation).
3. **Repository relocation (`GEPA`):** PRD §12 cites `https://github.com/CerebrasResearch/gepa` (initial paper artifact), while active development moved to `https://github.com/gepa-ai/gepa`.
4. **Archived repository (`OpenAI ES`):** `openai/evolution-strategies-starter` was archived read-only on 2026-04-08 (last commit `951f199`, ~8 years ago).

---

## 2. PRD §12 Repositories Audit (12 Repositories)

All repositories were checked on **2026-12-12**.

| Repository & URL | Availability | Licence (SPDX) | Latest Version / Commit Seen (Checked 2026-12-12) | Maintenance Status | CPU Compatibility & Install Requirements | Known Security Issues | Apache-2.0 Compatible | Overlap | Decision & One-Line Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ES-at-Scale** `https://github.com/VsonicV/es-at-scale` | Available (GitHub, ~410+ stars) | Non-SPDX: `Academic Public License` (non-commercial) | Exact HEAD commit `unverified` (2026-12-12) | Active research repo (2025–2026) | **No (impractical for MVP):** Requires GPU cluster & PyTorch/vLLM for billion-param weight ES | None verified (2026-12-12) | **No** (commercial use requires separate licence) | Overlaps conceptually with ES theory; distinct weight-space scope | **reference-only** — Full-parameter weight ES needs GPU clusters and its Academic Public License is incompatible with Apache-2.0. |
| **GEPA** `https://github.com/CerebrasResearch/gepa` (moved to `https://github.com/gepa-ai/gepa`) | Available (GitHub & PyPI `gepa`) | `MIT` | PyPI `0.1.4` (2026-12-12) | Actively maintained under `gepa-ai/gepa` | **Yes (CPU):** Pure Python + LLM API calls | None verified (2026-12-12) | **Yes** | Overlaps with EvoTune prompt evolution engine | **reference-only** — Reflective Pareto prompt evolution informs post-MVP operators without adding external orchestration lock-in. |
| **DSPy** `https://github.com/stanfordnlp/dspy` | Available (GitHub & PyPI `dspy`) | `MIT` | PyPI `3.5.0` (released 2026-11-10; checked 2026-12-12) | Actively maintained | **Yes (CPU):** Python framework with moderate dependency tree (LiteLLM, Optuna, etc.) | Transitive exposure when using default LiteLLM integration (see §5) | **Yes** | Direct overlap with EvoTune prompt/flow compiler & optimizer | **reference-only** — Heavy declarative LM compiler duplicates EvoTune's transparent, DB-backed discrete evolution engine. |
| **Nevergrad** `https://github.com/facebookresearch/nevergrad` | Available (GitHub & PyPI `nevergrad`) | `MIT` | PyPI `1.0.12` (released 2025-04-23; installed `1.0.12`; checked 2026-12-12) | Low-cadence maintenance (stable; last PyPI release Apr 2025) | **Yes (CPU):** Pure Python + NumPy/SciPy (`cma` optional); lightweight on CPU | None verified (2026-12-12) | **Yes** | Overlaps with Optuna & EvoTorch for continuous black-box search | **adopt** — MIT-licensed, CPU-native gradient-free optimizer (`1.0.12` installed) supplying CMA-ES/ES for continuous inference params. |
| **EvoTorch** `https://github.com/nnaisense/evotorch` | Available (GitHub & PyPI `evotorch`) | `Apache-2.0` | PyPI `0.6.1` (checked 2026-12-12) | Low-cadence / periodic releases | **Partial:** Runs on CPU via PyTorch, but pulls heavy PyTorch + optional Ray stack designed for GPU tensor neuroevolution | None verified (2026-12-12) | **Yes** | Overlaps with Nevergrad and custom NumPy ES | **reject** — Pulls multi-GB PyTorch/Ray runtime built for tensor neuroevolution, violating MVP CPU-first minimal dependency policy. |
| **OpenAI ES** `https://github.com/openai/evolution-strategies-starter` | Available (GitHub, **archived**) | `MIT` | Commit `951f199` (~8 years ago; archived 2026-04-08; checked 2026-12-12) | **Unmaintained / Archived** (read-only) | Legacy Python/TensorFlow/Redis RL starter; incompatible with modern Python 3.13 stack | Legacy unmaintained dependencies (do not install) | **Yes** | Historical reference for Salimans et al. (2017) ES | **reference-only** — Archived historical RL starter repo (read-only since Apr 2026); useful only as algorithmic background. |
| **Optuna** `https://github.com/optuna/optuna` | Available (GitHub & PyPI `optuna`) | `MIT` | PyPI `5.0.0` (released Sep 2026; checked 2026-12-12) | Actively maintained | **Yes (CPU):** Pure Python + NumPy/SQLAlchemy/Alembic | None verified (2026-12-12) | **Yes** | Overlaps with Nevergrad for hyperparameter optimization | **optional** — Well-maintained MIT HPO library overlapping with Nevergrad; defer to optional extra if TPE/pruning is needed later. |
| **llama.cpp** `https://github.com/ggml-org/llama.cpp` | Available (GitHub) | `MIT` | `v1.0.0` milestone (Nov 2026) & rolling build tags `b131xx` (e.g. `b13171`; checked 2026-12-12) | Very actively maintained | **Yes (CPU-first):** Native C/C++ quantized CPU inference; external binary/server | 2025–2026 CVEs in GGUF/RPC/grammar parsers (`CVE-2026-137567`, `CVE-2026-133710`, `CVE-2026-126976`, `CVE-2026-131834`, `CVE-2025-71439`); patch past `b12658` and do not load untrusted GGUF files | **Yes** | Overlaps with Ollama as local inference runtime | **optional** — External MIT CPU inference runtime invoked over OpenAI-compatible HTTP; not required as a Python dependency. |
| **Ollama** `https://github.com/ollama/ollama` | Available (GitHub) | `MIT` (core runtime; model weights carry separate licences) | `v0.40.21` stable / `v0.40.22` pre-release (checked 2026-12-12) | Very actively maintained | **Yes (CPU & GPU):** External Go/C++ daemon wrapping llama.cpp; invoked via HTTP | 2025–2026 CVEs (`CVE-2026-5757`, `CVE-2026-7482`, `CVE-2026-15685`, `CVE-2026-85180`, `CVE-2025-63389`, `CVE-2025-0317`); bind to localhost only and keep updated | **Yes** (core; users must check model licences) | Overlaps with llama.cpp for local serving | **optional** — External MIT local model server accessed over localhost HTTP (`httpx`); optional for local runs and unused in mock tests. |
| **LiteLLM** `https://github.com/BerriAI/litellm` | Available (GitHub & PyPI `litellm`) | `MIT` (core); proprietary commercial licence for `/enterprise` & `litellm-enterprise` | PyPI `1.113.2` (Dec 2026; `1.114.0rc1` pre-release; installed `1.113.2`; checked 2026-12-12) | Actively maintained (rapid release cadence) | **Yes (CPU):** Python HTTP client wrapper with large transitive dependency tree | **Critical:** Two 2026 supply-chain compromises (`1.82.7`/`1.82.8` Mar 2026; `1.107.0` Oct 2026); see §5 | **Yes** (MIT core only; exclude `/enterprise`) | Overlaps with direct `httpx` OpenAI-compatible provider client | **optional** — Repeated 2026 PyPI supply-chain compromises warrant gating behind an optional extra with strict hash pinning. |
| **CAMEL-AI** `https://github.com/camel-ai/camel` | Available (GitHub & PyPI `camel-ai`) | `Apache-2.0` | PyPI `0.2.90` stable (Mar 2026) / `0.2.91a6` pre-release (checked 2026-12-12) | Actively maintained | **Yes (CPU):** Heavy Python multi-agent stack with broad optional integrations | None verified (2026-12-12) | **Yes** | Overlaps with EvoTune's minimal agent/flow execution harness | **reject** — Heavy multi-agent framework adds unnecessary transitive bloat for EvoTune's schema-driven agent/flow MVP. |
| **OASIS** `https://github.com/camel-ai/oasis` | Available (GitHub & PyPI `camel-oasis`) | `Apache-2.0` | PyPI `0.2.6` (late 2026; checked 2026-12-12) | Actively maintained | **Yes (CPU):** Depends on CAMEL-AI + social-graph simulation components | None verified (2026-12-12) | **Yes** | Specialized social simulation; outside EvoTune MVP scope | **reject** — Social-network multi-agent simulator is outside EvoTune's prompt, parameter, agent, and flow optimization scope. |

---

## 3. Core Python Libraries Audit (11 Libraries in Use)

Installed versions were verified directly from `.venv/bin/python` (`importlib.metadata`) and checked against PyPI on **2026-12-12**.

| Library | Availability | Licence (SPDX) | Installed (venv) | Latest Seen on PyPI (Checked 2026-12-12) | Maintenance Status | CPU Compatibility | Known Security Issues | Apache-2.0 Compatible | Overlap | Decision & One-Line Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **fastapi** | PyPI & GitHub | `MIT` | `0.167.0` | `0.167.0` (2026-12-10) | Actively maintained | Yes (CPU) | Monitor Starlette advisories (`CVE-2026-48710` Host header bypass, `CVE-2026-48817` method confusion); older FastAPI `<0.115.8` targeted (`CVE-2026-2978`); keep `>=0.167.0` + patched Starlette | Yes | None (standard ASGI web API per PRD §11) | **adopt** — Core OpenAPI/Swagger backend framework specified in PRD §11; current version is up to date. |
| **uvicorn** | PyPI & GitHub | `BSD-3-Clause` | `0.56.0` | `0.56.0` (2026-12-07) | Actively maintained (Py 3.11+ min) | Yes (CPU) | Never enable `--reload` in production containers (amplifies file-write bugs to RCE, e.g., `CVE-2025-27519` pattern) | Yes | None (ASGI server for FastAPI) | **adopt** — Standard lightweight ASGI server for FastAPI; disable `--reload` outside local dev. |
| **sqlalchemy** | PyPI & GitHub | `MIT` | `2.1.10` | `2.1.10` (2026-12-04) | Actively maintained (Py 3.11+ min) | Yes (CPU) | No direct core CVEs verified (2026-12-12); always use parameterized queries (avoid unvalidated dynamic identifiers) | Yes | None (DB abstraction per PRD §11) | **adopt** — Mature MIT ORM/Core database layer for SQLite persistence and migration safety. |
| **alembic** | PyPI & GitHub | `MIT` | `1.20.1` | `1.20.1` (2026-10-21) | Actively maintained | Yes (CPU) | None verified (2026-12-12) | Yes | None (SQLAlchemy migration companion) | **adopt** — Standard schema migration tool paired with SQLAlchemy 2.1. |
| **pydantic** | PyPI & GitHub | `MIT` | `2.14.4` | `2.14.4` (2026-11-19) | Actively maintained | Yes (CPU, Rust `pydantic-core` wheels) | None verified for `2.14.4` (2026-12-12) | Yes | None (schema validation per PRD §11) | **adopt** — Fast, strict schema validation for API contracts, configs, and candidate genomes. |
| **pyyaml** | PyPI & GitHub | `MIT` | `6.0.4` | `6.0.4` (2026-11-20) | Maintained | Yes (CPU) | Never use `yaml.load()` on untrusted input; `CVE-2026-142207` (sexagesimal quadratic DoS in `safe_load` up to `6.0.4`) — enforce strict payload size limits on YAML uploads | Yes | None (YAML config parsing) | **adopt** — Standard YAML loader; restrict strictly to `yaml.safe_load()` with input-size caps. |
| **numpy** | PyPI & GitHub | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | `2.5.5` | `2.5.5` stable (2026-11-15; `2.6.0rc1` pre-release) | Actively maintained | Yes (CPU) | None verified for `2.5.5` (2026-12-12) | Yes | None (core numerical array library) | **adopt** — Essential CPU numerical foundation for metrics, statistics, and ES/Nevergrad arrays. |
| **nevergrad** | PyPI & GitHub | `MIT` | `1.0.12` | `1.0.12` (2025-04-23) | Low-cadence maintenance | Yes (CPU) | None verified (2026-12-12) | Yes | Overlaps with Optuna / EvoTorch | **adopt** — Provides CMA-ES and gradient-free continuous optimizers without GPU/PyTorch overhead. |
| **litellm** | PyPI & GitHub | `MIT` (core); proprietary `/enterprise` | `1.113.2` | `1.113.2` stable (Dec 2026; `1.114.0rc1` pre-release) | Actively maintained | Yes (CPU) | **Critical:** Malicious PyPI releases `1.82.7`, `1.82.8` (Mar 2026) and `1.107.0` (Oct 2026); see §5 | Yes (MIT core only) | Overlaps with direct `httpx` OpenAI-compatible client | **optional** — Keep out of required core deps; offer as pinned/hashed extra `evotune[litellm]` while defaulting to `httpx` + mock provider. |
| **httpx** | PyPI & GitHub | `BSD-3-Clause` | `0.29.0` | `0.29.0` (late Nov 2026) | Actively maintained | Yes (CPU) | None verified for `0.29.0` (2026-12-12) | Yes | Replaces heavier SDKs for Ollama/llama.cpp/OpenAI-compatible HTTP | **adopt** — Clean sync/async HTTP client for local/remote model adapters and FastAPI test client. |
| **pytest** | PyPI & GitHub | `MIT` | `9.2.0` | `9.2.0` (2026-10-27) | Actively maintained | Yes (CPU) | None verified (2026-12-12) | Yes | None (test runner per PRD §11) | **adopt** — Standard Python unit/integration test runner (dev/test dependency only). |

*Note on SciPy:* PRD §11 lists "NumPy and SciPy". SciPy is not currently installed in `.venv` and should remain omitted unless a concrete statistical test or optimizer strictly requires it.

---

## 4. Dashboard Stack Audit (6 Packages)

All packages were checked on npm/GitHub on **2026-12-12**. None are Python backend dependencies; they are isolated to the frontend/E2E workspace.

| Package | Availability | Licence (SPDX) | Latest Version Seen (Checked 2026-12-12) | Maintenance Status | CPU Compatibility | Known Security Issues | Apache-2.0 Compatible | Overlap | Decision & One-Line Reason |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **next** (Next.js) | npm & GitHub (`vercel/next.js`) | `MIT` | `16.5.1` (Active LTS; `15.x` Maintenance LTS) | Very actively maintained | Yes (CPU, Node.js) | Multiple 2026 advisories in older patches (image optimization SSRF `CVE-2026-94483`, Windows filesystem RCE `CVE-2026-75604`, `sharp`/`libheif` RCEs, cache/middleware issues); pin to latest `16.5.x`+ and disable unused image proxy features | Yes | None (PRD §11 frontend framework) | **adopt** — PRD §11 React framework; stay current on `16.x` LTS patches and restrict image/proxy endpoints. |
| **react** | npm & GitHub (`facebook/react`) | `MIT` | `19.3.1` | Very actively maintained | Yes (CPU, browser/Node.js) | None verified for `19.3.1` (2026-12-12) | Yes | None (PRD §11 UI runtime) | **adopt** — Standard UI library required by Next.js, Recharts, and shadcn/ui. |
| **tailwindcss** | npm & GitHub (`tailwindlabs/tailwindcss`) | `MIT` | `4.3.5` | Very actively maintained | Yes (CPU, build-time CSS) | None verified (2026-12-12) | Yes | None (PRD §11 styling) | **adopt** — Utility-first CSS framework required by PRD §11 and shadcn/ui. |
| **recharts** | npm & GitHub (`recharts/recharts`) | `MIT` | `3.11.3` | Actively maintained | Yes (CPU, SVG/browser) | None verified for `3.11.3` (2026-12-12) | Yes | None (PRD §11 charts) | **adopt** — Lightweight React charting library for fitness curves, Pareto plots, and baseline comparisons. |
| **shadcn/ui** | GitHub (`shadcn-ui/ui`) & npm CLI (`shadcn`) | `MIT` (core components; third-party "Pro" registries may differ) | CLI `4.24.1` (copy-in component registry) | Very actively maintained | Yes (CPU, source-owned TSX) | None verified for core components (2026-12-12); audit underlying Radix/utility packages in `package-lock.json` | Yes | None (PRD §11 UI components) | **adopt** — Copy-owned MIT React components with zero proprietary UI runtime lock-in. |
| **playwright** | npm & GitHub (`microsoft/playwright`) | `Apache-2.0` | `1.66.0` | Very actively maintained | Yes (CPU headless browsers) | None verified for `1.66.0` (2026-12-12) | Yes | None (PRD §11 E2E testing) | **adopt** — Apache-2.0 headless browser E2E testing suite for dashboard verification (dev/test only). |

---

## 5. LiteLLM 2026 Security Incidents & Mitigation

### Verified Incident Facts (Checked 2026-12-12)

In 2026, `litellm` experienced **two distinct supply-chain compromises** resulting in malicious artifacts on PyPI (and container registries in October):

1. **March 24, 2026 — PyPI `litellm==1.82.7` and `1.82.8`**
   - **Root Cause:** Compromised third-party GitHub Action (Trivy) in the CI/CD pipeline, attributed to the *TeamPCP* campaign, allowing attackers to publish backdoored wheels to PyPI.
   - **Window:** Live for ~40 minutes before quarantine/removal; maintainers subsequently shipped `1.83.0` from a hardened pipeline.
   - **Payload:** `1.82.7` injected malicious code into `proxy_server.py`; `1.82.8` additionally included `litellm_init.pth` to auto-execute on Python startup, harvesting cloud keys, SSH keys, database passwords, and Kubernetes secrets (a spawning bug also caused fork-bomb CPU exhaustion on some hosts).

2. **October 21, 2026 — PyPI `litellm==1.107.0` and Docker tags (`v1.107.0`, `latest`, `main-latest`, `main-stable`)**
   - **Root Cause:** Compromised release pipeline using stolen GitHub credentials against a malicious fork.
   - **Window:** Active for ~2 hours before removal from PyPI, Docker Hub, and GHCR.
   - **Payload:** Dropped startup persistence files outside the `litellm` namespace (`cook.pth`, `cook.py`, `sitecustomize.py`) that executed on *any* Python interpreter launch, harvesting cloud credentials, AWS instance metadata/roles, and API keys while installing an hourly remote-code loader (`/tmp/remote_code_loader.lock`).

### Workspace Status & Mandatory Engineering Controls

- **Current Workspace Status:** `.venv` has `litellm==1.113.2` installed (Dec 2026 release line), which is **not** one of the compromised versions (`1.82.7`, `1.82.8`, `1.107.0`).
- **Mandatory Controls for EvoTune:**
  1. **Make LiteLLM optional (`pip install evotune[litellm]`):** Do not include `litellm` in core `dependencies`. Core EvoTune must run with the built-in zero-key `MockProvider` and direct `httpx` adapters for OpenAI-compatible, Ollama, and `llama.cpp` endpoints.
  2. **Strict version + SHA-256 hash pinning:** Whenever `litellm` is installed (CI, Docker, or local extras), pin an exact audited version (e.g., `litellm==1.113.2`) with `--require-hashes` / lockfile integrity verification (`uv.lock` or `pip --require-hashes`). Never install floating versions or unpinned Docker tags (`latest`, `main-latest`, `main-stable`).
  3. **Exclude enterprise components:** Never vendor or enable `litellm/enterprise` or `litellm-enterprise` (proprietary licence).
  4. **Credential isolation:** Never store production or cloud credentials in development/test environments; rotate all credentials immediately if any compromised version is ever detected in build history.
