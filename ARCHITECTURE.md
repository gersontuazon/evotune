# EvoTune architecture & contracts

Status: authoritative contract for T03 (API/storage), T04 (providers), T05 (dashboard).
Core code in `evotune/` is the source of truth; if this doc disagrees with code, the code wins. Report any mismatch in BLOCKERS.md.

## 1. Module map

```
evotune/
  __init__.py            __version__, EVALUATOR_VERSION (part of cache key)
  cli.py                 python -m evotune.cli run CONFIG.yaml [--out DIR] | engines
  report.py              render_markdown, export_config(json|yaml), metrics_csv, savings_calculator, write_outputs
  core/
    config.py            ExperimentConfig (PRD §14.2 payload + §8.2 defaults); reused by API as request model
    types.py             Candidate, DatasetRecord, ExecutionTrace, EvalResult, AggregateEval, ExperimentStatus
    fitness.py           FitnessParams, compute_fitness -> FitnessResult (PRD §9, zero-denominator rules)
    budget.py            BudgetLedger, Reservation, BudgetExhausted / PaidRequestBlocked / PricingUnavailable
    evaluator.py         ExecContext (the only path to a model call), scorers, Evaluator
    population.py        Population (archive + fingerprint dedup index)
    selection.py         rank, select_elites, tournament_select
    mutation.py          make_offspring (crossover/mutation), llm_rewrite_text (optional, OFF by default)
    evolution.py         EvolutionRunner, ExperimentResult, split_holdout
    states.py            state machine TRANSITIONS, validate_transition
    dataset.py           load_records (.jsonl/.json/.yaml via safe_load), parse_records
  engines/
    __init__.py          get_engine(name, exp_cfg), available_engines()
    base.py              Engine protocol + BaseEngine
    evo_prompt.py        EvoPrompt (P0)         evo_agent.py  EvoAgent (P0)
    evo_model.py         EvoModel (P0, inference config only; weight evolution = NotImplementedError, EXPERIMENTAL)
    evo_flow.py          EvoFlow (P0, DAG)      evo_swarm.py  EvoSwarm (P1, EXPERIMENTAL)
    tools.py             deterministic tool stubs + run_tool(allowlist); no shell/file/network
  providers/
    base.py              Provider ABC, GenerateRequest/Response, ModelInfo, ProviderCapabilities, errors
    mock.py              MockProvider (deterministic, no keys)
  runtime/
    cache.py             EvalCache + make_cache_key (NFR-003)
    checkpoint.py        CheckpointStore (JSON, atomic writes)
    registry.py          get_provider(name, **opts): mock built in; ollama/litellm/llamacpp lazily from evotune.providers.<name>
```

Layering: API → runner (`core/evolution.py`) → engine → `ExecContext.generate` → provider. Engines never call providers directly.
Every model call goes through the ledger (reserve → execute → reconcile/release).

## 2. Core interfaces

### Provider (`providers/base.py`)
```python
class Provider(ABC):
    name: str; is_paid: bool
    def capabilities(self) -> ProviderCapabilities
    def list_models(self) -> list[ModelInfo]          # id, context_length, prices per 1k, price_source, quantizations, local
    def generate(self, req: GenerateRequest) -> GenerateResponse
    def estimate_max_cost(self, req) -> float | None  # None => unknown pricing => paid request rejected
    def count_tokens(self, text) -> int               # default: whitespace (label "estimated")
    def model_version(self, model) -> str             # part of cache key
# errors: ProviderError (retryable), ProviderUnavailable (not retried), ProviderTimeout(ProviderError)
GenerateRequest:  model, system, prompt, temperature, top_p, max_tokens, context_length, quantization, seed, timeout_s, response_format, metadata
GenerateResponse: text, model, input_tokens, output_tokens, token_source, cost_usd, cost_source, latency_s, finish_reason, raw
```
Labels: `token_source ∈ {measured, provider_reported, estimated}`; `cost_source ∈ {measured, provider_reported, estimated, unavailable}`.
Aggregates use the *least reliable* label present. T04 providers: register in `runtime/registry.py::_LAZY` (class names `OllamaProvider`, `LiteLLMProvider`, `LlamaCppProvider`).
Secrets: from env only, never in `GenerateResponse.raw`, logs or exports.

### Engine (`engines/base.py`)
```python
name: str; experimental: bool; description: str
bind(exp: ExperimentConfig)
validate_baseline(baseline: dict) -> list[str]          # violations; also captures baseline for constraints
initial_population(baseline, size, rng) -> list[(config, operator)]
mutate(cfg, rng) -> (config, operator_name)
crossover(a, b, rng) -> config
validate(cfg) -> list[str]                              # non-empty => candidate "invalid", never evaluated
execute(cfg, record, provider, ctx: ExecContext) -> ExecutionTrace
export(cfg) -> dict                                     # strips internal keys ("_es", ...)
```
Baseline config shapes: prompt `{system_prompt, must_keep?}`; agent `{system_prompt, model, tools[], max_output_tokens, context_utilisation, tool_call_limit, memory_policy, memory_k, retry_limit, reasoning_budget, temperature, max_steps}`; model `{model, temperature, top_p, max_tokens, context_length, quantization, system_prompt, routing?}`; flow `{nodes[{id,type,prompt,model,tool,depends_on,optional,retries,parallel}], output, context, order?}`; swarm `{agents[{role,instructions,model}], rounds, topology, termination}`.

### Runner (`core/evolution.py`)
```python
EvolutionRunner(config, dev_records, holdout_records=None, *, provider=None, engine=None, cache=None,
                checkpoint_store=None, experiment_id=None, on_event=None, on_generation=None,
                should_stop=None, clock=time.monotonic, max_retries=1)
  .run(resume_from: dict | None = None) -> ExperimentResult
  .checkpoint() -> dict        # JSON-safe; saved after every generation if checkpoint_store given
```
Callbacks: `on_event(type: str, event: dict)`, `on_generation(stats: dict)`, `should_stop() -> bool` (polled between generations).
If `holdout_records is None`, dev is split deterministically by `holdout_fraction` + seed. Holdout is evaluated **only after search ends**, for baseline and best only (ledger category `validation`).
Mutation semantics: crossover with p=`crossover_probability`; mutation with p=`mutation_probability` and always when the child would be a clone of a known config.
Budget categories: `baseline, generation, evaluation, mutation, validation, retry, judge`. Monetary limit applies to paid providers; simulated (estimated) mock costs are tracked but not limited.

### Fitness (PRD §9)
`F = wT(1 − T/T0) + wC(1 − C/C0)`, feasible iff `Q ≥ Qmin`, `Qmin = max(retention·Q0, absolute?)`, valid output and no violations.
T, C = mean tokens / mean cost per dev record. C0 = 0 or cost unavailable → cost term off, wT = 1. T0 = 0 → token term off. Both off → F = 0, `flagged`.

## 3. Experiment states (PRD §14.1)

| from | allowed to |
|---|---|
| draft | queued, validation_failed |
| queued | running, stopped, validation_failed, failed |
| running | stopping, completed, failed, budget_exhausted, validation_failed, stopped |
| stopping | stopped, completed, failed, budget_exhausted |
| stopped | queued (resume) |
| budget_exhausted | queued (resume after raising budget) |
| failed | queued (resume from last checkpoint) |
| validation_failed | draft (edit config) |
| completed | — (terminal) |

`POST /start` on a non-`draft` experiment → 409. Duplicate starts must not launch twice (API holds a per-experiment lock; state check + transition atomically in one DB transaction).

## 4. REST API contract (PRD §14) — base `/`, JSON, ISO-8601 UTC timestamps, ids are UUID4 strings

Error shape (all non-2xx): `{"error": {"code": "not_found|conflict|validation_error|budget|internal", "message": str, "details": any}}`. 404 unknown id, 409 invalid transition, 422 validation, 413 upload too large.

| Method & path | Request | Response 2xx |
|---|---|---|
| GET /health | – | `{"status":"ok","version":"0.1.0","db":"ok"}` |
| GET /v1/engines | – | `{"engines":[{"name":"prompt","description":str,"experimental":false,"priority":"P0"}]}` |
| GET /v1/providers | – | `{"providers":[{"name":"mock","available":true,"is_paid":false,"local":true,"capabilities":{...},"models":[ModelInfo]}]}` |
| POST /v1/datasets | multipart `file` (.jsonl/.json/.yaml, ≤50 MB) + `name`, optional `split` (dev\|holdout) — or JSON `{"name", "records":[{id?,input,expected?,metadata?}]}` | 201 `Dataset` |
| GET /v1/datasets | `?limit&offset` | `{"items":[Dataset],"total":int}` |
| POST /v1/experiments | `ExperimentConfig` JSON (§5) | 201 `Experiment` (status `draft`) |
| GET /v1/experiments | `?status&engine&limit&offset` | `{"items":[ExperimentSummary],"total":int}` |
| GET /v1/experiments/{id} | – | `Experiment` |
| POST /v1/experiments/{id}/start | – | 202 `Experiment` (status `queued`) |
| POST /v1/experiments/{id}/stop | – | 202 `Experiment` (status `stopping`) |
| POST /v1/experiments/{id}/resume | optional `{"budget": Budget}` | 202 `Experiment` (status `queued`) |
| GET /v1/experiments/{id}/metrics | – | `Metrics` |
| GET /v1/experiments/{id}/candidates | `?generation&status&feasible&limit&offset&sort=fitness` | `{"items":[CandidateRow],"total":int}` |
| GET /v1/experiments/{id}/events | `?after_seq&limit` (poll) | `{"items":[Event],"last_seq":int}` |
| GET /v1/experiments/{id}/export | `?format=json\|yaml` | `report.export_config` payload (§6) |
| GET /v1/experiments/{id}/report | `?format=md\|json` | text/markdown (`render_markdown`) or `ExperimentResult` JSON |

Shapes:
```jsonc
Dataset = {"id","name","split":"dev|holdout|null","record_count":int,"created_at","checksum":"sha256"}
ExperimentSummary = {"id","name","engine","provider","model","status","created_at","updated_at",
                     "best_fitness":float|null,"token_reduction_pct":float|null,"quality_retention":float|null}
Experiment = ExperimentSummary + {"config": ExperimentConfig, "stop_reason":str|null, "error":str|null,
             "current_generation":int, "comparison": Comparison|null, "notes":[str]}
Comparison = {"dev": Cmp, "holdout": Cmp|null, "best_is_baseline": bool}
Cmp = {"baseline_quality","best_quality","quality_retention","baseline_mean_tokens","best_mean_tokens",
       "token_reduction_pct","baseline_mean_cost_usd","best_mean_cost_usd","cost_reduction_pct",
       "cost_source","token_source","baseline_mean_latency_s","best_mean_latency_s"}
Metrics = {"experiment_id","status",
  "baseline": {"quality","mean_tokens","mean_cost_usd","cost_source","token_source"},
  "fitness_params": {"q0","t0","c0","q_min","w_tokens","w_cost","cost_available",...}, "fitness_notes":[str],
  "generations": [GenStats], "comparison": Comparison|null,
  "expenditure": {"by_category": {"baseline|generation|evaluation|mutation|validation|retry|judge":
                    {"cost_usd","tokens","model_calls","cache_hits"}},
                  "total": {"cost_usd","paid_cost_usd","tokens","model_calls","cache_hits"},
                  "limits": {"max_cost_usd","max_total_tokens","max_model_calls","max_runtime_seconds","max_generations"},
                  "elapsed_s", "exhausted_reason"},
  "cache": {"entries","hits","misses"}}
GenStats = {"generation","population","evaluated","invalid","rejected","feasible","dedup_hits","cache_hits",
            "model_calls","best_candidate_id","best_fitness","best_quality","best_mean_tokens","best_mean_cost_usd",
            "mean_fitness","cumulative_tokens","cumulative_cost_usd","cumulative_model_calls","no_improve"}
CandidateRow = Candidate.summary() + {"config": {...}} =
  {"id","generation","parent_ids":[str],"operator","status":"pending|invalid|evaluated|rejected|error",
   "fitness","feasible","quality","mean_tokens","mean_cost_usd","violations":[str],
   "is_baseline","is_elite","fingerprint","config"}
Event = {"seq":int,"type":str,"generation":int,"payload":{...},"created_at"}
```
Event types: `experiment_started, experiment_resumed, validation_failed, baseline_evaluated, generation_started, candidate_evaluated, candidate_rejected, generation_completed (payload=GenStats), checkpoint_saved, early_stopped, budget_exhausted, experiment_stopped, holdout_evaluated, experiment_completed, experiment_finished, experiment_failed`. The API adds `state_changed {from,to}`.

## 5. ExperimentConfig (request body for POST /v1/experiments)
```jsonc
{"name": "Customer support optimisation", "engine": "prompt|agent|model|flow|swarm",
 "provider": "mock", "model": "mock-small", "baseline": {...engine shape...},
 "dataset_id": "uuid", "holdout_dataset_id": "uuid|null", "holdout_fraction": 0.3,
 "population_size": 8, "generations": 10, "elite_count": 2, "mutation_probability": 0.3,
 "crossover_probability": 0.2, "tournament_size": 3, "early_stopping_patience": 3, "seed": 42,
 "objectives": {"token_efficiency": 0.5, "cost_efficiency": 0.5},           // must sum to 1
 "constraints": {"minimum_quality_retention": 0.95, "minimum_quality_absolute": null, "max_workers": 1,
                 "must_keep": [], "tool_allowlist": [], "allowed_models": [], "mandatory_nodes": []},
 "budget": {"max_cost_usd": 0, "max_total_tokens": 50000, "max_model_calls": null, "max_runtime_seconds": 1800},
 "allow_remote": false,
 "evaluator": {"scorer": "exact_match|contains|keyword|classification|json_schema|rule|rubric|llm_judge", "params": {}},
 "generation_params": {"temperature": 0, "top_p": 1, "max_tokens": 256},
 "provider_options": {}, "llm_mutation": {"enabled": false, "probability": 0.2, "model": null}}
```
`extra="forbid"`: unknown keys → 422. Paid provider with `allow_remote=false` or `max_cost_usd=0` → status `validation_failed`.
`dataset_path`/`holdout_dataset_path` are CLI-only (API must reject or ignore file paths from clients).

## 6. Export payload
`{"experiment_id","engine","status","provider","model","configuration": <engine.export(best)>,"comparison": Comparison,"evotune_version"}`

## 7. Database entities (PRD §18; SQLite + SQLAlchemy + Alembic, owned by T03)
All tables: `id` UUID PK, `created_at`/`updated_at` UTC, FK with `ON DELETE CASCADE` from experiment children; `schema_version` table.

| Entity | Key columns |
|---|---|
| experiments | name, engine, provider, model, config_json, status, stop_reason, error, current_generation, result_json (ExperimentResult minus events) |
| datasets | name, split, record_count, checksum, source_filename |
| dataset_records | dataset_id FK, record_key, input, expected_json, metadata_json |
| generations | experiment_id FK, index, stats_json (GenStats) |
| candidates | experiment_id FK, candidate_key (`c00001`), generation, parent_ids_json, operator, status, fitness, feasible, quality, mean_tokens, mean_cost_usd, fingerprint, config_json, violations_json, is_baseline, is_elite |
| evaluations | candidate_id FK, split (dev\|holdout), aggregate_json (AggregateEval incl. per-record EvalResult) |
| metrics | experiment_id FK, name, value, source label, generation |
| budget_ledger | experiment_id FK, category, cost_usd, tokens, model_calls, cache_hits, limits_json |
| checkpoints | experiment_id FK, generation, state_json (EvolutionRunner.checkpoint()) |
| providers | name, base_url, options_json (NO secrets; credentials come from env) |
| artifacts | experiment_id FK, kind (export_json\|export_yaml\|report_md\|metrics_csv), content |
| event_logs | experiment_id FK, seq, type, generation, payload_json |

## 8. Guarantees and limitations
- Determinism: same config + seed + provider behaviour ⇒ identical candidates/results (tested; `cpu_time_s` and elapsed time excluded).
- Cache key (NFR-003): provider, model, model_version, candidate config, record content, generation params, evaluator version + engine, scorer spec, seed. Failures never cached; hits counted separately.
- Budgets: reserve-before-call is conservative but provider billing discrepancies and in-flight requests limit absolute guarantees (PRD §20).
- Concurrency: the runner is sequential (`max_workers` accepted but only 1 is used in this release).
- EvoSwarm and model weight evolution are EXPERIMENTAL. EvoModel optimises inference configuration, not weights.
- Mock provider results are synthetic; token counts are whitespace estimates.
