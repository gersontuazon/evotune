export type EngineName = "prompt" | "agent" | "model" | "flow" | "swarm";

export type ExperimentStatus =
  | "draft"
  | "queued"
  | "running"
  | "stopping"
  | "stopped"
  | "completed"
  | "failed"
  | "budget_exhausted"
  | "validation_failed";

export interface HealthResponse {
  status: string;
  version?: string;
  db?: string;
}

export interface EngineInfo {
  name: string;
  description: string;
  experimental: boolean;
  priority?: string;
}

export interface ModelInfo {
  id: string;
  context_length?: number | null;
  input_price_per_1k?: number | null;
  output_price_per_1k?: number | null;
  price_source?: string | null;
  quantizations?: string[];
  local?: boolean;
  [key: string]: unknown;
}

export interface ProviderInfo {
  name: string;
  available: boolean;
  is_paid: boolean;
  local: boolean;
  capabilities?: Record<string, unknown>;
  models: ModelInfo[];
}

export interface Dataset {
  id: string;
  name: string;
  split: "dev" | "holdout" | null;
  record_count: number;
  created_at: string;
  checksum: string;
}

export interface DatasetListResponse {
  items: Dataset[];
  total: number;
}

export interface Objectives {
  token_efficiency: number;
  cost_efficiency: number;
}

export interface Constraints {
  minimum_quality_retention: number;
  minimum_quality_absolute: number | null;
  max_workers: number;
  must_keep: string[];
  tool_allowlist: string[];
  allowed_models: string[];
  mandatory_nodes: string[];
}

export interface Budget {
  max_cost_usd: number;
  max_total_tokens: number | null;
  max_model_calls: number | null;
  max_runtime_seconds: number | null;
}

export interface EvaluatorConfig {
  scorer: string;
  params: Record<string, unknown>;
}

export interface GenerationParams {
  temperature: number;
  top_p: number;
  max_tokens: number;
}

export interface LLMMutationConfig {
  enabled: boolean;
  probability: number;
  model: string | null;
}

export interface ExperimentConfig {
  name: string;
  engine: EngineName;
  provider: string;
  model: string;
  baseline: Record<string, unknown>;
  dataset_id: string | null;
  holdout_dataset_id: string | null;
  holdout_fraction: number;
  population_size: number;
  generations: number;
  elite_count: number;
  mutation_probability: number;
  crossover_probability: number;
  tournament_size: number;
  early_stopping_patience: number;
  seed: number;
  objectives: Objectives;
  constraints: Constraints;
  budget: Budget;
  allow_remote: boolean;
  evaluator: EvaluatorConfig;
  generation_params: GenerationParams;
  provider_options: Record<string, unknown>;
  llm_mutation: LLMMutationConfig;
}

export interface Cmp {
  baseline_quality: number | null;
  best_quality: number | null;
  quality_retention: number | null;
  baseline_mean_tokens: number | null;
  best_mean_tokens: number | null;
  token_reduction_pct: number | null;
  baseline_mean_cost_usd: number | null;
  best_mean_cost_usd: number | null;
  cost_reduction_pct: number | null;
  cost_source: string | null;
  token_source: string | null;
  baseline_mean_latency_s: number | null;
  best_mean_latency_s: number | null;
}

export interface Comparison {
  dev: Cmp | null;
  holdout: Cmp | null;
  best_is_baseline: boolean;
}

export interface ExperimentSummary {
  id: string;
  name: string;
  engine: EngineName | string;
  provider: string;
  model: string;
  status: ExperimentStatus;
  created_at: string;
  updated_at: string;
  best_fitness: number | null;
  token_reduction_pct: number | null;
  quality_retention: number | null;
}

export interface Experiment extends ExperimentSummary {
  config: ExperimentConfig;
  stop_reason: string | null;
  error: string | null;
  current_generation: number;
  comparison: Comparison | null;
  notes: string[];
}

export interface GenStats {
  generation: number;
  population: number;
  evaluated: number;
  invalid: number;
  rejected: number;
  feasible: number;
  dedup_hits: number;
  cache_hits: number;
  model_calls: number;
  best_candidate_id: string | null;
  best_fitness: number | null;
  best_quality: number | null;
  best_mean_tokens: number | null;
  best_mean_cost_usd: number | null;
  mean_fitness: number | null;
  cumulative_tokens: number;
  cumulative_cost_usd: number;
  cumulative_model_calls: number;
  no_improve?: number;
}

export interface ExpenditureCategory {
  cost_usd: number;
  tokens: number;
  model_calls: number;
  cache_hits: number;
}

export interface Expenditure {
  by_category: Record<string, ExpenditureCategory>;
  total: {
    cost_usd: number;
    paid_cost_usd?: number;
    tokens: number;
    model_calls: number;
    cache_hits: number;
  };
  limits?: {
    max_cost_usd?: number | null;
    max_total_tokens?: number | null;
    max_model_calls?: number | null;
    max_runtime_seconds?: number | null;
    max_generations?: number | null;
  };
  elapsed_s?: number | null;
  exhausted_reason?: string | null;
}

export interface Metrics {
  experiment_id: string;
  status: ExperimentStatus;
  baseline: {
    quality: number | null;
    mean_tokens: number | null;
    mean_cost_usd: number | null;
    cost_source?: string | null;
    token_source?: string | null;
  } | null;
  fitness_params: {
    q0?: number | null;
    t0?: number | null;
    c0?: number | null;
    q_min?: number | null;
    w_tokens?: number | null;
    w_cost?: number | null;
    cost_available?: boolean;
    [key: string]: unknown;
  } | null;
  fitness_notes: string[];
  generations: GenStats[];
  comparison: Comparison | null;
  expenditure: Expenditure | null;
  cache?: {
    entries: number;
    hits: number;
    misses: number;
  } | null;
}

export interface CandidateRow {
  id: string;
  generation: number;
  parent_ids: string[];
  operator: string;
  status: "pending" | "invalid" | "evaluated" | "rejected" | "error";
  fitness: number | null;
  feasible: boolean;
  quality: number | null;
  mean_tokens: number | null;
  mean_cost_usd: number | null;
  violations: string[];
  is_baseline: boolean;
  is_elite: boolean;
  fingerprint: string;
  config: Record<string, unknown>;
}

export interface EventRow {
  seq: number;
  type: string;
  generation: number;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface ExportPayload {
  experiment_id: string;
  engine: string;
  status: string;
  provider: string;
  model: string;
  configuration: Record<string, unknown> | null;
  comparison: Comparison | null;
  evotune_version?: string;
}
