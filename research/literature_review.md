# EvoTune Literature Review

- **Verification Date:** 2026-12-12
- **Scope:** Verification of all 5 foundational academic papers listed in PRD §32 against arXiv and official conference records, plus explicit epistemological separation of published findings, EvoTune MVP implementations, proposed extensions, experimental features, and reproduced results.

> **Critical Scientific Scope Boundary:** Prompt evolution, agent/flow evolution, and continuous inference-parameter optimization operate over **discrete text/configuration artifacts and decoding hyperparameters with frozen model weights**. **Prompt evolution does NOT reproduce full-parameter Evolution Strategies (ES) fine-tuning** (as studied in Qiu et al., 2026 or Salimans et al., 2017), which directly perturbs and updates billions of neural network parameters $\theta$. Any empirical gains in EvoTune must be reported strictly as prompt/configuration/inference-parameter optimization results on specified benchmarks.

---

## 1. PRD §32 Metadata Verification Table

Each citation in PRD §32 was checked on **2026-12-12** against arXiv and official conference metadata. Discrepancies and omissions in PRD §32 are explicitly flagged below.

| # | PRD §32 Citation | Verified Metadata (Checked 2026-12-12) | Metadata Audit Result / Flags |
| :-: | :--- | :--- | :--- |
| **1** | Qiu, X., Gan, Y., Hayes, C. F., Liang, Q., Xu, Y., Dailey, R., Meyerson, E., Hodjat, B., & Miikkulainen, R. (2026). *Evolution strategies at scale: LLM fine-tuning beyond reinforcement learning*. Proceedings of the 43rd International Conference on Machine Learning. `https://arxiv.org/abs/2509.24372` | **Title:** *Evolution Strategies at Scale: LLM Fine-Tuning Beyond Reinforcement Learning*<br>**Authors:** Xin Qiu, Yulu Gan, Conor F. Hayes, Qiyao Liang, Yinggan Xu, Roberto Dailey, Elliot Meyerson, Babak Hodjat, Risto Miikkulainen<br>**Venue/Year:** Accepted/published at **ICML 2026** (43rd International Conference on Machine Learning); initial arXiv posting **September 2025** (`arXiv:2509.24372`). | **Matches** (note: arXiv ID `2509.24372` is from Sep 2025 while ICML 2026 proceedings year is 2026; cite both clearly to avoid year confusion). |
| **2** | Salimans, T., Ho, J., Chen, X., Sidor, S., & Sutskever, I. (2017). *Evolution strategies as a scalable alternative to reinforcement learning*. `https://arxiv.org/abs/1703.03864` | **Title:** *Evolution Strategies as a Scalable Alternative to Reinforcement Learning*<br>**Authors:** Tim Salimans, Jonathan Ho, Xi Chen, Szymon Sidor, Ilya Sutskever<br>**Venue/Year:** **arXiv preprint** (v1 March 2017, v2 September 2017); not published in a peer-reviewed conference/journal track. | **Matches with caveat** — Flag explicitly that this is a non-peer-reviewed technical report / arXiv preprint rather than peer-reviewed conference proceedings. |
| **3** | Khattab, O., et al. (2024). *DSPy: Compiling declarative language model calls into self-improving pipelines*. `https://arxiv.org/abs/2310.03714` | **arXiv Title (Oct 2023):** *DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines*<br>**Published ICLR 2024 Title:** *DSPy: Compiling Declarative Language Model Calls into State-of-the-Art Pipelines*<br>**Full Authors (13):** Omar Khattab, Arnav Singhvi, Paridhi Maheshwari, Zhiyuan Zhang, Keshav Santhanam, Sri Vardhamanan, Saiful Haq, Ashutosh Sharma, Thomas T. Joshi, Hanna Moazam, Heather Miller, Matei Zaharia, Christopher Potts<br>**Venue/Year:** **ICLR 2024** (arXiv preprint Oct 2023). | **MISMATCH / OMISSIONS FLAGGED:**<br>1. **Title mismatch:** PRD uses the 2023 arXiv title (`...Self-Improving Pipelines`) paired with year `2024`, whereas the ICLR 2024 published title is `...State-of-the-Art Pipelines`.<br>2. **Missing venue:** PRD omits **ICLR 2024**.<br>3. **Abbreviated authors:** `et al.` omits 12 co-authors. |
| **4** | Guo, Q., et al. (2024). *Connecting large language models with evolutionary algorithms yields powerful prompt optimizers*. `https://arxiv.org/abs/2309.08532` | **Title:** *Connecting Large Language Models with Evolutionary Algorithms Yields Powerful Prompt Optimizers* (EvoPrompt)<br>**Full Authors (9):** Qingyan Guo, Rui Wang, Junliang Guo, Bei Li, Kaitao Song, Xu Tan, Guoqing Liu, Jiang Bian, Yujiu Yang<br>**Venue/Year:** **ICLR 2024** (arXiv preprint Sep 2023). | **OMISSIONS FLAGGED:**<br>1. **Missing venue:** PRD omits **ICLR 2024**.<br>2. **Year nuance:** arXiv preprint is 2023 (`2309.08532`) while ICLR publication is 2024.<br>3. **Abbreviated authors:** `et al.` omits 8 co-authors. |
| **5** | Hansen, N. (2016). *The CMA evolution strategy: A tutorial*. `https://arxiv.org/abs/1604.00772` | **Title:** *The CMA Evolution Strategy: A Tutorial*<br>**Author:** Nikolaus Hansen<br>**Venue/Year:** **arXiv tutorial preprint** — v1 April 4, 2016; **major revision v2 March 10, 2023**. | **CAVEAT FLAGGED:**<br>1. Non-peer-reviewed arXiv tutorial preprint.<br>2. Major revision **v2 (2023)** exists on the same arXiv ID; citing `(2016)` alone omits the 2023 revision. |

---

## 2. Paper-by-Paper Review

### 2.1 Qiu et al. (2026) — Evolution Strategies at Scale (`arXiv:2509.24372`, ICML 2026)

- **Published Research Findings:** Demonstrates backpropagation-free, full-parameter Evolution Strategies (ES) fine-tuning of billion-parameter LLMs without dimensionality reduction. Reports that full-parameter ES can outperform RL post-training baselines (e.g., PPO/GRPO) in tolerance for long-horizon/delayed rewards, reduced susceptibility to reward hacking, lower run-to-run variance, and robustness across base models without gradient synchronization across machines.
- **What EvoTune Implements:** **None of the full-parameter weight perturbation pipeline.** EvoTune draws only high-level conceptual motivation (black-box, gradient-free, delayed-reward-tolerant optimization and evaluation variance tracking).
- **Proposed Extensions:** None in MVP; parameter-space / LoRA ES is a distant, GPU-dependent post-MVP research track (note: `VsonicV/es-at-scale` carries an Academic Public License and cannot be reused in Apache-2.0 code).
- **Experimental / Scientific Boundary:** EvoTune's prompt, agent, flow, and inference-parameter optimization **does not reproduce** Qiu et al.'s full-parameter LLM ES fine-tuning.

### 2.2 Salimans et al. (2017) — Evolution Strategies as a Scalable Alternative to RL (`arXiv:1703.03864`, arXiv preprint)

- **Published Research Findings:** Shows that black-box Gaussian Evolution Strategies using common random numbers (seed-based perturbation reconstruction so workers exchange only scalar fitness returns) scales to 1,000+ CPU workers, solving 3D MuJoCo humanoid walking in ~10 minutes and achieving competitive Atari performance after ~1 hour. Highlights invariance to delayed rewards, long horizons, and absence of value-function approximation or backpropagation.
- **What EvoTune Implements:** Conceptual basis for **gradient-free scalar-reward optimization** and optional lightweight isotropic Gaussian ES / `(1+1)-ES` over **low-dimensional continuous inference parameters** (not neural network policy weights).
- **Proposed Extensions:** Parallel distributed worker evaluation of candidate populations using seeded runs (future scaling extension).
- **Experimental / Scientific Boundary:** EvoTune does not implement RL policy-weight ES over MuJoCo/Atari environments.

### 2.3 Khattab et al. (2024) — DSPy (`arXiv:2310.03714`, ICLR 2024)

- **Published Research Findings:** Formulates LM pipelines as declarative text-transformation graphs composed of typed *Signatures*, reusable *Modules*, and automatic *Teleprompters (Optimizers)* that compile few-shot demonstrations and prompt/weight updates against a validation metric. Reports consistent gains over hand-crafted prompts and standard few-shot baselines across multi-hop retrieval, math reasoning, and agent tasks on open-source (T5, Llama 2) and proprietary (GPT-3.5) models.
- **What EvoTune Implements:** EvoTune adopts the **separation between declarative task/pipeline specification, executable evaluation metric, and automated search over train vs. validation/unseen splits**, but implements its own lightweight, transparent schema + discrete GA rather than depending on DSPy.
- **Proposed Extensions:** Automated few-shot demonstration selection as a structured genome field within the prompt/flow evolution engine.
- **Experimental:** Multi-stage joint optimization of interdependent step prompts in multi-step flows (labeled experimental until empirically validated on EvoTune).

### 2.4 Guo et al. (2024) — EvoPrompt (`arXiv:2309.08532`, ICLR 2024)

- **Published Research Findings:** Bridges evolutionary algorithms (Genetic Algorithm and Differential Evolution) with LLMs by using an LLM as a natural-language mutation and crossover operator over a population of coherent text prompts. Evaluated on closed- and open-source models (e.g., GPT-3.5, Alpaca) across language understanding, generation, and BIG-Bench Hard benchmarks, outperforming human-written prompts and prior automatic prompt optimizers without gradients.
- **What EvoTune Implements:** **Directly informs EvoTune's MVP Prompt Evolution Engine:** population-based discrete Genetic Algorithm with elitism, tournament selection, and LLM-guided mutation/crossover operators (paired with deterministic mock operators for zero-key tests and explicit unseen holdout evaluation).
- **Proposed Extensions:** Differential-evolution-style prompt combination operators; reflective failure-trace mutations (inspired by GEPA, Agrawal et al., ICLR 2026 Oral).
- **Experimental:** Cross-provider transferability of evolved prompts (e.g., evolving on one model and evaluating on another).

### 2.5 Hansen (2016; rev. 2023) — The CMA Evolution Strategy: A Tutorial (`arXiv:1604.00772`, arXiv preprint)

- **Published Research Findings:** Provides the canonical mathematical derivation and algorithmic specification of Covariance Matrix Adaptation Evolution Strategy (CMA-ES) for non-linear, non-convex, ill-conditioned, non-separable continuous black-box optimization. Details full covariance matrix adaptation (analogous to learning an inverse Hessian), cumulative step-size adaptation (evolution paths), and invariance to affine search-space transformations and order-preserving objective transforms.
- **What EvoTune Implements:** **Directly implemented via `Nevergrad` (`1.0.12`)** for EvoTune's **Continuous Inference Parameter Engine** (optimizing bounded decoding parameters such as `temperature`, `top_p`, penalties, and scoring weights on CPU).
- **Proposed Extensions:** Warm-starting CMA-ES priors from historical EvoTune runs on similar task categories.
- **Experimental:** Joint alternating optimization combining discrete GA (prompts/flows) with inner-loop CMA-ES (inference parameters).

---

## 3. Epistemological Separation Matrix

Per PRD §32, EvoTune strictly separates scientific claims into five distinct categories:

| Category | Current Status in EvoTune (as of 2026-12-12, Task T01) |
| :--- | :--- |
| **1. Published Research Findings** | Summarized above strictly from the 5 verified PRD §32 papers (full-parameter ES on LLMs; parallel scalar-reward ES for RL; declarative LM pipeline compilation; LLM-operator discrete EA prompt optimization; CMA-ES continuous optimization theory). |
| **2. Implemented Algorithms (MVP Design Target)** | Discrete GA with elitism + tournament selection for prompt, agent, and flow engines; `Nevergrad`-backed CMA-ES / Gaussian ES for continuous inference parameters; strict baseline + unseen-split evaluation. *(Note: T01 is the research/audit stage; no implementation is claimed as working until unit/integration tests pass in subsequent tasks.)* |
| **3. Proposed Extensions** | Reflective critique-guided prompt mutation (GEPA-style); multi-objective Pareto archive (quality vs. latency/cost); automated few-shot slot evolution; optional Optuna TPE backend; distributed worker evaluation. |
| **4. Experimental Features** | Joint alternating discrete-prompt + continuous-parameter co-optimization; cross-model prompt transfer; multi-step flow topology mutation; future GPU-only LoRA/weight-space ES. All must be explicitly labelled `experimental` in code, API, and docs. |
| **5. Independently Reproduced Results** | **None yet.** No benchmarks or replications have been executed at task T01. EvoTune will not claim reproduction of any paper's empirical numbers without committed, reproducible benchmark logs and passing verification tests. |
