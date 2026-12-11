# Licence & Attribution Documentation

EvoTune is licensed under the **Apache License, Version 2.0**.

- Full licence text: [LICENSE](../LICENSE) (official Apache License 2.0 text)
- Attribution notice: [NOTICE](../NOTICE)
- Verified third-party dependency inventory: [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)
- Full licence & security audit (checked 2026-12-12): [research/dependency_audit.md](../research/dependency_audit.md)

---

## Summary of Dependency Licence Compatibility

All direct Python core dependencies (`fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `pydantic`, `PyYAML`, `numpy`, `httpx`), dev/test tools (`pytest`, `playwright`), optional extras (`nevergrad`, `litellm` MIT core only), and dashboard packages (`next`, `react`, `tailwindcss`, `recharts`, `lucide-react`, `js-yaml`, `clsx`, `tailwind-merge`) use Apache-2.0-compatible permissive licences (`MIT`, `BSD-3-Clause`, `Apache-2.0`, `0BSD`, `CC0-1.0`, `Zlib`).

### Important Exclusions & Boundaries

1. **ES-at-Scale (`VsonicV/es-at-scale`) — EXCLUDED:** Uses the non-commercial **Academic Public License**, which is incompatible with Apache-2.0 distribution. It is strictly reference-only and must never be vendored, installed, or linked into EvoTune.
2. **LiteLLM Enterprise (`litellm/enterprise`, `litellm-enterprise`) — EXCLUDED:** Proprietary commercial licence. Only the MIT-licensed core SDK is referenced by the optional `evotune[litellm]` extra (pinned to `litellm==1.113.2`).
3. **External Local Model Runtimes & Model Weights:** `Ollama` and `llama.cpp` are external MIT-licensed binaries not bundled with EvoTune. Any model weights downloaded by users (for example Qwen2.5 GGUF files) carry their own separate licences and terms of use, which users are responsible for complying with.

---

## Redistribution Checklist

Before distributing binary releases or container images:
1. Retain [LICENSE](../LICENSE), [NOTICE](../NOTICE), and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
2. Preserve copyright and licence notices for MIT, BSD-3-Clause, and Apache-2.0 components.
3. Generate a full transitive dependency SBOM (e.g., via `pip-licenses` / CycloneDX and an npm licence checker) covering all installed transitive packages.
