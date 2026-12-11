# Third-Party Notices

EvoTune is intended for distribution under the **Apache License 2.0**. This file lists the direct third-party dependencies used (or planned as optional/frontend dependencies) by EvoTune, along with their SPDX licence identifiers and upstream sources.

All licence and version metadata below was verified on **2026-12-12** against installed `.venv` package metadata and upstream PyPI/npm/GitHub pages.

---

## 1. Direct Python Core & Runtime Dependencies

| Package | Version (venv) | SPDX Licence | Upstream Repository / Homepage | Apache-2.0 Compatible |
| :--- | :--- | :--- | :--- | :--- |
| `fastapi` | `0.167.0` | `MIT` | https://github.com/fastapi/fastapi | Yes |
| `uvicorn` | `0.56.0` | `BSD-3-Clause` | https://github.com/Kludex/uvicorn | Yes |
| `sqlalchemy` | `2.1.10` | `MIT` | https://www.sqlalchemy.org | Yes |
| `alembic` | `1.20.1` | `MIT` | https://alembic.sqlalchemy.org | Yes |
| `pydantic` | `2.14.4` | `MIT` | https://github.com/pydantic/pydantic | Yes |
| `PyYAML` | `6.0.4` | `MIT` | https://github.com/yaml/pyyaml | Yes |
| `numpy` | `2.5.5` | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | https://github.com/numpy/numpy | Yes |
| `nevergrad` | `1.0.12` | `MIT` | https://github.com/facebookresearch/nevergrad | Yes |
| `httpx` | `0.29.0` | `BSD-3-Clause` | https://github.com/encode/httpx | Yes |

## 2. Direct Python Development & Testing Dependencies

| Package | Version (venv) | SPDX Licence | Upstream Repository / Homepage | Apache-2.0 Compatible |
| :--- | :--- | :--- | :--- | :--- |
| `pytest` | `9.2.0` | `MIT` | https://github.com/pytest-dev/pytest | Yes |

## 3. Optional Python Dependencies (Not Required for Core or Tests)

| Package | Version Checked / venv | SPDX Licence | Upstream Repository / Homepage | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `litellm` | `1.113.2` (venv) | `MIT` (core only) | https://github.com/BerriAI/litellm | Optional extra only (`evotune[litellm]`); pin exact version + SHA-256 hashes due to 2026 PyPI supply-chain incidents. Exclude proprietary `/enterprise` modules. |
| `optuna` | `5.0.0` (PyPI) | `MIT` | https://github.com/optuna/optuna | Not installed; optional future HPO extra if TPE/pruning is added post-MVP. |

## 4. External Optional Local Inference Runtimes (Out-of-Process, Not Bundled)

| Software | Version Checked | SPDX Licence | Upstream Repository | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `Ollama` | `v0.40.21` | `MIT` | https://github.com/ollama/ollama | User-installed external daemon accessed over localhost HTTP. Downloaded model weights carry their own separate licences. |
| `llama.cpp` | `v1.0.0` / `b131xx` | `MIT` | https://github.com/ggml-org/llama.cpp | User-installed external C/C++ runtime accessed over OpenAI-compatible HTTP. Downloaded GGUF model weights carry their own separate licences. |

## 5. Dashboard Frontend & E2E Dependencies (Planned Web UI Workspace)

| Package | Latest Checked (2026-12-12) | SPDX Licence | Upstream Repository / Registry | Apache-2.0 Compatible |
| :--- | :--- | :--- | :--- | :--- |
| `next` | `16.5.1` | `MIT` | https://github.com/vercel/next.js | Yes |
| `react` | `19.3.1` | `MIT` | https://github.com/facebook/react | Yes |
| `tailwindcss` | `4.3.5` | `MIT` | https://github.com/tailwindlabs/tailwindcss | Yes |
| `recharts` | `3.11.3` | `MIT` | https://github.com/recharts/recharts | Yes |
| `shadcn/ui` (`shadcn` CLI) | `4.24.1` (CLI) | `MIT` (core registry) | https://github.com/shadcn-ui/ui | Yes (core copy-in components only) |
| `playwright` | `1.66.0` | `Apache-2.0` | https://github.com/microsoft/playwright | Yes (dev/E2E test dependency) |

---

## 6. Excluded / Reference-Only Repositories (Not Distributed)

The following repositories from PRD §12 were reviewed during the dependency audit ([research/dependency_audit.md](research/dependency_audit.md)) and are **not** installed, vendored, or distributed with EvoTune:

- **ES-at-Scale** (`VsonicV/es-at-scale`) — **Academic Public License** (non-commercial; **incompatible with Apache-2.0 distribution**; must never be vendored).
- **GEPA** (`gepa-ai/gepa` / `CerebrasResearch/gepa`) — `MIT` (reference-only).
- **DSPy** (`stanfordnlp/dspy`) — `MIT` (reference-only).
- **OpenAI ES** (`openai/evolution-strategies-starter`) — `MIT` (archived; reference-only).
- **EvoTorch** (`nnaisense/evotorch`) — `Apache-2.0` (rejected for MVP).
- **CAMEL-AI** (`camel-ai/camel`) — `Apache-2.0` (rejected for MVP).
- **OASIS** (`camel-ai/oasis`) — `Apache-2.0` (rejected for MVP).

---

## 7. Attribution & Redistribution Notice Obligations

- **MIT-licensed components:** Retain the respective copyright notices and MIT permission notice in any redistributed source or binary distributions.
- **BSD-3-Clause-licensed components** (`uvicorn`, `httpx`, `numpy`): Retain the copyright notice, list of conditions, and disclaimer, and do not use the names of copyright holders or contributors to endorse or promote derived products without specific prior written permission.
- **Apache-2.0-licensed components** (`playwright`): Retain copyright, patent, trademark, attribution notices, and any upstream `NOTICE` files where applicable.
- **Transitive dependencies:** Before cutting a release artifact or container image, regenerate a full SBOM (e.g., via `pip-licenses` / `cyclonedx-bom` and `license-checker` for Node) to capture all transitive dependency notices alongside this direct-dependency manifest.
