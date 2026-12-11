import type { EngineInfo, EngineName, ExperimentConfig } from "./types";

export const FALLBACK_ENGINES: EngineInfo[] = [
  {
    name: "prompt",
    description:
      "Optimises system prompts to reduce token usage while keeping response quality above your minimum threshold.",
    experimental: false,
    priority: "P0",
  },
  {
    name: "agent",
    description:
      "Tunes AI agent instructions, tool limits, memory window, and retry settings for efficient task completion.",
    experimental: false,
    priority: "P0",
  },
  {
    name: "model",
    description:
      "Optimises inference parameters (temperature, max tokens, context length, routing). Inference config only — does not edit model weights.",
    experimental: false,
    priority: "P0",
  },
  {
    name: "flow",
    description:
      "Streamlines multi-step workflow graphs (DAGs) by tuning node prompts, optional steps, and retries.",
    experimental: false,
    priority: "P0",
  },
  {
    name: "swarm",
    description:
      "Experimental multi-agent topology and role optimisation across collaborative rounds.",
    experimental: true,
    priority: "P1",
  },
];

export const DEFAULT_PROMPT_BASELINE = `You are a helpful, accurate, and concise customer support assistant.
Please read each customer enquiry carefully and provide a clear, polite answer using only verified facts.
Do not invent policies or prices. Always keep answers brief and directly relevant to the user's question.`;

export const ENGINE_BASELINE_TEMPLATES: Record<EngineName, Record<string, unknown>> = {
  prompt: {
    system_prompt: DEFAULT_PROMPT_BASELINE,
  },
  agent: {
    system_prompt:
      "Solve the task accurately using available tools only when necessary.",
    model: "mock-small",
    tools: ["lookup_order", "search_kb"],
    max_output_tokens: 256,
    context_utilisation: 0.7,
    tool_call_limit: 3,
    memory_policy: "sliding_window",
    memory_k: 4,
    retry_limit: 1,
    reasoning_budget: 128,
    temperature: 0.0,
    max_steps: 5,
  },
  model: {
    model: "mock-small",
    temperature: 0.2,
    top_p: 0.95,
    max_tokens: 256,
    context_length: 4096,
    quantization: "none",
    system_prompt: "Answer clearly and concisely.",
  },
  flow: {
    nodes: [
      {
        id: "classify",
        type: "llm",
        prompt: "Classify the incoming request category concisely.",
        model: "mock-small",
        depends_on: [],
        optional: false,
        retries: 1,
        parallel: false,
      },
      {
        id: "respond",
        type: "llm",
        prompt: "Write a clear, brief response based on the classification.",
        model: "mock-small",
        depends_on: ["classify"],
        optional: false,
        retries: 1,
        parallel: false,
      },
    ],
    output: "respond",
    context: "concise",
  },
  swarm: {
    agents: [
      {
        role: "analyst",
        instructions: "Extract the key facts from the user query briefly.",
        model: "mock-small",
      },
      {
        role: "responder",
        instructions: "Compose a concise final answer using the extracted facts.",
        model: "mock-small",
      },
    ],
    rounds: 2,
    topology: "ring",
    termination: "consensus",
  },
};

export const SCORER_OPTIONS = [
  { value: "exact_match", label: "Exact match" },
  { value: "contains", label: "Contains expected text" },
  { value: "keyword", label: "Keyword coverage" },
  { value: "classification", label: "Classification label" },
  { value: "json_schema", label: "JSON schema check" },
  { value: "rule", label: "Rule-based check" },
  { value: "rubric", label: "Rubric scoring" },
  { value: "llm_judge", label: "LLM judge" },
];

export const DEFAULT_EXPERIMENT_CONFIG: ExperimentConfig = {
  name: "Prompt efficiency optimisation",
  engine: "prompt",
  provider: "mock",
  model: "mock-small",
  baseline: { system_prompt: DEFAULT_PROMPT_BASELINE },
  dataset_id: null,
  holdout_dataset_id: null,
  holdout_fraction: 0.3,
  population_size: 8,
  generations: 10,
  elite_count: 2,
  mutation_probability: 0.3,
  crossover_probability: 0.2,
  tournament_size: 3,
  early_stopping_patience: 3,
  seed: 42,
  objectives: {
    token_efficiency: 0.5,
    cost_efficiency: 0.5,
  },
  constraints: {
    minimum_quality_retention: 0.95,
    minimum_quality_absolute: null,
    max_workers: 1,
    must_keep: [],
    tool_allowlist: [],
    allowed_models: [],
    mandatory_nodes: [],
  },
  budget: {
    max_cost_usd: 0,
    max_total_tokens: 50000,
    max_model_calls: null,
    max_runtime_seconds: 1800,
  },
  allow_remote: false,
  evaluator: {
    scorer: "exact_match",
    params: {},
  },
  generation_params: {
    temperature: 0,
    top_p: 1,
    max_tokens: 256,
  },
  provider_options: {},
  llm_mutation: {
    enabled: false,
    probability: 0.2,
    model: null,
  },
};

export const GLOSSARY: Record<string, string> = {
  fitness:
    "Overall efficiency score combining token reduction and cost reduction relative to your original baseline, for candidates that pass all quality rules.",
  quality_retention:
    "How much of the original baseline quality score is preserved (for example, 95% means at most a 5% drop is permitted).",
  holdout:
    "A separate slice of your evaluation dataset held back during search and tested only at the end to verify results are not overfitted.",
  generation:
    "One round of creating, evaluating, and selecting improved configuration variants.",
  population:
    "The set of configuration candidates tested within a single generation.",
  feasible:
    "A candidate that satisfies every quality threshold and safety rule (such as mandatory lines).",
  optimisation_expenditure:
    "The one-time compute, token, and API spend incurred while searching for a better configuration — always disclosed alongside projected savings.",
  payback_period:
    "How many months of net operational savings it takes to recover the one-time optimisation expenditure. Shown as 'No payback' whenever monthly net savings are zero or negative.",
  token_source:
    "Indicates whether token counts were directly measured, reported by the model provider, or estimated (e.g. whitespace estimates for mock runs).",
  elite:
    "Top-performing candidates carried forward unchanged into the next generation so progress is never lost.",
};
