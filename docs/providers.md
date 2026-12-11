# Model Provider Configuration Guide

EvoTune discovers providers through `evotune/runtime/registry.py`. The built-in `mock` provider works out of the box with zero API keys or downloads; all other providers are loaded lazily so unused optional dependencies are never required.

---

## Provider Overview

| Provider | Name | Status | Paid | Local | Env Vars |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Mock** | `mock` | Built-in, tested | No | Yes | None |
| **Ollama** | `ollama` | Tested live (`qwen2.5:0.5b`, `1.5b`) | No | Yes | `OLLAMA_HOST` (default `http://127.0.0.1:11434`) |
| **llama.cpp** | `llamacpp` | **Experimental** (HTTP adapter; unit-tested with mock transport, not live-benchmarked) | No | Yes | `LLAMACPP_HOST` (default `http://127.0.0.1:8080`) |
| **OpenAI-compatible** | `openai_compat` | **Experimental** (HTTP adapter; unit-tested with mock transport) | Depends on endpoint | Default local; remote requires `allow_remote=true` | `OPENAI_COMPAT_BASE_URL` (default `http://127.0.0.1:8080`), `OPENAI_COMPAT_API_KEY` |
| **LiteLLM** | `litellm` | Optional extra (`evotune[litellm]`), mocked unit tests only (no live paid runs) | Yes | No | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` (resolved by LiteLLM) |

### Usage & Cost Source Labels

Every response and aggregate metric carries explicit provenance labels (`ARCHITECTURE.md` §2):
- `token_source`: `measured` | `provider_reported` | `estimated`
- `cost_source`: `measured` | `provider_reported` | `estimated` | `unavailable`

Aggregates always report the **least reliable** label present across their calls.

---

## 1. Mock Provider (`mock`)

- **Models:** `mock-tiny`, `mock-small`, `mock-medium`, `mock-large`
- **Behaviour:** Deterministic rule-based simulator (`evotune/providers/mock.py`) reading conditional rules from the system prompt (e.g. `If the message mentions "refund", answer "billing".`). Removing task-critical rules reduces quality; removing filler reduces token counts.
- **Tokens & Cost:** Whitespace token counts (`token_source = "estimated"`). Simulated pricing is tracked as `cost_source = "estimated"` and does not enforce paid monetary blocks.
- **Limitations:** Synthetic only. When JSON output is requested, it emits `{"answer": "<label>"}` and cannot perform arbitrary multi-field structured extraction.

---

## 2. Ollama Provider (`ollama`)

Connects over localhost HTTP to an external [Ollama](https://ollama.com/) daemon (`evotune/providers/ollama.py`):
- Health & model discovery: `GET /api/tags`
- Generation: `POST /api/generate` (maps `temperature`, `top_p`, `num_predict`, `num_ctx`, `seed`, and `format: "json"`)
- Tokens: uses `prompt_eval_count` and `eval_count` (`provider_reported`), falling back to whitespace estimates if omitted.
- Cost: local inference has no API charge (`cost_source = "unavailable"`; electricity and hardware cost are unmeasured).
- Security: keep Ollama bound to `127.0.0.1:11434` and keep it updated (see `research/dependency_audit.md`).

### Standard Ollama Setup

```bash
# Start local Ollama server (bound to localhost by default)
ollama serve

# Pull a small CPU-friendly model
ollama pull qwen2.5:1.5b

# Verify EvoTune can see Ollama
curl -s http://127.0.0.1:11434/api/tags
```

Set `OLLAMA_HOST` if Ollama listens on a different localhost port (default `http://127.0.0.1:11434`).

### Ollama GGUF Import Fallback

In restricted or proxied network environments where `ollama pull` fails (for example, registry redirects resolving to a non-public IP through a proxy — observed on the EvoTune build box, see `DECISIONS.md` D008), you can import an official quantised GGUF model directly:

1. Download the official GGUF file (for example, Qwen2.5 Instruct `Q4_K_M` GGUF from Hugging Face) to a local directory, verifying its source and checksum.
2. Create a `Modelfile` pointing to the downloaded GGUF:

   ```text
   FROM ./qwen2.5-1.5b-instruct-q4_k_m.gguf
   ```

3. Register the model with Ollama:

   ```bash
   ollama create qwen2.5:1.5b -f Modelfile
   ```

4. Verify it appears in `ollama list` and `GET /v1/providers`.

> **Security note:** Never import or load untrusted GGUF files into Ollama or `llama.cpp` (GGUF parser CVEs have occurred in upstream releases; keep runtimes patched).

### Opt-In Live Ollama Integration Test

```bash
EVOTUNE_OLLAMA_LIVE=1 .venv/bin/pytest tests/integration/test_ollama_live.py
```

---

## 3. llama.cpp Provider (`llamacpp`, Experimental)

`LlamaCppProvider` (`evotune/providers/llamacpp.py`) subclasses `OpenAICompatProvider` and targets `llama-server`:
- Endpoint: `LLAMACPP_HOST` (default `http://127.0.0.1:8080`)
- Readiness probe: `GET /health` expecting `{"status": "ok"}`
- Inference: `POST /v1/chat/completions` and `GET /v1/models`
- Status: **Experimental** — unit-tested with mocked HTTP responses; **not yet live-benchmarked** on this box. Keep `llama.cpp` patched past `b12658` and do not load untrusted GGUF files.

---

## 4. OpenAI-Compatible Provider (`openai_compat`, Experimental)

`OpenAICompatProvider` (`evotune/providers/openai_compat.py`) connects to any self-hosted or custom server implementing `/v1/models` and `/v1/chat/completions`:
- Endpoint: `OPENAI_COMPAT_BASE_URL` (default `http://127.0.0.1:8080`; trailing `/v1` is stripped automatically).
- Optional bearer token: read from the environment variable named by `api_key_env` (default `OPENAI_COMPAT_API_KEY`). Never pass API keys in `provider_options`.
- Remote access gate: if `base_url` / `OPENAI_COMPAT_BASE_URL` points to a non-loopback host, EvoTune requires `"allow_remote": true` in the experiment configuration.
- Status: **Experimental** — unit-tested with mocked HTTP transport.

---

## 5. LiteLLM Remote Provider (`litellm`, Optional Extra)

`LiteLLMProvider` (`evotune/providers/litellm.py`) provides opt-in access to paid remote model APIs via the optional `litellm` SDK.

> **2026 Supply-Chain Security Warning:** `litellm` is intentionally **excluded** from EvoTune's core dependencies because PyPI `litellm` suffered two supply-chain compromises in 2026:
> - **March 24, 2026:** Malicious PyPI releases `1.82.7` and `1.82.8`.
> - **October 21, 2026:** Malicious PyPI release `1.107.0` and affected Docker tags (`v1.107.0`, `latest`, `main-latest`, `main-stable`).
>
> EvoTune's optional extra pins `litellm==1.113.2` in `pyproject.toml` (audited on 2026-12-12; see [research/dependency_audit.md](../research/dependency_audit.md)). Never install unpinned `litellm` versions, never enable `litellm/enterprise` (proprietary licence), and isolate credentials in a dedicated environment.

### Installing & Configuring `litellm`

```bash
.venv/bin/pip install ".[litellm]"
```

Export only the provider key(s) you intend to use (for example `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`).

### Mandatory Safety & Budget Gates

To prevent accidental spend or data egress, `LiteLLMProvider` enforces all three gates before every call:
1. `"allow_remote": true` must be explicitly set on the experiment.
2. `"budget": {"max_cost_usd": <positive number>}` must be `> 0`.
3. The selected `model` must exist in `evotune/providers/pricing.yaml` with valid input/output prices per 1,000 tokens so `BudgetLedger` can conservatively reserve worst-case cost before calling the API.

Bundled illustrative models in `evotune/providers/pricing.yaml` (verify current vendor pricing before live paid use):
- `openai/gpt-4o-mini`
- `anthropic/claude-3-haiku-20240307`
- `gemini/gemini-2.0-flash`

> **Test status:** `LiteLLMProvider` is covered by unit and integration tests using mocked `litellm.completion` responses (`tests/unit/test_providers_litellm.py`). **No live paid API calls have been executed** (no paid budget approved for v0.1.0-rc).
