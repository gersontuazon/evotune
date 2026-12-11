# Evolutionary Algorithms & Scientific Scope

This document explains the optimisation algorithms implemented in EvoTune v0.1.0-rc and clearly separates published academic research from what is implemented, experimental, or planned.

> **Critical Scientific Scope Boundary:** EvoTune optimises **discrete prompts, structured agent/workflow configurations, and continuous inference hyperparameters** over frozen models. **EvoTune does NOT perform full-parameter neural network weight fine-tuning or reproduce GPU-scale weight Evolution Strategies** (such as Qiu et al., 2026 or Salimans et al., 2017). Model weight evolution (`evotune.engines.evo_model.evolve_weights`) is an unimplemented experimental stub raising `NotImplementedError`.

---

## 1. Constrained Mathematical Fitness Function

Implemented in `evotune/core/fitness.py` (PRD §9):

For a candidate with development-split quality $Q$, mean total tokens per record $T$, and mean cost per record $C$ compared to baseline $(Q_0, T_0, C_0)$:

$$F = w_T \left(1 - \frac{T}{T_0}\right) + w_C \left(1 - \frac{C}{C_0}\right)$$

Subject to feasibility:
- Quality constraint: $Q \ge Q_{\min}$, where $Q_{\min} = \max(\text{minimum\_quality\_retention} \cdot Q_0,\; \text{minimum\_quality\_absolute})$ (default retention = `0.95`).
- Valid structured outputs and zero constraint/schema violations.

**Zero-denominator and missing-cost safeguards:**
- If $C_0 = 0$ or cost is unavailable (for example, local Ollama models with no API fee), the cost term is disabled and $w_T$ becomes `1.0`.
- If $T_0 = 0$, the token term is disabled.
- If both terms are disabled, $F = 0$ and the candidate is flagged.
- Infeasible candidates are rejected and cannot displace feasible candidates.

---

## 2. Core Evolutionary Loop (`evotune/core/evolution.py`)

EvoTune runs a deterministic, seeded generational Genetic Algorithm (GA):

1. **Baseline evaluation:** Validate and evaluate the baseline configuration on the development split to establish $(Q_0, T_0, C_0)$.
2. **Initial population:** Generate `population_size` valid candidates (baseline + mutated variants). Invalid configurations are rejected before calling any model.
3. **Evaluation & caching:** Evaluate each uncached, non-duplicate candidate on the development split via `ExecContext` (with fingerprint deduplication in `Population` and result caching in `EvalCache`).
4. **Selection:**
   - **Elitism:** Preserve the top `elite_count` (default `2`) feasible candidates unchanged into the next generation.
   - **Tournament selection:** Draw parents using rank-based tournaments of size `tournament_size` (default `3`), keeping selection invariant to fitness scale.
5. **Variation (`evotune/core/mutation.py`):**
   - Apply engine-specific `crossover` with probability `crossover_probability` (default `0.2`).
   - Apply engine-specific `mutate` with probability `mutation_probability` (default `0.3`), and always mutate if the offspring would duplicate an already-seen fingerprint.
   - Optional LLM-assisted prompt rewrite exists in `evotune/core/mutation.py` (`llm_mutation.enabled = false` by default; budget-accounted under `mutation` when enabled).
6. **Stopping & checkpointing:** Save a JSON checkpoint after every generation. Stop on `generations` limit, `early_stopping_patience` (default `3` generations without improvement), user stop request, or budget exhaustion.
7. **Holdout validation:** Evaluate only the baseline and the winning candidate once on the unseen holdout split (budget category `validation`).

---

## 3. Engine-Specific Operators

| Engine | Code | Status | Search Space & Operators |
| :--- | :--- | :--- | :--- |
| **EvoPrompt (`prompt`)** | `evotune/engines/evo_prompt.py` | Implemented (P0) | Line-segmented system prompt. Preserves `[MANDATORY]` lines and `must_keep` strings. Operators: `drop_line`, `compression` (filler removal), `redundancy_elimination` (Jaccard ≥ 0.8), `restructuring` (sentence-to-bullet split), `reordering`, `example_reduction`, `semantic_rewrite`, and line-level uniform crossover. |
| **EvoAgent (`agent`)** | `evotune/engines/evo_agent.py` | Implemented (P0) | Single-agent config (`system_prompt`, `model`, `tools`, `max_output_tokens`, `context_utilisation`, `tool_call_limit`, `memory_policy`, `memory_k`, `retry_limit`, `reasoning_budget`, `temperature`, `max_steps`). Enforces `tools ⊆ (baseline.tools ∩ constraints.tool_allowlist)`. |
| **EvoModel (`model`)** | `evotune/engines/evo_model.py` | Implemented (P0) — **inference config only** | Optimises `model`, `temperature` `[0.0, 1.5]`, `top_p` `[0.1, 1.0]`, `max_tokens`, `context_length`, `quantization` (`q4`/`q8`/`f16`), and word-length model routing. Continuous parameters (`temperature`, `top_p`) use a lightweight self-adaptive Gaussian ES (log-normal per-parameter step-size adaptation stored in `_es`, stripped on export; see `DECISIONS.md` D006). Discrete fields use discrete mutation. |
| **EvoFlow (`flow`)** | `evotune/engines/evo_flow.py` | Implemented (P0) | Directed acyclic workflow graph (`llm`, `tool`, `transform` nodes). Enforces acyclicity via Kahn's topological sort and protects non-optional / `mandatory_nodes`. Operators: drop optional node (rewiring dependants), reroute model, toggle parallel, change retries, topological reorder, toggle context mode. |
| **EvoSwarm (`swarm`)** | `evotune/engines/evo_swarm.py` | **EXPERIMENTAL** (P1, mock-tested only) | Multi-agent setup (2–7 agents, 1–5 rounds, `chain`/`star`/`broadcast` topology, `fixed`/`consensus` termination). Operators: remove/duplicate agent, adjust rounds, switch topology/termination, compress instructions, switch model. |

*Note on Nevergrad:* `research/algorithm_selection.md` evaluated `Nevergrad` (`CMA-ES` / `OnePlusOne`) as a candidate library for continuous parameters. During implementation (`DECISIONS.md` D006), `EvoModel` adopted a minimal zero-overhead self-adaptive Gaussian ES directly in Python, keeping `nevergrad` as an optional extra (`pip install ".[nevergrad]"`) rather than a core dependency.

---

## 4. Scientific Foundations & Separation of Claims

Detailed paper verification and citations are recorded in [research/literature_review.md](../research/literature_review.md) and [research/algorithm_selection.md](../research/algorithm_selection.md):

1. **Published Research Findings (reference literature):**
   - Guo et al. (ICLR 2024, `arXiv:2309.08532`) — *EvoPrompt*: discrete GA/DE with LLM operators over prompts.
   - Hansen (2016; rev. 2023, `arXiv:1604.00772`) — *CMA-ES Tutorial*: covariance/step-size adaptation theory.
   - Khattab et al. (ICLR 2024, `arXiv:2310.03714`) — *DSPy*: declarative pipelines separated from validation-driven optimisation (reference-only; not a dependency).
   - Salimans et al. (2017, `arXiv:1703.03864`) & Qiu et al. (ICML 2026, `arXiv:2509.24372`) — *ES for RL / Full-parameter LLM ES* (reference-only; weight-space ES is out of scope for EvoTune CPU MVP, and `VsonicV/es-at-scale` carries an incompatible Academic Public License).
   - Agrawal et al. (ICLR 2026 Oral, `arXiv:2507.19457`) — *GEPA*: reflective prompt evolution with Pareto frontiers (studied as a post-MVP idea; not implemented in v0.1.0-rc).
2. **Implemented in v0.1.0-rc:** Discrete GA with elitism + tournament selection across `EvoPrompt`, `EvoAgent`, `EvoFlow`, and experimental `EvoSwarm`; self-adaptive Gaussian ES + discrete mutation in `EvoModel` (inference configs only); deterministic evaluation cache; strict holdout validation.
3. **Proposed / Planned Extensions (not yet implemented):** GEPA-style reflective failure-trace mutation, multi-objective Pareto archive, parallel multi-worker execution, optional Nevergrad/Optuna backends.
4. **Experimental Features:** `EvoSwarm` (mock-tested only), `evolve_weights` stub (`NotImplementedError`), `llamacpp` and `openai_compat` adapters.
5. **Measured Empirical Results:** Only the committed results in [benchmarks/RESULTS.md](../benchmarks/RESULTS.md) are claimed; see [benchmark_methodology.md](benchmark_methodology.md) and [cpu_performance.md](cpu_performance.md).
