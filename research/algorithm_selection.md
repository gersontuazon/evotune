# EvoTune Algorithm Selection

- **Date:** 2026-12-12
- **Scope:** Engine-to-algorithm mapping for EvoTune MVP (CPU-first, deterministic mock-testable, Apache-2.0 compatible) and explicit rationale for rejected/deferred frameworks.

---

## 1. Engine-to-Algorithm Mapping

| EvoTune Engine | Search Space | Selected MVP Algorithm | Implementation | Key Design Properties |
| :--- | :--- | :--- | :--- | :--- |
| **Prompt Evolution Engine** | Discrete natural-language prompt templates (system/user instructions, structured sections, few-shot slots) | **Discrete Genetic Algorithm (GA)** with **elitism** + **tournament selection** + LLM-guided (or deterministic mock) mutation & crossover | Custom Python (`evotune/`) using `pydantic` schemas and `numpy` RNG | Preserves top-$k$ verified candidates via elitism; tournament selection limits premature takeover while remaining scale-invariant to reward magnitude; supports deterministic seeded mock operators for zero-key CI testing. |
| **Agent Configuration Engine** | Discrete/mixed structured schemas (role/system prompt, tool enablement/policies, max-step budgets, retry/guardrail settings) | **Structured Discrete GA** with **elitism** + **tournament selection** + schema-valid mutation/crossover | Custom Python (`evotune/`) with Pydantic validation | Typed field-level mutation and subtree/field crossover guarantee every offspring satisfies agent schema constraints before evaluation; invalid genomes are rejected or repaired without wasting model calls. |
| **Multi-Step Flow Engine** | Discrete directed workflow graphs / step pipelines (step ordering, routing rules, per-step prompts, verification/fallback nodes) | **Structured Discrete GA** with **elitism** + **tournament selection** + topology-preserving mutation/crossover | Custom Python (`evotune/`) with DAG/acyclic schema validation | Applies bounded graph mutations (step prompt edit, branch threshold/rule tweak, optional verifier toggle) and compatible-node crossover while enforcing execution budgets and acyclicity. |
| **Continuous Inference Parameter Engine** | Continuous / bounded real-valued decoding & scoring parameters (e.g., `temperature`, `top_p`, `frequency_penalty`, `presence_penalty`, `repeat_penalty`, plus bounded integer `top_k` / `max_tokens` via rounding/discretization) | **CMA-ES** (default for $d \ge 2$, sufficient evaluation budget) and **Gaussian ES / `(1+1)-ES`** (fallback for $d = 1$ or tight evaluation budgets) | **`Nevergrad` (`1.0.12`)** (`CMA`, `OnePlusOne`, `TwoPointsDE`) + optional lightweight NumPy isotropic Gaussian ES | Derivative-free, CPU-native, invariant to monotonic objective transforms and affine parameter scaling (CMA-ES); operates strictly over scalar evaluation metrics with reproducible seeds. |

---

## 2. Rationale for Selected MVP Algorithms

### 2.1 Why Discrete GA (Elitism + Tournament Selection) for Prompts, Agents, and Flows

1. **Discrete, non-differentiable text and graph spaces:** Prompt strings, tool lists, and multi-step agent topologies have no continuous Euclidean geometry or usable gradients under black-box API/local inference. Population-based discrete GAs using LLM-driven semantic mutation and crossover—as formalized by **EvoPrompt** (Guo et al., ICLR 2024)—preserve human readability and syntactic validity while exploring diverse rewrites.
2. **Tournament selection over fitness-proportionate (roulette) selection:** Evaluation metrics in EvoTune (accuracy, JSON validity, rubric score, latency/cost penalties) vary in scale and can be noisy or non-negative/negative. Tournament selection (typical $k \in \{2, 3\}$) depends only on rank order, preventing a single outlier score from collapsing population diversity.
3. **Elitism ($e \ge 1$):** Because LLM-guided text mutations are stochastic and frequently regress performance, elitism guarantees monotonic preservation of the best training/validation candidates across generations, while final selection always validates on an unseen holdout split to guard against overfitting.
4. **Full auditability & mock determinism:** Implementing the GA loop directly in `evotune/` keeps lineage tracking (parent IDs, mutation operator, generation, seed, cost, latency, metric breakdown) first-class in SQLite via SQLAlchemy, and allows a zero-key deterministic mock mutator/evaluator for fast unit and integration tests.

### 2.2 Why Nevergrad (CMA-ES and Gaussian ES) for Continuous Inference Parameters

1. **CMA-ES for correlated continuous decoding parameters:** Inference controls such as `temperature`, `top_p`, `repeat_penalty`, and multi-metric weighting interact non-linearly and non-separably. **CMA-ES** (Hansen, 2016/2023) adapts both the step size $\sigma$ and full covariance matrix $C \in \mathbb{R}^{d \times d}$ from rank-weighted candidate evaluations, giving strong convergence in low-to-moderate dimensions ($d \in [2, 20]$) without gradients.
2. **Gaussian ES / `(1+1)-ES` for small budgets or 1-D searches:** When the budget is small (e.g., $< 30$ evaluations) or $d = 1$, estimating a full $d \times d$ covariance matrix offers little advantage over simpler isotropic Gaussian perturbations (`OnePlusOne` in Nevergrad or a lightweight NumPy Gaussian ES with antithetic sampling inspired by Salimans et al., 2017).
3. **Why Nevergrad (`1.0.12`) as the runtime dependency:** Nevergrad is MIT-licensed (Apache-2.0 compatible), CPU-native, lightweight (NumPy-based), and provides an ask-and-tell interface (`optimizer.ask()` / `optimizer.tell()`) that fits EvoTune's asynchronous evaluation, budget enforcement, and database checkpointing cleanly.

---

## 3. Why NOT EvoTorch or ES-at-Scale for MVP

### 3.1 Why NOT ES-at-Scale (`VsonicV/es-at-scale`)

1. **Wrong optimization space and compute tier:** **ES-at-Scale** (Qiu et al., ICML 2026) performs full-parameter evolutionary fine-tuning directly on billion-parameter neural network weights ($\theta \in \mathbb{R}^{10^9+}$) using GPU clusters and direct weight perturbation in vLLM/PyTorch. EvoTune's MVP targets CPU-first black-box optimization of prompts, inference parameters, agent configurations, and workflows over frozen local or API models.
2. **Incompatible licence:** `VsonicV/es-at-scale` is released under the **Academic Public License** (non-commercial / academic research only), which is **incompatible with EvoTune's Apache-2.0 distribution**. It must remain strictly reference-only.

### 3.2 Why NOT EvoTorch (`nnaisense/evotorch`)

1. **Heavy GPU-oriented runtime overhead:** Although Apache-2.0 licensed, EvoTorch is built on **PyTorch** (and optionally **Ray**) to vectorize population evaluations on GPU tensors for neuroevolution and RL control. Installing PyTorch/Ray adds gigabytes of dependencies to a CPU-first Python service where the true runtime bottleneck is LLM inference latency, not optimizer math.
2. **Direct overlap with Nevergrad:** For $d \le 50$ continuous inference parameters, Nevergrad + NumPy execute ask/tell steps in sub-millisecond CPU time with a fraction of the dependency footprint.

---

## 4. Why GEPA, DSPy, and EvoPrompt Are Reference-Only

| Framework / Paper | Algorithmic Contribution Studied | Why Reference-Only in MVP |
| :--- | :--- | :--- |
| **EvoPrompt** (Guo et al., ICLR 2024; `arXiv:2309.08532`) | Connects LLMs as semantic mutation/crossover operators inside discrete GA and Differential Evolution loops over natural-language prompts. | Research script architecture; EvoTune adopts the underlying discrete GA + LLM-operator concept directly in clean, typed, DB-backed Python modules with deterministic mock support. |
| **DSPy** (Khattab et al., ICLR 2024; `arXiv:2310.03714`) | Declarative LM programming model (signatures, modules, teleprompters/optimizers such as BootstrapFewShot and MIPROv2) for compiling multi-step LM pipelines. | Heavy opinionated framework with its own global configuration, compiler abstractions, and transitive dependencies (including LiteLLM/Optuna). Adopting it would obscure candidate lineage, duplicate EvoTune's evolution engine, and constrain custom agent/flow schemas. |
| **GEPA** (Agrawal et al., ICLR 2026 Oral; `arXiv:2507.19457`; `gepa-ai/gepa`) | Reflective natural-language critique of execution traces combined with Pareto-frontier evolutionary search, reporting high sample efficiency vs RL (GRPO) and MIPROv2. | High-value conceptual successor for post-MVP reflective mutations and multi-objective Pareto tracking; kept reference-only in MVP to avoid external orchestration lock-in and keep baseline discrete GA simple and rigorously testable first. |

---

## 5. Planned Post-MVP & Experimental Extensions (Not Implemented in MVP)

All items below are explicitly **experimental / proposed extensions** and must not be claimed as implemented or benchmarked until proven by tests:

- **[Experimental] GEPA-style Reflective Mutation Operator:** Feed failure traces (incorrect outputs, rubric feedback, tool errors) into the mutator LLM so mutations target observed error modes rather than blind paraphrasing.
- **[Experimental] Multi-Objective Pareto Archive (Quality vs. Latency/Cost):** Maintain a non-dominated Pareto front across accuracy, token cost, and p95 latency instead of collapsing objectives into a single scalar weighted sum.
- **[Optional / Deferred] Optuna TPE / Hyperband Adapter (`optuna`):** Add as an optional backend if future workloads require conditional mixed categorical/continuous hyperparameter spaces with early trial pruning.
- **[Experimental / Out-of-Scope for CPU MVP] Parameter-Space / LoRA ES:** Weight-space ES over small adapter matrices (e.g., LoRA) on GPU hardware—strictly separated from prompt/inference optimization.

---

## 6. References

1. **Guo, Q., Wang, R., Guo, J., Li, B., Song, K., Tan, X., Liu, G., Bian, J., & Yang, Y.** (2024). *Connecting Large Language Models with Evolutionary Algorithms Yields Powerful Prompt Optimizers*. International Conference on Learning Representations (ICLR 2024). https://arxiv.org/abs/2309.08532
2. **Hansen, N.** (2016; rev. v2, 2023). *The CMA Evolution Strategy: A Tutorial*. arXiv preprint arXiv:1604.00772. https://arxiv.org/abs/1604.00772
3. **Salimans, T., Ho, J., Chen, X., Sidor, S., & Sutskever, I.** (2017). *Evolution Strategies as a Scalable Alternative to Reinforcement Learning*. arXiv preprint arXiv:1703.03864. https://arxiv.org/abs/1703.03864
4. **Khattab, O., Singhvi, A., Maheshwari, P., Zhang, Z., Santhanam, K., Vardhamanan, S., Haq, S., Sharma, A., Joshi, T. T., Moazam, H., Miller, H., Zaharia, M., & Potts, C.** (2024). *DSPy: Compiling Declarative Language Model Calls into State-of-the-Art Pipelines* (arXiv title: *...into Self-Improving Pipelines*, 2023). International Conference on Learning Representations (ICLR 2024). https://arxiv.org/abs/2310.03714
5. **Qiu, X., Gan, Y., Hayes, C. F., Liang, Q., Xu, Y., Dailey, R., Meyerson, E., Hodjat, B., & Miikkulainen, R.** (2026). *Evolution Strategies at Scale: LLM Fine-Tuning Beyond Reinforcement Learning*. Proceedings of the 43rd International Conference on Machine Learning (ICML 2026). https://arxiv.org/abs/2509.24372
6. **Agrawal, L. A., Tan, S., Soylu, D., Ziems, N., Khare, R., Opsahl-Ong, K., Singhvi, A., Shandilya, H., Ryan, M. J., Jiang, M., Potts, C., Sen, K., Dimakis, A. G., Stoica, I., Klein, D., Zaharia, M., & Khattab, O.** (2026). *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning*. International Conference on Learning Representations (ICLR 2026, Oral). https://arxiv.org/abs/2507.19457
