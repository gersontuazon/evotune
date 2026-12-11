PRODUCT REQUIREMENTS DOCUMENT

EvoTune

Open-Source Evolutionary AI Optimisation Engine

Version: 1.0
Product owner: ManaEd
Development agent: Grokbot
Proposed repository: "manaed-ai/evotune"
Development approach: Autonomous agentic software engineering
Target release: Functional MVP v0.1.0
Proposed licence: Apache 2.0
Tagline: Evolve smarter AI. Use fewer tokens. Run on ordinary computers.

---

1. Master development directive

Act as a senior AI research scientist, machine learning engineer, full-stack software architect, product designer, cybersecurity engineer and autonomous software development orchestrator.

Your objective is to design, develop, test and prepare EvoTune for public open-source release.

Do not simply generate a development plan, static dashboard or simulated application. Build a functional, executable product with a working evolutionary optimisation engine, persistent database, REST API, Python SDK and interactive web dashboard.

Use available coding agents, including Claude Code, OpenAI Codex and Gemini Antigravity, where installed, to distribute development tasks and minimise unnecessary Grokbot token consumption.

Prioritise:

1. Functional software over theoretical complexity.
2. Existing open-source libraries over unnecessary reinvention.
3. CPU compatibility over GPU-dependent architectures.
4. Token and operational cost efficiency.
5. Accessibility for non-technical users.
6. Modular and extensible architecture.
7. Reproducible scientific evaluation.
8. Secure software development.
9. Comprehensive documentation.
10. Minimal infrastructure requirements.

Proceed autonomously within the approved workspace and budget. Request human approval before incurring unapproved expenses, publishing repositories, exposing services publicly, transmitting sensitive data or performing irreversible operations.

---

2. Product vision

EvoTune is a CPU-first, open-source evolutionary optimisation platform that enables users to improve:

- Large language model configurations.
- System prompts.
- Individual AI agents.
- Multi-agent systems.
- Agent orchestration.
- Intelligent workflows.
- Selected model parameters and lightweight adapters.

The platform applies evolutionary strategies and complementary gradient-free optimisation techniques to discover more economical AI configurations while maintaining acceptable task performance.

Unlike conventional AI fine-tuning frameworks, EvoTune primarily optimises resource efficiency rather than pursuing maximum performance regardless of cost.

The central product question is:

How can an AI system achieve the required performance using fewer tokens, fewer model calls, fewer agents and less computational expenditure?

EvoTune must operate as an independent open-source product while providing integration capabilities for ManaEd, ManaSim and third-party AI applications.

---

3. Problem statement

Contemporary AI applications frequently suffer from:

- Excessively long system prompts.
- Redundant reasoning processes.
- Unnecessary model calls.
- Inefficient agent communication.
- Overengineered multi-agent architectures.
- Inappropriate model selection.
- High inference costs.
- Expensive fine-tuning requirements.
- Limited accessibility for users without specialised hardware.
- Insufficient measurement of AI operational efficiency.

Existing optimisation frameworks frequently require technical expertise, specialised infrastructure or extensive manual configuration.

EvoTune addresses these problems through an accessible evolutionary optimisation engine that automatically generates, evaluates, selects and improves alternative AI configurations.

---

4. Product objectives

4.1 Primary objectives

- Reduce input and output token consumption.
- Reduce AI inference expenditure.
- Eliminate unnecessary model calls.
- Improve agent and workflow efficiency.
- Preserve minimum task-quality requirements.
- Enable optimisation on ordinary CPU-based computers.

4.2 Secondary objectives

- Improve AI reliability.
- Improve task completion rates.
- Reduce unnecessary execution latency.
- Improve reproducibility.
- Support multiple model providers.
- Provide transparent optimisation results.
- Enable integration with existing AI applications.

4.3 Non-objectives for the MVP

Do not prioritise:

- Training foundation models from scratch.
- Mandatory GPU infrastructure.
- Billion-parameter full-weight optimisation on ordinary laptops.
- Kubernetes clusters.
- Distributed enterprise computing.
- Cryptocurrency or blockchain integration.
- Proprietary model hosting.
- Subscription billing systems.
- Complex enterprise identity management.
- Autonomous modification of production systems.

These may be considered in future releases.

---

5. Target users

User segment| Primary use case
Non-technical users| Reduce AI costs through a visual interface
AI developers| Optimise prompts, agents and workflows
Academic researchers| Conduct evolutionary AI experiments
Small businesses| Reduce AI operational expenditure
Enterprise organisations| Improve AI infrastructure efficiency
Educational institutions| Optimise AI learning and assessment systems
AI startups| Reduce inference costs and improve scalability
Multi-agent developers| Optimise agent populations and orchestration

The user interface must not assume knowledge of evolutionary computation, machine learning or programming.

---

6. Product scope and priorities

P0: Mandatory MVP

- EvoPrompt.
- EvoAgent with bounded configuration optimisation.
- EvoModel inference configuration optimisation.
- EvoFlow with bounded workflow optimisation.
- Shared evolutionary optimisation engine.
- Fitness evaluation.
- Token and cost tracking.
- Local model integration.
- Remote model integration.
- Experiment management.
- REST API.
- Python SDK.
- Interactive web dashboard.
- Persistent experiment storage.
- Configuration export.
- Reproducible benchmarks.

P1: Extended MVP

- EvoSwarm prototype.
- Multi-agent communication optimisation.
- Model routing optimisation.
- Advanced workflow optimisation.
- ManaEd integration adapter.
- ManaSim integration adapter.
- Experiment comparison.
- Advanced reporting.

P2: Experimental research

- Small-model parameter evolution.
- Lightweight adapter evolution.
- Full-parameter evolutionary fine-tuning.
- Distributed evolutionary optimisation.
- Advanced population-based learning.
- Continuous optimisation of deployed systems.

Do not allow P1 or P2 functionality to delay the release of a stable P0 product.

---

7. Functional requirements

FR-001: EvoPrompt

Priority: P0

Develop an evolutionary prompt optimisation engine.

Users must be able to:

- Enter or upload an existing prompt.
- Upload an evaluation dataset.
- Select an LLM provider.
- Configure token and cost objectives.
- Define minimum acceptable task quality.
- Generate alternative prompts.
- Evaluate alternative prompts.
- Select high-performing candidates.
- Export optimised prompts.

Supported mutation operators:

- Prompt compression.
- Redundancy elimination.
- Instruction restructuring.
- Instruction reordering.
- Example reduction.
- Semantic rewriting.
- Constraint preservation.
- Prompt crossover.

Mutations must preserve mandatory safety, business and task constraints.

Support deterministic mutations before introducing LLM-assisted mutations.

FR-002: EvoAgent

Priority: P0

Develop an evolutionary optimisation engine for individual AI agents.

Supported optimisation variables:

- System instructions.
- Model selection.
- Maximum output tokens.
- Context window utilisation.
- Tool selection.
- Tool invocation limits.
- Memory retrieval policies.
- Retry limits.
- Reasoning budgets where supported.
- Temperature.
- Execution constraints.

The engine must only select tools from an approved allowlist.

Optimised agents must not receive additional permissions without explicit approval.

FR-003: EvoModel

Priority: P0 for configuration optimisation; P2 for parameter evolution.

Initial functionality must optimise:

- Model selection.
- Temperature.
- Top-p.
- Maximum output tokens.
- Context length.
- Quantisation selection where available.
- Inference configuration.
- Model routing.

Experimental functionality may include:

- Selected model parameter evolution.
- Small-model weight perturbation.
- Lightweight adapter evolution.
- Full-parameter evolutionary optimisation.

Do not represent inference configuration optimisation as model weight fine-tuning.

Model weight evolution must remain explicitly labelled experimental until validated.

FR-004: EvoSwarm

Priority: P1

Develop an evolutionary optimisation engine for multi-agent systems.

Supported optimisation variables:

- Number of agents.
- Agent roles.
- Agent instructions.
- Communication frequency.
- Communication topology.
- Task delegation.
- Model assignment.
- Maximum collaboration rounds.
- Termination conditions.
- Agent redundancy.

Initial prototypes should support approximately two to seven agents.

The system must evaluate whether fewer agents or fewer communication rounds can achieve comparable outcomes.

FR-005: EvoFlow

Priority: P0

Develop an evolutionary workflow optimisation engine.

Supported optimisation variables:

- Workflow execution sequence.
- Optional processing steps.
- Model routing.
- Conditional branches.
- Parallel versus sequential execution.
- Retry policies.
- Redundant operations.
- Context propagation.
- Termination conditions.

Represent workflows using validated JSON or YAML directed acyclic graph configurations.

The engine must reject invalid graphs, unauthorised tool calls and configurations that violate mandatory workflow dependencies.

---

8. Evolutionary optimisation engine

FR-006: Shared optimisation infrastructure

Develop a common evolutionary optimisation framework supporting all five engines.

Required components:

- Candidate representation.
- Population initialisation.
- Mutation operators.
- Optional crossover.
- Candidate evaluation.
- Fitness calculation.
- Candidate selection.
- Elite preservation.
- Experiment checkpoints.
- Early stopping.
- Budget enforcement.
- Reproducible random seeds.
- Validation datasets.
- Configuration export.

Support different optimisation strategies through a common interface.

Use discrete evolutionary algorithms for prompts, agents and workflows.

Use appropriate numerical evolutionary strategies for continuous parameter optimisation.

Do not force discrete textual optimisation into an unsuitable continuous parameter algorithm.

8.1 Optimisation lifecycle

1. Load the baseline configuration.
2. Validate the evaluation dataset.
3. Measure baseline quality, tokens and execution costs.
4. Generate an initial candidate population.
5. Validate candidate configurations.
6. Evaluate candidates.
7. Calculate fitness.
8. Reject candidates violating constraints.
9. Select high-performing candidates.
10. Generate the next population.
11. Repeat until a stopping condition is reached.
12. Evaluate the selected candidate against unseen data.
13. Compare the candidate against the baseline.
14. Export the validated configuration.
15. Generate an experiment report.

8.2 Default experiment configuration

Parameter| Default
Population size| 8
Maximum generations| 10
Elite candidates| 2
Concurrent workers| 1
Mutation probability| 0.30
Crossover probability| 0.20
Token efficiency weighting| 0.50
Cost efficiency weighting| 0.50
Minimum quality retention| 95% of baseline
Early stopping patience| 3 generations
Random seed| 42
Maximum remote API expenditure| User-approved amount
Default remote spending permission| Disabled

These are configurable engineering defaults, not empirically established optimal parameters.

---

9. Mathematical fitness function

The primary optimisation objective is resource efficiency subject to quality constraints.

Define:

- Tᵢ: candidate token consumption.
- T₀: baseline token consumption.
- Cᵢ: candidate execution cost.
- C₀: baseline execution cost.
- Qᵢ: candidate task quality.
- Q₀: baseline task quality.
- Qmin: minimum acceptable task quality.
- wT: token efficiency weighting.
- wC: cost efficiency weighting.

Fitness function:

Fᵢ = wT × (1 − Tᵢ/T₀) + wC × (1 − Cᵢ/C₀)

Subject to:

Qᵢ ≥ Qmin

wT + wC = 1

Default:

wT = 0.5

wC = 0.5

Qmin = 0.95 × Q₀

Users may configure stricter absolute quality thresholds.

9.1 Quality constraints

Reject candidates that:

- Fail minimum task-quality requirements.
- Violate mandatory instructions.
- Produce invalid structured outputs.
- Fail configured safety evaluations.
- Violate workflow dependencies.
- Attempt unauthorised tool execution.
- Exceed candidate execution budgets.

9.2 Zero-cost local models

Where C₀ equals zero or reliable monetary cost measurements are unavailable:

- Disable the monetary cost component.
- Renormalise remaining fitness weights.
- Record CPU time and execution latency separately.
- Optionally support estimated electricity expenditure.
- Clearly distinguish measured costs from estimated costs.

Handle zero-token baselines and invalid denominators explicitly.

9.3 Total optimisation expenditure

Track separately:

- Baseline evaluation expenditure.
- Candidate generation expenditure.
- Candidate evaluation expenditure.
- LLM-assisted mutation expenditure.
- Validation expenditure.
- Retry expenditure.
- Total optimisation expenditure.
- Projected deployment savings.

Do not report deployment savings without disclosing the cost of achieving those savings.

9.4 Evaluation integrity

Use separate development and holdout datasets.

Prevent optimisation against the final holdout dataset.

Support deterministic scoring where possible, including:

- Exact match.
- Classification accuracy.
- JSON schema validation.
- Task completion.
- Unit test success.
- Rule-based evaluation.
- User-defined rubrics.

LLM-as-judge evaluation may be optional but must include its own token and cost accounting.

---

10. System architecture

Implement the following architecture:

Web Dashboard
Python SDK
External Applications
        |
        v
FastAPI REST API
        |
        v
Experiment Management
        |
        v
Evolutionary Orchestration Engine
        |
        +-- EvoPrompt
        +-- EvoAgent
        +-- EvoModel
        +-- EvoSwarm
        +-- EvoFlow
        |
        v
Fitness and Evaluation Engine
        |
        v
CPU-First Execution Runtime
        |
        +-- Ollama
        +-- llama.cpp
        +-- LiteLLM
        +-- Mock Provider
        |
        v
SQLite Experiment Database

The system must support local execution without mandatory cloud services.

All optimisation engines must communicate through standardised interfaces.

The frontend must communicate with the backend through documented APIs rather than accessing the database directly.

---

11. Technology stack

Component| Technology
Programming language| Python 3.11+
Backend| FastAPI
Frontend| Next.js and React
UI styling| Tailwind CSS
UI components| shadcn/ui
Charts| Recharts
Numerical computation| NumPy and SciPy
Evolutionary optimisation| Nevergrad and custom algorithms
Hyperparameter optimisation| Optuna, optional
Local inference| Ollama and llama.cpp
Remote model integration| LiteLLM
Database| SQLite
Database abstraction| SQLAlchemy
Schema validation| Pydantic
Testing| Pytest and Playwright
Deployment| Docker Compose
CI/CD| GitHub Actions
API documentation| OpenAPI and Swagger
SDK| Python

Avoid introducing unnecessary dependencies.

Pin compatible dependency versions and maintain reproducible installation instructions.

---

12. Research and open-source foundations

Inspect the following repositories before implementing equivalent functionality.

Repository| URL| Intended application
ES-at-Scale| https://github.com/VsonicV/es-at-scale| Evolutionary model fine-tuning research
GEPA| https://github.com/CerebrasResearch/gepa| Reflective prompt evolution
DSPy| https://github.com/stanfordnlp/dspy| LLM pipeline optimisation
Nevergrad| https://github.com/facebookresearch/nevergrad| Gradient-free optimisation
EvoTorch| https://github.com/nnaisense/evotorch| Evolutionary computation
OpenAI ES| https://github.com/openai/evolution-strategies-starter| Foundational evolution strategies
Optuna| https://github.com/optuna/optuna| Hyperparameter optimisation
llama.cpp| https://github.com/ggml-org/llama.cpp| CPU-based inference
Ollama| https://github.com/ollama/ollama| Local model deployment
LiteLLM| https://github.com/BerriAI/litellm| Model provider abstraction
CAMEL-AI| https://github.com/camel-ai/camel| Multi-agent orchestration
OASIS| https://github.com/camel-ai/oasis| Multi-agent simulation

12.1 Mandatory dependency audit

Before integrating any repository:

1. Verify repository availability.
2. Inspect the licence.
3. Review installation requirements.
4. Review maintenance status.
5. Assess CPU compatibility.
6. Assess security vulnerabilities.
7. Assess compatibility with Apache 2.0 distribution.
8. Identify unnecessary overlapping dependencies.
9. Record the selected version or commit.
10. Document the integration decision.

Do not install every listed repository automatically.

Prefer the smallest viable dependency set.

Create:

"research/dependency_audit.md"

"research/algorithm_selection.md"

"THIRD_PARTY_NOTICES.md"

---

13. Model provider requirements

FR-007: Provider abstraction

Implement a standard provider interface supporting:

- Model discovery.
- Text generation.
- Structured output where supported.
- Input token reporting.
- Output token reporting.
- Execution latency.
- Estimated request costs.
- Error handling.
- Cancellation where supported.
- Provider capability discovery.

Initial providers:

Provider| Priority
Deterministic mock provider| P0
Ollama| P0
LiteLLM remote provider| P0
llama.cpp server| P1
Custom OpenAI-compatible endpoint| P1

Remote provider support should accommodate OpenAI, Anthropic, Gemini and other compatible providers through LiteLLM.

Provider credentials must be stored securely and must never appear in logs, exported experiments or committed files.

Token counts must be labelled as measured, provider-reported or estimated.

---

14. REST API requirements

FR-008: Experiment management API

Implement the following endpoints:

Method| Endpoint| Function
GET| /health| Service health
GET| /v1/engines| Available engines
GET| /v1/providers| Available providers
POST| /v1/datasets| Upload evaluation dataset
GET| /v1/datasets| List datasets
POST| /v1/experiments| Create experiment
GET| /v1/experiments| List experiments
GET| /v1/experiments/{id}| Retrieve experiment
POST| /v1/experiments/{id}/start| Start experiment
POST| /v1/experiments/{id}/stop| Stop experiment
POST| /v1/experiments/{id}/resume| Resume supported experiment
GET| /v1/experiments/{id}/metrics| Retrieve metrics
GET| /v1/experiments/{id}/candidates| Retrieve candidates
GET| /v1/experiments/{id}/events| Retrieve progress events
GET| /v1/experiments/{id}/export| Export configuration
GET| /v1/experiments/{id}/report| Retrieve report

14.1 Experiment states

Support:

- Draft.
- Queued.
- Running.
- Stopping.
- Stopped.
- Completed.
- Failed.
- Budget exhausted.
- Validation failed.

State transitions must be validated.

Duplicate start requests must not launch duplicate experiments.

14.2 Example experiment payload

{
  "name": "Customer support optimisation",
  "engine": "prompt",
  "provider": "ollama",
  "model": "qwen2.5:3b",
  "baseline": {
    "system_prompt": "You are a customer support assistant."
  },
  "dataset_id": "customer_support_001",
  "population_size": 8,
  "generations": 10,
  "objectives": {
    "token_efficiency": 0.5,
    "cost_efficiency": 0.5
  },
  "constraints": {
    "minimum_quality_retention": 0.95,
    "max_workers": 1
  },
  "budget": {
    "max_cost_usd": 0,
    "max_total_tokens": 50000,
    "max_runtime_seconds": 1800
  },
  "seed": 42
}

A zero-dollar budget must prevent paid remote requests while allowing permitted local execution.

---

15. Python SDK

FR-009: Developer interface

Provide a Python SDK that communicates with the same backend services used by the dashboard.

Target developer experience:

from evotune import EvoTune

evo = EvoTune(
    provider="ollama",
    model="qwen2.5:3b",
    device="cpu"
)

experiment = evo.optimize(
    engine="prompt",
    target="customer_support.yaml",
    dataset="evaluation.jsonl",
    population=8,
    generations=10,
    objectives={
        "token_efficiency": 0.5,
        "cost_efficiency": 0.5
    },
    constraints={
        "minimum_quality_retention": 0.95
    },
    budget_usd=0.00
)

experiment.run()
experiment.report()
experiment.export("optimized.yaml")

The final SDK example must be executable and included in automated integration tests.

---

16. Dashboard requirements

FR-010: User experience

Develop a responsive, minimalist web dashboard.

Design principles:

- Clean, professional interface.
- Light and dark modes.
- Accessible typography.
- Minimal technical jargon.
- Clear visual hierarchy.
- Responsive desktop and mobile layouts.
- Transparent cost and quality reporting.
- Progressive disclosure of advanced settings.

16.1 Navigation

Main navigation:

- Overview.
- New Experiment.
- Experiments.
- Datasets.
- Models.
- Results.
- Integrations.
- Settings.
- Documentation.

16.2 Overview dashboard

Display:

- Total experiments.
- Active experiments.
- Completed experiments.
- Baseline token consumption.
- Optimised token consumption.
- Percentage token reduction.
- Baseline execution cost.
- Optimised execution cost.
- Total optimisation expenditure.
- Task quality retention.
- Model call reduction.
- Execution latency.
- Estimated deployment savings.

Charts:

- Token consumption by generation.
- Fitness by generation.
- Cost by generation.
- Quality by generation.
- Candidate performance comparison.
- Baseline versus optimised performance.

All metrics must originate from actual experiment data.

Demo data must be explicitly labelled.

16.3 New experiment wizard

Step 1: Select optimisation engine.

Step 2: Select local or remote model.

Step 3: Enter or upload baseline configuration.

Step 4: Upload or select evaluation dataset.

Step 5: Configure optimisation objectives.

Step 6: Define quality and safety constraints.

Step 7: Configure execution budget.

Step 8: Review experiment configuration.

Step 9: Start experiment.

Provide recommended defaults and an advanced configuration mode.

16.4 Live experiment view

Display:

- Current generation.
- Candidate population.
- Best candidate.
- Current fitness.
- Token consumption.
- Cost consumption.
- Elapsed time.
- Remaining budget.
- Candidate evaluation status.
- Experiment logs.

Provide functional stop and supported resume controls.

Use server-sent events or polling for progress updates.

16.5 Results page

Display:

- Original configuration.
- Optimised configuration.
- Side-by-side configuration differences.
- Baseline performance.
- Candidate performance.
- Holdout validation performance.
- Quality constraint results.
- Total optimisation expenditure.
- Projected deployment savings.
- Experiment limitations.

Support export formats:

- JSON.
- YAML.
- CSV metrics.
- Markdown experiment report.

---

17. Business savings calculator

FR-011: Cost-benefit analysis

Develop an interactive calculator that accepts:

- Monthly request volume.
- Baseline cost per request.
- Optimised cost per request.
- One-time optimisation expenditure.
- Recurring maintenance expenditure.
- Expected deployment duration.

Calculate:

Monthly gross savings = Monthly requests × (Baseline cost − Optimised cost)

Monthly net savings = Monthly gross savings − Monthly maintenance expenditure

First-year net savings = 12 × Monthly net savings − Optimisation expenditure

Payback period = Optimisation expenditure ÷ Monthly net savings

Handle zero or negative savings without reporting misleading payback periods.

Distinguish hypothetical projections from measured experiment results.

---

18. Database requirements

FR-012: Persistent storage

Use SQLite for the initial release.

Required entities:

Entity| Purpose
Experiments| Experiment configuration and status
Datasets| Evaluation dataset metadata
Dataset records| Evaluation tasks and expected outcomes
Generations| Evolutionary generation history
Candidates| Candidate configurations
Evaluations| Candidate evaluation results
Metrics| Token, cost, latency and quality metrics
Budget ledger| Reserved and consumed resources
Checkpoints| Resumable optimisation state
Providers| Non-secret provider configuration
Artifacts| Exported configurations and reports
Event logs| Experiment lifecycle events

Include:

- Unique identifiers.
- UTC timestamps.
- Schema versioning.
- Database migrations.
- Referential integrity.
- Experiment deletion.
- Configurable data retention.

Do not store plaintext API credentials in the database.

---

19. CPU-first execution requirements

NFR-001: Hardware accessibility

Target reference environment:

- Four-core CPU.
- 8 GB RAM minimum target.
- 16 GB RAM recommended.
- Windows, macOS or Linux.
- No dedicated GPU required for core optimisation.
- Internet connection optional for local execution.

These hardware targets must be benchmarked rather than assumed.

NFR-002: Resource efficiency

Implement:

- Sequential execution by default.
- Configurable worker limits.
- Evaluation caching.
- Candidate deduplication.
- Early stopping.
- Small initial populations.
- Bounded context lengths.
- Maximum output token limits.
- Execution timeouts.
- Configurable memory limits where supported.
- Incremental experiment checkpoints.

Recommend small quantised local models appropriate to available RAM.

Do not load multiple large local models simultaneously by default.

NFR-003: Evaluation cache

Cache keys must include:

- Provider.
- Model and version where available.
- Candidate configuration.
- Dataset record.
- Generation parameters.
- Evaluator version.
- Random seed where applicable.

Do not reuse cached results across incompatible configurations.

Record cache hits separately from actual inference consumption.

---

20. Budget enforcement

FR-013: Hard resource controls

Every experiment must support:

- Maximum monetary expenditure.
- Maximum total tokens.
- Maximum model calls.
- Maximum runtime.
- Maximum generations.
- Maximum concurrent workers.

Before executing a paid model request:

1. Estimate the maximum request cost.
2. Reserve the estimated budget.
3. Verify sufficient remaining budget.
4. Execute the request.
5. Reconcile actual reported usage.
6. Release unused reservations.

Include mutation, evaluation, validation and retry costs.

Reject paid requests when pricing information is unavailable and a reliable maximum cost cannot be established.

Stop scheduling new work when a budget is exhausted.

Document that provider billing discrepancies and already-running requests can limit absolute guarantees.

---

21. Security and privacy requirements

NFR-004: Security

Implement:

- Environment-based secret management.
- Input validation.
- Safe YAML parsing.
- API authentication for non-local deployments.
- Restricted CORS configuration.
- Localhost binding by default.
- File upload size limits.
- File type validation.
- Rate limiting where appropriate.
- Log redaction.
- Dependency vulnerability scanning.
- Safe error handling.
- Tool permission allowlists.
- Restricted execution environments.

Treat uploaded prompts, datasets and agent outputs as untrusted data.

Do not allow candidate prompts to:

- Execute arbitrary shell commands.
- Modify host files.
- Access unauthorised tools.
- Retrieve credentials.
- Disable security constraints.
- Expand their own permissions.

External API transmission must be explicitly enabled by the user.

Do not send local datasets to remote models without user authorisation.

Optimised configurations must require explicit approval before production deployment.

---

22. ManaEd integration

FR-014: Educational optimisation adapter

Develop an independent integration interface for ManaEd.

Potential optimisation targets:

- Simulation generation prompts.
- Learning outcome alignment.
- Assessment agents.
- Voice interview configurations.
- Feedback generation.
- Scenario generation.
- Instructor workflows.
- Debrief generation.

Quality constraints may include:

- Learning outcome coverage.
- Assessment rubric alignment.
- Instructional accuracy.
- Feedback usefulness.
- Scenario coherence.
- Assessment validity.

The integration must support submitting a baseline configuration and evaluation dataset, running an optimisation experiment and retrieving the validated configuration.

Do not assume access to ManaEd production systems or student data.

Use synthetic educational datasets for initial testing.

---

23. ManaSim integration

FR-015: Digital twin optimisation adapter

Develop an independent integration interface for ManaSim.

Potential optimisation targets:

- Agent population size.
- Organisational roles.
- Agent communication.
- Simulation execution rounds.
- Model assignment.
- Organisational decision workflows.
- Agent orchestration.
- Scenario evaluation.

Quality constraints may include:

- Simulation fidelity.
- Role consistency.
- Decision quality.
- Scenario completion.
- Organisational performance.
- Preservation of required interactions.

Provide a generic adapter compatible with future CAMEL-AI and OASIS integration.

Do not modify ManaSim production infrastructure without explicit authorisation.

---

24. GitHub repository structure

evotune/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── THIRD_PARTY_NOTICES.md
├── CHANGELOG.md
├── pyproject.toml
├── docker-compose.yml
├── .env.example
├── .gitignore
│
├── evotune/
│   ├── core/
│   │   ├── evolution.py
│   │   ├── population.py
│   │   ├── mutation.py
│   │   ├── selection.py
│   │   ├── fitness.py
│   │   ├── budget.py
│   │   └── evaluator.py
│   │
│   ├── engines/
│   │   ├── evo_model/
│   │   ├── evo_prompt/
│   │   ├── evo_agent/
│   │   ├── evo_swarm/
│   │   └── evo_flow/
│   │
│   ├── providers/
│   │   ├── base.py
│   │   ├── ollama.py
│   │   ├── llamacpp.py
│   │   ├── litellm.py
│   │   └── mock.py
│   │
│   ├── runtime/
│   │   ├── cpu_worker.py
│   │   ├── scheduler.py
│   │   ├── checkpoint.py
│   │   └── cache.py
│   │
│   ├── integrations/
│   │   ├── manaed.py
│   │   ├── manasim.py
│   │   ├── camel.py
│   │   └── oasis.py
│   │
│   ├── api/
│   │   ├── main.py
│   │   ├── routes/
│   │   └── schemas/
│   │
│   ├── sdk/
│   └── storage/
│
├── dashboard/
│   ├── app/
│   ├── components/
│   └── visualisations/
│
├── benchmarks/
│   ├── prompt_compression/
│   ├── agent_efficiency/
│   ├── workflow_efficiency/
│   └── swarm_efficiency/
│
├── examples/
│   ├── quickstart.py
│   ├── customer_support/
│   ├── education/
│   └── business_simulation/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── research/
├── docs/
├── scripts/
└── .github/workflows/

---

25. Autonomous development orchestration

Grokbot should act as the primary project orchestrator rather than performing every implementation task itself.

Assign available coding agents to bounded workstreams.

Agent role| Responsibilities
Grokbot orchestrator| Planning, delegation, integration and release management
Research agent| Research repository and dependency audit
Architecture agent| Interfaces, data models and architecture
Backend agent| FastAPI, database and experiment management
Evolutionary computation agent| Optimisation algorithms and fitness evaluation
Provider integration agent| Ollama, LiteLLM and usage accounting
Frontend agent| Dashboard and experiment wizard
Security agent| Threat modelling and security review
QA agent| Unit, integration and end-to-end testing
Documentation agent| README, API documentation and tutorials

Use Claude Code, Codex and Gemini Antigravity as available implementation resources.

Do not assume all agents or tools are installed.

25.1 Coordination protocol

Maintain the following shared project files:

AGENTS.md
PRD.md
ARCHITECTURE.md
TASKS.md
PROGRESS.md
DECISIONS.md
BLOCKERS.md
TEST_RESULTS.md
TOKEN_USAGE.md

Each delegated task must specify:

- Task identifier.
- Objective.
- Relevant files.
- Required interfaces.
- Acceptance criteria.
- Maximum authorised expenditure.
- Expected deliverables.
- Dependencies.

Use separate branches or worktrees for independent development tasks.

Avoid concurrent modification of the same files.

25.2 Token efficiency protocol

Grokbot must:

- Delegate implementation to available coding agents.
- Reuse existing project context files.
- Avoid repeatedly loading the complete repository.
- Retrieve only relevant source files.
- Prefer deterministic tools for routine operations.
- Avoid unnecessary agent-to-agent conversations.
- Avoid repeatedly regenerating unchanged code.
- Cache research and architectural decisions.
- Record provider usage where available.
- Distinguish measured from estimated development costs.

Do not bypass provider limits or security restrictions.

---

26. Development roadmap

Phase 0: Research and architecture

Indicative week 1.

Deliver:

- Dependency audit.
- Research review.
- Architecture document.
- Repository scaffold.
- Data models.
- API contracts.
- Security threat model.
- Development task backlog.

Exit condition: Architecture and dependency decisions documented.

Phase 1: Core evolutionary engine

Indicative weeks 1–2.

Deliver:

- Population management.
- Mutation operators.
- Candidate selection.
- Fitness evaluation.
- Budget management.
- Deterministic mock provider.
- Unit tests.

Exit condition: A reproducible optimisation experiment completes successfully using the mock provider.

Phase 2: EvoPrompt and model providers

Indicative weeks 2–3.

Deliver:

- Prompt optimisation.
- Dataset evaluation.
- Ollama integration.
- LiteLLM integration.
- Token accounting.
- Cost accounting.
- Evaluation caching.

Exit condition: A real local-model optimisation experiment completes and produces measured results.

Phase 3: API and persistence

Indicative weeks 3–4.

Deliver:

- FastAPI endpoints.
- SQLite database.
- Experiment lifecycle.
- Checkpoints.
- Progress events.
- Configuration exports.
- Python SDK.

Exit condition: Experiments can be created, executed, stopped and retrieved through documented APIs.

Phase 4: Dashboard

Indicative weeks 4–5.

Deliver:

- Overview dashboard.
- Experiment wizard.
- Live experiment monitoring.
- Results comparison.
- Configuration export.
- Business savings calculator.

Exit condition: A non-technical user can complete an optimisation experiment through the dashboard.

Phase 5: Additional optimisation engines

Indicative weeks 5–7.

Deliver:

- EvoAgent.
- EvoModel configuration optimisation.
- EvoFlow.
- EvoSwarm prototype if resources permit.
- ManaEd adapter.
- ManaSim adapter.

Exit condition: Supported engines operate through the common experiment infrastructure.

Phase 6: Validation and release preparation

Indicative weeks 7–8.

Deliver:

- End-to-end tests.
- CPU benchmarks.
- Security review.
- Dependency review.
- Documentation.
- Installation scripts.
- Docker deployment.
- Release candidate.

Exit condition: All mandatory MVP acceptance criteria pass.

The schedule is indicative. Prioritise passing acceptance criteria over meeting arbitrary dates.

---

27. Testing requirements

27.1 Unit testing

Test:

- Fitness calculations.
- Zero-denominator handling.
- Quality constraint enforcement.
- Mutation operators.
- Candidate validation.
- Population selection.
- Budget reservations.
- Token accounting.
- Cost accounting.
- Cache invalidation.
- Experiment state transitions.
- Configuration export.

27.2 Integration testing

Test:

- Mock provider.
- Ollama provider.
- Remote provider using mocked billing and optional authorised live tests.
- API endpoints.
- Database persistence.
- Experiment execution.
- Cancellation.
- Checkpoint recovery.
- SDK compatibility.

27.3 End-to-end testing

Automate the following user journey:

1. Launch EvoTune.
2. Select EvoPrompt.
3. Select a provider.
4. Upload an evaluation dataset.
5. Enter a baseline prompt.
6. Configure a resource budget.
7. Start the experiment.
8. Observe progress.
9. Complete validation.
10. Review measured results.
11. Export the optimised prompt.

27.4 Failure testing

Test:

- Invalid model configuration.
- Unavailable model provider.
- Invalid evaluation dataset.
- Insufficient budget.
- Provider timeout.
- Invalid candidate output.
- Interrupted experiment.
- Failed quality validation.
- Duplicate start requests.
- Attempted unauthorised tool invocation.

The application must fail safely and provide understandable error messages.

---

28. Scientific benchmarking requirements

Develop reproducible benchmark datasets covering:

Benchmark| Evaluation objective
Prompt compression| Reduce tokens while preserving accuracy
Customer support| Preserve response correctness
Structured extraction| Preserve JSON validity and extraction quality
Educational simulation| Preserve learning outcome coverage
Agent optimisation| Reduce unnecessary model and tool calls
Workflow optimisation| Reduce execution steps
Multi-agent optimisation| Reduce communication overhead

Compare EvoTune against:

- Unoptimised baseline.
- Deterministic prompt compression.
- Random search.
- Evolutionary optimisation.
- Selected existing optimisation methods where feasible.

Use equivalent evaluation datasets and comparable resource budgets.

Report:

- Input tokens.
- Output tokens.
- Model calls.
- Monetary expenditure.
- CPU runtime.
- Peak memory usage where measurable.
- Task quality.
- Optimisation expenditure.
- Holdout validation results.
- Random seed.
- Model version.
- Hardware configuration.

Report unsuccessful experiments and negative results.

Do not fabricate benchmark results.

28.1 Proposed performance targets

These are validation targets, not guaranteed outcomes.

Metric| Initial target
Token reduction| At least 20% on a suitable benchmark
Quality retention| At least 95% of baseline
Cost reduction| Positive measured savings on a suitable paid workload
CPU compatibility| Core functionality without a GPU
Budget enforcement| No new paid requests after budget exhaustion
Reproducibility| Repeatable deterministic mock experiments
Core test coverage| At least 80%
Installation| Documented local installation without mandatory cloud services

If targets are not achieved, document the results and limitations rather than adjusting metrics to manufacture success.

---

29. MVP acceptance criteria

The MVP is considered complete only when the following criteria are satisfied:

- [ ] EvoTune installs on a CPU-based computer.
- [ ] The backend launches successfully.
- [ ] The dashboard launches successfully.
- [ ] A deterministic mock experiment completes.
- [ ] At least one local model provider functions.
- [ ] At least one remote model provider is implemented and tested.
- [ ] EvoPrompt performs actual evolutionary optimisation.
- [ ] EvoAgent supports bounded configuration optimisation.
- [ ] EvoModel supports inference configuration optimisation.
- [ ] EvoFlow supports bounded workflow optimisation.
- [ ] Actual or explicitly estimated token usage is recorded.
- [ ] Actual or explicitly estimated execution costs are recorded.
- [ ] Quality constraints are enforced.
- [ ] Budget limits are enforced.
- [ ] Experiment progress appears on the dashboard.
- [ ] Experiments persist across application restarts.
- [ ] Optimised configurations can be exported.
- [ ] Holdout validation is implemented.
- [ ] Baseline comparisons are reproducible.
- [ ] At least one benchmark demonstrates measured efficiency improvements.
- [ ] The Python SDK is executable.
- [ ] API documentation is available.
- [ ] Security checks pass.
- [ ] Dependency licences are documented.
- [ ] Installation documentation is complete.
- [ ] Automated tests pass.

EvoSwarm, model weight evolution and live ManaEd/ManaSim integrations must be labelled according to their actual implementation status.

---

30. Installation and deployment

Provide a documented installation experience targeting:

git clone https://github.com/manaed-ai/evotune.git
cd evotune
cp .env.example .env
docker compose up --build

Target local services:

Dashboard:

http://localhost:3000

API:

http://localhost:8000

API documentation:

http://localhost:8000/docs

Also provide a non-Docker installation method for users who prefer native Python and Node.js environments.

The default installation must include a working mock provider requiring no API credentials or model downloads.

Local model installation must be separately documented.

The proposed GitHub URL must not be presented as an existing repository until publication is confirmed.

---

31. Documentation deliverables

Create:

- README.md.
- Installation guide.
- Quick-start guide.
- User guide.
- Developer guide.
- API reference.
- Python SDK reference.
- Architecture documentation.
- Evolutionary algorithm documentation.
- Benchmark methodology.
- CPU performance guide.
- Model provider configuration guide.
- ManaEd integration guide.
- ManaSim integration guide.
- Troubleshooting guide.
- Security policy.
- Contribution guidelines.
- Licence documentation.
- Known limitations.
- Release notes.

Include dashboard screenshots from the actual working application.

Do not substitute conceptual screenshots for implemented functionality.

---

32. Foundational academic research

Use the following research as the initial scientific foundation.

1. Qiu, X., Gan, Y., Hayes, C. F., Liang, Q., Xu, Y., Dailey, R., Meyerson, E., Hodjat, B., & Miikkulainen, R. (2026). Evolution strategies at scale: LLM fine-tuning beyond reinforcement learning. Proceedings of the 43rd International Conference on Machine Learning. https://arxiv.org/abs/2509.24372

2. Salimans, T., Ho, J., Chen, X., Sidor, S., & Sutskever, I. (2017). Evolution strategies as a scalable alternative to reinforcement learning. https://arxiv.org/abs/1703.03864

3. Khattab, O., et al. (2024). DSPy: Compiling declarative language model calls into self-improving pipelines. https://arxiv.org/abs/2310.03714

4. Guo, Q., et al. (2024). Connecting large language models with evolutionary algorithms yields powerful prompt optimizers. https://arxiv.org/abs/2309.08532

5. Hansen, N. (2016). The CMA evolution strategy: A tutorial. https://arxiv.org/abs/1604.00772

Verify publication metadata and inspect the original papers before making scientific claims.

Distinguish between:

- Published research findings.
- Implemented algorithms.
- Proposed extensions.
- Experimental features.
- Independently reproduced results.

Do not claim that prompt evolution reproduces full-parameter evolutionary fine-tuning.

---

33. Final deliverables

Upon completion, Grokbot must provide:

1. Complete source code.
2. Working evolutionary optimisation engine.
3. Functional REST API.
4. Functional Python SDK.
5. Functional web dashboard.
6. SQLite database and migrations.
7. Local and remote model provider integrations.
8. Reproducible benchmark datasets.
9. Automated test suite.
10. Docker Compose configuration.
11. Native installation instructions.
12. Research and dependency audit.
13. Security assessment.
14. Actual benchmark results.
15. Dashboard screenshots.
16. Development expenditure report where measurable.
17. Known limitations.
18. Future development roadmap.
19. Release candidate v0.1.0.
20. GitHub publication-ready repository.

Publishing the repository requires explicit approval.

---

34. Final development instructions to Grokbot

Begin implementation immediately within the authorised workspace.

First inspect the available virtual computer, installed development tools, coding agents, hardware resources and repository permissions.

Then:

1. Save this document as PRD.md.
2. Conduct the research and dependency audit.
3. Create the architecture and implementation backlog.
4. Scaffold the repository.
5. Build the smallest executable end-to-end optimisation experiment.
6. Validate the core evolutionary engine.
7. Integrate real model providers.
8. Implement the API and persistent storage.
9. Build the functional dashboard.
10. Implement additional optimisation engines.
11. Conduct benchmarking and security testing.
12. Prepare the release candidate.

Maintain a continuously updated development log.

Do not stop after generating the architecture, repository structure or user interface.

Do not report functionality as complete unless it has been implemented and tested.

If a dependency, provider or research method is unsuitable, select the simplest viable alternative and document the decision.

If a feature cannot be implemented within the available hardware or authorised budget, isolate it as experimental and continue developing the remaining product.

The final objective is a functional, accessible, scientifically grounded and economically efficient open-source AI optimisation platform.

Build EvoTune as a product people can actually install and use.
