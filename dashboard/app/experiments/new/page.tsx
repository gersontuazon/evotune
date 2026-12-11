"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import yaml from "js-yaml";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Play,
  Sliders,
  Upload,
} from "lucide-react";
import {
  createExperiment,
  getDatasets,
  getEngines,
  getProviders,
  startExperiment,
  uploadDataset,
} from "@/lib/api";
import {
  DEFAULT_EXPERIMENT_CONFIG,
  DEFAULT_PROMPT_BASELINE,
  ENGINE_BASELINE_TEMPLATES,
  FALLBACK_ENGINES,
  GLOSSARY,
  SCORER_OPTIONS,
} from "@/lib/defaults";
import type {
  Dataset,
  EngineInfo,
  EngineName,
  ExperimentConfig,
  ProviderInfo,
} from "@/lib/types";
import { cn, formatDateTime, formatInteger, formatUsd } from "@/lib/utils";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { InfoTooltip } from "@/components/ui/tooltip";

const STEPS = [
  { id: 1, title: "Engine", short: "Engine" },
  { id: 2, title: "Model", short: "Model" },
  { id: 3, title: "Baseline", short: "Baseline" },
  { id: 4, title: "Dataset", short: "Dataset" },
  { id: 5, title: "Objectives", short: "Objectives" },
  { id: 6, title: "Constraints", short: "Constraints" },
  { id: 7, title: "Budget", short: "Budget" },
  { id: 8, title: "Review", short: "Review" },
  { id: 9, title: "Start", short: "Start" },
] as const;

function parseLines(text: string): string[] {
  return text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
}

function parseBaselineObject(
  engine: EngineName,
  rawText: string
): { value: Record<string, unknown> | null; error: string | null } {
  if (engine === "prompt") {
    const trimmed = rawText.trim();
    if (!trimmed) {
      return { value: null, error: "Please enter a baseline system prompt." };
    }
    return { value: { system_prompt: rawText }, error: null };
  }
  try {
    const parsed = yaml.load(rawText);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return {
        value: null,
        error: "Baseline configuration must be a JSON or YAML object.",
      };
    }
    return { value: parsed as Record<string, unknown>, error: null };
  } catch (err) {
    return {
      value: null,
      error:
        err instanceof Error
          ? `Invalid JSON/YAML: ${err.message}`
          : "Could not parse baseline configuration.",
    };
  }
}

export default function NewExperimentWizardPage() {
  const router = useRouter();

  const [step, setStep] = React.useState<number>(1);
  const [advanced, setAdvanced] = React.useState<boolean>(false);

  // Remote options
  const [engines, setEngines] = React.useState<EngineInfo[]>(FALLBACK_ENGINES);
  const [providers, setProviders] = React.useState<ProviderInfo[]>([]);
  const [datasets, setDatasets] = React.useState<Dataset[]>([]);
  const [metaError, setMetaError] = React.useState<string | null>(null);

  // Step 1
  const [name, setName] = React.useState<string>(DEFAULT_EXPERIMENT_CONFIG.name);
  const [engine, setEngine] = React.useState<EngineName>("prompt");

  // Step 2
  const [provider, setProvider] = React.useState<string>("mock");
  const [model, setModel] = React.useState<string>("mock-small");
  const [allowRemote, setAllowRemote] = React.useState<boolean>(false);
  const [temperature, setTemperature] = React.useState<number>(0);
  const [topP, setTopP] = React.useState<number>(1);
  const [maxTokens, setMaxTokens] = React.useState<number>(256);

  // Step 3
  const [baselineText, setBaselineText] = React.useState<string>(
    DEFAULT_PROMPT_BASELINE
  );
  const [baselineUploadName, setBaselineUploadName] = React.useState<string>("");

  // Step 4
  const [datasetId, setDatasetId] = React.useState<string>("");
  const [holdoutDatasetId, setHoldoutDatasetId] = React.useState<string>("");
  const [holdoutFraction, setHoldoutFraction] = React.useState<number>(0.3);
  const [scorer, setScorer] = React.useState<string>("exact_match");
  const [uploadName, setUploadName] = React.useState<string>("");
  const [uploadFile, setUploadFile] = React.useState<File | null>(null);
  const [uploadingDataset, setUploadingDataset] = React.useState<boolean>(false);
  const [uploadError, setUploadError] = React.useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = React.useState<string | null>(null);

  // Step 5
  const [tokenWeight, setTokenWeight] = React.useState<number>(0.5);
  const [costWeight, setCostWeight] = React.useState<number>(0.5);
  const [populationSize, setPopulationSize] = React.useState<number>(8);
  const [generations, setGenerations] = React.useState<number>(10);
  const [eliteCount, setEliteCount] = React.useState<number>(2);
  const [mutationProb, setMutationProb] = React.useState<number>(0.3);
  const [crossoverProb, setCrossoverProb] = React.useState<number>(0.2);
  const [tournamentSize, setTournamentSize] = React.useState<number>(3);
  const [patience, setPatience] = React.useState<number>(3);
  const [seed, setSeed] = React.useState<number>(42);
  const [llmMutationEnabled, setLlmMutationEnabled] =
    React.useState<boolean>(false);

  // Step 6
  const [minQualityRetention, setMinQualityRetention] =
    React.useState<number>(0.95);
  const [minQualityAbsolute, setMinQualityAbsolute] = React.useState<string>("");
  const [mustKeepText, setMustKeepText] = React.useState<string>("");
  const [toolAllowlistText, setToolAllowlistText] = React.useState<string>("");
  const [allowedModelsText, setAllowedModelsText] = React.useState<string>("");
  const [mandatoryNodesText, setMandatoryNodesText] = React.useState<string>("");

  // Step 7
  const [maxCostUsd, setMaxCostUsd] = React.useState<number>(0);
  const [maxTotalTokens, setMaxTotalTokens] = React.useState<string>("50000");
  const [maxRuntimeSeconds, setMaxRuntimeSeconds] =
    React.useState<string>("1800");
  const [maxModelCalls, setMaxModelCalls] = React.useState<string>("");

  // Step 8 / 9
  const [showRawJson, setShowRawJson] = React.useState<boolean>(false);
  const [submitting, setSubmitting] = React.useState<boolean>(false);
  const [submitError, setSubmitError] = React.useState<string | null>(null);
  const [createdId, setCreatedId] = React.useState<string | null>(null);
  const [stepError, setStepError] = React.useState<string | null>(null);

  // Load engines, providers, datasets from API
  React.useEffect(() => {
    let cancelled = false;
    async function loadMeta() {
      setMetaError(null);
      const [engRes, provRes, dsRes] = await Promise.allSettled([
        getEngines(),
        getProviders(),
        getDatasets({ limit: 100 }),
      ]);
      if (cancelled) return;

      if (engRes.status === "fulfilled" && engRes.value.engines?.length) {
        setEngines(engRes.value.engines);
      }

      if (provRes.status === "fulfilled" && provRes.value.providers?.length) {
        const list = provRes.value.providers;
        setProviders(list);
        const preferred =
          list.find((p) => p.name === "mock") ??
          list.find((p) => p.available) ??
          list[0];
        if (preferred) {
          setProvider(preferred.name);
          if (preferred.models?.length > 0) {
            setModel(preferred.models[0].id);
          }
        }
      } else {
        setMetaError(
          "Could not load providers from the API. Defaulting to mock provider."
        );
      }

      if (dsRes.status === "fulfilled") {
        const list = dsRes.value.items ?? [];
        setDatasets(list);
        if (list.length > 0) {
          setDatasetId((prev) => prev || list[0].id);
        }
      }
    }
    void loadMeta();
    return () => {
      cancelled = true;
    };
  }, []);

  const selectedProviderObj = React.useMemo(
    () => providers.find((p) => p.name === provider) ?? null,
    [providers, provider]
  );

  const availableModels = React.useMemo(
    () => selectedProviderObj?.models ?? [],
    [selectedProviderObj]
  );

  const handleEngineChange = (next: EngineName) => {
    setEngine(next);
    setBaselineUploadName("");
    if (next === "prompt") {
      setBaselineText(DEFAULT_PROMPT_BASELINE);
    } else {
      setBaselineText(
        JSON.stringify(ENGINE_BASELINE_TEMPLATES[next], null, 2)
      );
    }
  };

  const handleProviderChange = (nextProvider: string) => {
    setProvider(nextProvider);
    const found = providers.find((p) => p.name === nextProvider);
    if (found && found.models.length > 0) {
      setModel(found.models[0].id);
    }
    if (found && found.local) {
      setAllowRemote(false);
    }
  };

  const handleBaselineFileUpload = async (
    e: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBaselineUploadName(file.name);
    const content = await file.text();
    if (engine === "prompt") {
      try {
        const parsed = yaml.load(content);
        if (
          parsed &&
          typeof parsed === "object" &&
          !Array.isArray(parsed) &&
          typeof (parsed as Record<string, unknown>).system_prompt === "string"
        ) {
          setBaselineText(
            String((parsed as Record<string, unknown>).system_prompt)
          );
          return;
        }
      } catch {
        // treat as plain prompt text
      }
      setBaselineText(content);
    } else {
      setBaselineText(content);
    }
  };

  const handleDatasetUpload = async () => {
    if (!uploadFile) {
      setUploadError("Please choose a .jsonl, .json, or .yaml file first.");
      return;
    }
    setUploadingDataset(true);
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const dsName =
        uploadName.trim() || uploadFile.name.replace(/\.[^.]+$/, "");
      const created = await uploadDataset(uploadFile, dsName, "dev");
      setDatasets((prev) => [created, ...prev]);
      setDatasetId(created.id);
      setUploadName("");
      setUploadFile(null);
      setUploadSuccess(
        `Uploaded "${created.name}" (${created.record_count} records) and selected it.`
      );
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : "Failed to upload dataset."
      );
    } finally {
      setUploadingDataset(false);
    }
  };

  const handleTokenWeightChange = (val: number) => {
    const clamped = Math.max(0, Math.min(1, Math.round(val * 100) / 100));
    setTokenWeight(clamped);
    setCostWeight(Math.round((1 - clamped) * 100) / 100);
  };

  const handleCostWeightChange = (val: number) => {
    const clamped = Math.max(0, Math.min(1, Math.round(val * 100) / 100));
    setCostWeight(clamped);
    setTokenWeight(Math.round((1 - clamped) * 100) / 100);
  };

  const parsedBaseline = React.useMemo(
    () => parseBaselineObject(engine, baselineText),
    [engine, baselineText]
  );

  const buildPayload = React.useCallback((): ExperimentConfig => {
    const safeElite = Math.min(eliteCount, Math.max(0, populationSize - 1));
    const parsedMaxTokens = maxTotalTokens.trim()
      ? Number(maxTotalTokens)
      : null;
    const parsedMaxRuntime = maxRuntimeSeconds.trim()
      ? Number(maxRuntimeSeconds)
      : null;
    const parsedMaxCalls = maxModelCalls.trim() ? Number(maxModelCalls) : null;
    const parsedAbsQuality = minQualityAbsolute.trim()
      ? Number(minQualityAbsolute)
      : null;

    return {
      name: name.trim() || "EvoTune Experiment",
      engine,
      provider,
      model: model.trim() || "mock-small",
      baseline: parsedBaseline.value ?? {},
      dataset_id: datasetId || null,
      holdout_dataset_id: holdoutDatasetId || null,
      holdout_fraction: holdoutFraction,
      population_size: populationSize,
      generations,
      elite_count: safeElite,
      mutation_probability: mutationProb,
      crossover_probability: crossoverProb,
      tournament_size: tournamentSize,
      early_stopping_patience: patience,
      seed,
      objectives: {
        token_efficiency: tokenWeight,
        cost_efficiency: costWeight,
      },
      constraints: {
        minimum_quality_retention: minQualityRetention,
        minimum_quality_absolute: parsedAbsQuality,
        max_workers: 1,
        must_keep: parseLines(mustKeepText),
        tool_allowlist: parseLines(toolAllowlistText),
        allowed_models: parseLines(allowedModelsText),
        mandatory_nodes: parseLines(mandatoryNodesText),
      },
      budget: {
        max_cost_usd: maxCostUsd,
        max_total_tokens:
          parsedMaxTokens !== null && !Number.isNaN(parsedMaxTokens)
            ? parsedMaxTokens
            : null,
        max_model_calls:
          parsedMaxCalls !== null && !Number.isNaN(parsedMaxCalls)
            ? parsedMaxCalls
            : null,
        max_runtime_seconds:
          parsedMaxRuntime !== null && !Number.isNaN(parsedMaxRuntime)
            ? parsedMaxRuntime
            : null,
      },
      allow_remote: allowRemote,
      evaluator: {
        scorer,
        params: {},
      },
      generation_params: {
        temperature,
        top_p: topP,
        max_tokens: maxTokens,
      },
      provider_options: {},
      llm_mutation: {
        enabled: llmMutationEnabled,
        probability: 0.2,
        model: null,
      },
    };
  }, [
    name,
    engine,
    provider,
    model,
    parsedBaseline.value,
    datasetId,
    holdoutDatasetId,
    holdoutFraction,
    populationSize,
    generations,
    eliteCount,
    mutationProb,
    crossoverProb,
    tournamentSize,
    patience,
    seed,
    tokenWeight,
    costWeight,
    minQualityRetention,
    minQualityAbsolute,
    mustKeepText,
    toolAllowlistText,
    allowedModelsText,
    mandatoryNodesText,
    maxCostUsd,
    maxTotalTokens,
    maxModelCalls,
    maxRuntimeSeconds,
    allowRemote,
    scorer,
    temperature,
    topP,
    maxTokens,
    llmMutationEnabled,
  ]);

  const validateCurrentStep = (): string | null => {
    if (step === 1) {
      if (!name.trim()) return "Please enter an experiment name.";
    }
    if (step === 2) {
      if (!provider.trim() || !model.trim()) {
        return "Please select a provider and model.";
      }
    }
    if (step === 3) {
      if (parsedBaseline.error) return parsedBaseline.error;
    }
    if (step === 4) {
      if (!datasetId) {
        return "Please select an existing evaluation dataset or upload a new JSONL/JSON/YAML file.";
      }
    }
    if (step === 5) {
      if (Math.abs(tokenWeight + costWeight - 1) > 1e-4) {
        return "Token and cost efficiency weights must sum to 1.0.";
      }
      if (eliteCount >= populationSize) {
        return "Elite count must be strictly smaller than population size.";
      }
    }
    if (step === 6) {
      if (minQualityRetention < 0 || minQualityRetention > 1) {
        return "Minimum quality retention must be between 0 and 1.";
      }
    }
    if (step === 7) {
      if (maxCostUsd < 0) {
        return "Maximum cost cannot be negative.";
      }
    }
    return null;
  };

  const handleNext = () => {
    const err = validateCurrentStep();
    if (err) {
      setStepError(err);
      return;
    }
    setStepError(null);
    setStep((s) => Math.min(9, s + 1));
  };

  const handleBack = () => {
    setStepError(null);
    setStep((s) => Math.max(1, s - 1));
  };

  const handleStartExperiment = async () => {
    setSubmitError(null);
    if (!datasetId) {
      setSubmitError("A dataset is required before starting an experiment.");
      return;
    }
    if (parsedBaseline.error) {
      setSubmitError(parsedBaseline.error);
      return;
    }

    setSubmitting(true);
    try {
      let expId = createdId;
      if (!expId) {
        const created = await createExperiment(buildPayload());
        expId = created.id;
        setCreatedId(expId);
      }
      await startExperiment(expId);
      router.push(`/experiments/${expId}`);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Failed to start experiment."
      );
      setSubmitting(false);
    }
  };

  const selectedDataset = datasets.find((d) => d.id === datasetId) ?? null;
  const payload = React.useMemo(() => buildPayload(), [buildPayload]);

  const paidWarning =
    selectedProviderObj?.is_paid && (!allowRemote || maxCostUsd <= 0);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            New Experiment Wizard
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Step {step} of {STEPS.length}: {STEPS[step - 1].title}. Recommended
            defaults are pre-filled so you can start safely in minutes.
          </p>
        </div>

        <div className="flex items-center gap-2.5 rounded-lg border bg-card px-3 py-2">
          <Sliders className="h-4 w-4 text-muted-foreground" />
          <Label htmlFor="wizard-advanced-toggle" className="cursor-pointer">
            Advanced mode
          </Label>
          <Switch
            id="wizard-advanced-toggle"
            data-testid="wizard-advanced-toggle"
            checked={advanced}
            onCheckedChange={setAdvanced}
          />
        </div>
      </div>

      {/* Step progress bar */}
      <nav aria-label="Wizard steps" className="overflow-x-auto pb-1">
        <ol className="flex min-w-[640px] items-center justify-between gap-1">
          {STEPS.map((s) => {
            const done = step > s.id;
            const current = step === s.id;
            return (
              <li key={s.id} className="flex-1">
                <button
                  type="button"
                  data-testid={`wizard-step-${s.id}`}
                  onClick={() => {
                    if (s.id <= step) {
                      setStepError(null);
                      setStep(s.id);
                    }
                  }}
                  className={cn(
                    "flex w-full flex-col items-center gap-1 rounded-md px-1.5 py-2 text-center transition-colors",
                    current
                      ? "bg-primary/10 text-primary"
                      : done
                      ? "text-foreground hover:bg-muted"
                      : "text-muted-foreground cursor-default"
                  )}
                >
                  <span
                    className={cn(
                      "flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold",
                      current
                        ? "bg-primary text-primary-foreground"
                        : done
                        ? "bg-emerald-600 text-white"
                        : "bg-muted text-muted-foreground"
                    )}
                  >
                    {done ? <Check className="h-3.5 w-3.5" /> : s.id}
                  </span>
                  <span className="text-[11px] font-medium">{s.short}</span>
                </button>
              </li>
            );
          })}
        </ol>
      </nav>

      {metaError && <Alert variant="warning">{metaError}</Alert>}
      {stepError && (
        <Alert variant="destructive" data-testid="wizard-step-error">
          {stepError}
        </Alert>
      )}

      <Card data-testid={`wizard-panel-step-${step}`}>
        {/* STEP 1: ENGINE */}
        {step === 1 && (
          <>
            <CardHeader>
              <CardTitle>Step 1: Select optimisation engine</CardTitle>
              <CardDescription>
                Choose what EvoTune should optimise and give your experiment a
                clear name.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="exp-name">Experiment name</Label>
                <Input
                  id="exp-name"
                  data-testid="wizard-experiment-name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., Customer support prompt optimisation"
                />
              </div>

              <div className="space-y-2">
                <Label>Optimisation engine</Label>
                <div className="grid gap-3 sm:grid-cols-2">
                  {engines.map((eng) => {
                    const selected = engine === eng.name;
                    return (
                      <button
                        key={eng.name}
                        type="button"
                        data-testid={`wizard-engine-${eng.name}`}
                        onClick={() =>
                          handleEngineChange(eng.name as EngineName)
                        }
                        className={cn(
                          "flex flex-col items-start rounded-lg border p-4 text-left transition-all",
                          selected
                            ? "border-primary bg-primary/5 ring-2 ring-primary/20"
                            : "hover:border-foreground/30 hover:bg-muted/40"
                        )}
                      >
                        <div className="flex w-full items-center justify-between gap-2">
                          <span className="font-semibold capitalize">
                            {eng.name}
                          </span>
                          <div className="flex items-center gap-1.5">
                            {eng.experimental && (
                              <Badge variant="warning">Experimental</Badge>
                            )}
                            {eng.name === "prompt" && (
                              <Badge variant="success">Recommended</Badge>
                            )}
                          </div>
                        </div>
                        <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                          {eng.description}
                        </p>
                      </button>
                    );
                  })}
                </div>
              </div>
            </CardContent>
          </>
        )}

        {/* STEP 2: PROVIDER & MODEL */}
        {step === 2 && (
          <>
            <CardHeader>
              <CardTitle>Step 2: Select local or remote model</CardTitle>
              <CardDescription>
                Choose the model provider used to evaluate candidates. The mock
                provider runs locally with zero API keys or spend.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="wizard-provider">Model provider</Label>
                  <Select
                    id="wizard-provider"
                    data-testid="wizard-provider-select"
                    value={provider}
                    onChange={(e) => handleProviderChange(e.target.value)}
                  >
                    {providers.length > 0 ? (
                      providers.map((p) => (
                        <option key={p.name} value={p.name}>
                          {p.name} ({p.local ? "Local" : "Remote"}
                          {p.is_paid ? " · Paid" : " · Free"}
                          {!p.available ? " · Unavailable" : ""})
                        </option>
                      ))
                    ) : (
                      <option value="mock">mock (Local · Free)</option>
                    )}
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="wizard-model">Model</Label>
                  {availableModels.length > 0 ? (
                    <Select
                      id="wizard-model"
                      data-testid="wizard-model-select"
                      value={model}
                      onChange={(e) => setModel(e.target.value)}
                    >
                      {availableModels.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.id}
                          {m.context_length
                            ? ` (${formatInteger(m.context_length)} ctx)`
                            : ""}
                        </option>
                      ))}
                    </Select>
                  ) : (
                    <Input
                      id="wizard-model"
                      data-testid="wizard-model-input"
                      value={model}
                      onChange={(e) => setModel(e.target.value)}
                      placeholder="mock-small"
                    />
                  )}
                </div>
              </div>

              {selectedProviderObj && (
                <div className="flex flex-wrap items-center gap-2 rounded-md border bg-muted/40 p-3 text-xs">
                  <Badge
                    variant={
                      selectedProviderObj.available ? "success" : "destructive"
                    }
                  >
                    {selectedProviderObj.available
                      ? "Available"
                      : "Unavailable"}
                  </Badge>
                  <Badge variant="outline">
                    {selectedProviderObj.local
                      ? "Local execution"
                      : "Remote API"}
                  </Badge>
                  <Badge
                    variant={selectedProviderObj.is_paid ? "warning" : "info"}
                  >
                    {selectedProviderObj.is_paid
                      ? "Paid provider"
                      : "No API spend"}
                  </Badge>
                </div>
              )}

              {(!selectedProviderObj || !selectedProviderObj.local) && (
                <div className="flex items-center justify-between rounded-lg border p-3.5">
                  <div className="space-y-0.5 pr-4">
                    <Label htmlFor="wizard-allow-remote">
                      Allow remote API requests
                    </Label>
                    <p className="text-xs text-muted-foreground">
                      Required before EvoTune will call a paid or remote model
                      provider.
                    </p>
                  </div>
                  <Switch
                    id="wizard-allow-remote"
                    data-testid="wizard-allow-remote"
                    checked={allowRemote}
                    onCheckedChange={setAllowRemote}
                  />
                </div>
              )}

              {advanced && (
                <div className="space-y-3 rounded-lg border bg-muted/20 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Advanced generation settings
                  </p>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="space-y-1.5">
                      <Label htmlFor="gen-temp">Temperature</Label>
                      <Input
                        id="gen-temp"
                        data-testid="wizard-temperature"
                        type="number"
                        step="0.1"
                        min="0"
                        max="2"
                        value={temperature}
                        onChange={(e) => setTemperature(Number(e.target.value))}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="gen-top-p">Top-p</Label>
                      <Input
                        id="gen-top-p"
                        data-testid="wizard-top-p"
                        type="number"
                        step="0.05"
                        min="0.05"
                        max="1"
                        value={topP}
                        onChange={(e) => setTopP(Number(e.target.value))}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="gen-max-tokens">Max output tokens</Label>
                      <Input
                        id="gen-max-tokens"
                        data-testid="wizard-gen-max-tokens"
                        type="number"
                        min="1"
                        max="32768"
                        value={maxTokens}
                        onChange={(e) => setMaxTokens(Number(e.target.value))}
                      />
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 3: BASELINE */}
        {step === 3 && (
          <>
            <CardHeader>
              <CardTitle>
                Step 3: Enter or upload baseline configuration
              </CardTitle>
              <CardDescription>
                {engine === "prompt"
                  ? "Provide the starting system prompt you want EvoTune to shorten and optimise."
                  : `Provide the starting ${engine} configuration as JSON or YAML.`}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Label htmlFor="wizard-baseline-textarea">
                  {engine === "prompt"
                    ? "Baseline system prompt"
                    : `Baseline ${engine} config (JSON or YAML)`}
                </Label>
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border bg-background px-3 py-1.5 text-xs font-medium hover:bg-accent">
                  <Upload className="h-3.5 w-3.5" />
                  Upload file
                  <input
                    type="file"
                    accept=".txt,.json,.yaml,.yml,.md"
                    data-testid="wizard-baseline-file"
                    onChange={(e) => void handleBaselineFileUpload(e)}
                    className="sr-only"
                  />
                </label>
              </div>

              {baselineUploadName && (
                <p className="text-xs text-muted-foreground">
                  Loaded from file:{" "}
                  <span className="font-medium text-foreground">
                    {baselineUploadName}
                  </span>
                </p>
              )}

              <Textarea
                id="wizard-baseline-textarea"
                data-testid="wizard-baseline-textarea"
                value={baselineText}
                onChange={(e) => setBaselineText(e.target.value)}
                rows={engine === "prompt" ? 7 : 12}
                className={engine === "prompt" ? "" : "font-mono text-xs"}
              />

              {parsedBaseline.error ? (
                <Alert variant="destructive">{parsedBaseline.error}</Alert>
              ) : (
                <p className="text-xs text-emerald-700 dark:text-emerald-400">
                  Configuration format is valid.
                </p>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 4: DATASET */}
        {step === 4 && (
          <>
            <CardHeader>
              <CardTitle>Step 4: Select or upload evaluation dataset</CardTitle>
              <CardDescription>
                EvoTune measures quality and token usage across these examples
                to keep only safe, high-quality candidates.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="wizard-dataset-select">
                  Existing evaluation dataset
                </Label>
                <Select
                  id="wizard-dataset-select"
                  data-testid="wizard-dataset-select"
                  value={datasetId}
                  onChange={(e) => setDatasetId(e.target.value)}
                >
                  <option value="">-- Select a dataset --</option>
                  {datasets.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name} ({d.record_count} records
                      {d.split ? ` · ${d.split}` : ""})
                    </option>
                  ))}
                </Select>
                {selectedDataset && (
                  <p className="text-xs text-muted-foreground">
                    Selected:{" "}
                    <span className="font-medium text-foreground">
                      {selectedDataset.name}
                    </span>{" "}
                    · {selectedDataset.record_count} records · Uploaded{" "}
                    {formatDateTime(selectedDataset.created_at)}
                  </p>
                )}
              </div>

              <div className="rounded-lg border border-dashed bg-muted/20 p-4 space-y-3">
                <p className="text-sm font-medium">
                  Or upload a new dataset (.jsonl, .json, or .yaml)
                </p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="wizard-upload-name">Dataset name</Label>
                    <Input
                      id="wizard-upload-name"
                      data-testid="wizard-dataset-upload-name"
                      placeholder="e.g., Support FAQ synthetic dev"
                      value={uploadName}
                      onChange={(e) => setUploadName(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="wizard-upload-file">Dataset file</Label>
                    <Input
                      id="wizard-upload-file"
                      data-testid="wizard-dataset-file"
                      type="file"
                      accept=".jsonl,.json,.yaml,.yml"
                      onChange={(e) =>
                        setUploadFile(e.target.files?.[0] ?? null)
                      }
                    />
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Button
                    variant="secondary"
                    size="sm"
                    data-testid="wizard-dataset-upload-btn"
                    onClick={() => void handleDatasetUpload()}
                    disabled={uploadingDataset || !uploadFile}
                  >
                    <Upload className="h-3.5 w-3.5" />
                    {uploadingDataset ? "Uploading…" : "Upload & select"}
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    Synthetic data only · Max 50 MB
                  </span>
                </div>
                {uploadError && (
                  <Alert variant="destructive">{uploadError}</Alert>
                )}
                {uploadSuccess && (
                  <Alert variant="success">{uploadSuccess}</Alert>
                )}
              </div>

              {advanced && (
                <div className="space-y-4 rounded-lg border bg-muted/20 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Advanced evaluation &amp; holdout settings
                  </p>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="space-y-1.5">
                      <Label
                        htmlFor="wizard-scorer"
                        className="flex items-center gap-1"
                      >
                        Quality scorer
                      </Label>
                      <Select
                        id="wizard-scorer"
                        data-testid="wizard-scorer-select"
                        value={scorer}
                        onChange={(e) => setScorer(e.target.value)}
                      >
                        {SCORER_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </Select>
                    </div>
                    <div className="space-y-1.5">
                      <Label
                        htmlFor="wizard-holdout-frac"
                        className="flex items-center gap-1"
                      >
                        Holdout fraction
                        <InfoTooltip content={GLOSSARY.holdout} />
                      </Label>
                      <Input
                        id="wizard-holdout-frac"
                        data-testid="wizard-holdout-fraction"
                        type="number"
                        step="0.05"
                        min="0"
                        max="0.9"
                        value={holdoutFraction}
                        onChange={(e) =>
                          setHoldoutFraction(Number(e.target.value))
                        }
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="wizard-holdout-ds">
                        Explicit holdout dataset
                      </Label>
                      <Select
                        id="wizard-holdout-ds"
                        data-testid="wizard-holdout-dataset-select"
                        value={holdoutDatasetId}
                        onChange={(e) => setHoldoutDatasetId(e.target.value)}
                      >
                        <option value="">Auto-split from dev dataset</option>
                        {datasets.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.name} ({d.record_count} records)
                          </option>
                        ))}
                      </Select>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 5: OBJECTIVES */}
        {step === 5 && (
          <>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                Step 5: Configure optimisation objectives
                <InfoTooltip content={GLOSSARY.fitness} />
              </CardTitle>
              <CardDescription>
                Balance how strongly EvoTune rewards fewer tokens versus lower
                monetary cost. Weights always total 1.00.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="space-y-3 rounded-lg border p-4">
                <div className="flex items-center justify-between text-sm">
                  <span>Token efficiency ({Math.round(tokenWeight * 100)}%)</span>
                  <span>Cost efficiency ({Math.round(costWeight * 100)}%)</span>
                </div>
                <input
                  type="range"
                  aria-label="Balance between token efficiency and cost efficiency"
                  data-testid="wizard-objectives-slider"
                  min={0}
                  max={1}
                  step={0.05}
                  value={tokenWeight}
                  onChange={(e) =>
                    handleTokenWeightChange(Number(e.target.value))
                  }
                  className="w-full accent-primary"
                />
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="wizard-weight-token">
                      Token efficiency weight
                    </Label>
                    <Input
                      id="wizard-weight-token"
                      data-testid="wizard-weight-token"
                      type="number"
                      step="0.05"
                      min="0"
                      max="1"
                      value={tokenWeight}
                      onChange={(e) =>
                        handleTokenWeightChange(Number(e.target.value))
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="wizard-weight-cost">
                      Cost efficiency weight
                    </Label>
                    <Input
                      id="wizard-weight-cost"
                      data-testid="wizard-weight-cost"
                      type="number"
                      step="0.05"
                      min="0"
                      max="1"
                      value={costWeight}
                      onChange={(e) =>
                        handleCostWeightChange(Number(e.target.value))
                      }
                    />
                  </div>
                </div>
                <p className="text-xs text-muted-foreground">
                  Sum of weights:{" "}
                  <strong className="tabular-nums text-foreground">
                    {(tokenWeight + costWeight).toFixed(2)}
                  </strong>
                  . Note: when baseline cost is $0 (e.g. local/mock runs),
                  EvoTune automatically focuses 100% on token reduction.
                </p>
              </div>

              {advanced && (
                <div className="space-y-4 rounded-lg border bg-muted/20 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Advanced search parameters
                  </p>
                  <div className="grid gap-4 sm:grid-cols-4">
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-pop">Population size</Label>
                      <Input
                        id="adv-pop"
                        data-testid="wizard-population-size"
                        type="number"
                        min="2"
                        max="256"
                        value={populationSize}
                        onChange={(e) =>
                          setPopulationSize(Number(e.target.value))
                        }
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-gen">Generations</Label>
                      <Input
                        id="adv-gen"
                        data-testid="wizard-generations"
                        type="number"
                        min="1"
                        max="1000"
                        value={generations}
                        onChange={(e) => setGenerations(Number(e.target.value))}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-elite">Elite count</Label>
                      <Input
                        id="adv-elite"
                        data-testid="wizard-elite-count"
                        type="number"
                        min="0"
                        max={Math.max(0, populationSize - 1)}
                        value={eliteCount}
                        onChange={(e) => setEliteCount(Number(e.target.value))}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-seed">Random seed</Label>
                      <Input
                        id="adv-seed"
                        data-testid="wizard-seed"
                        type="number"
                        value={seed}
                        onChange={(e) => setSeed(Number(e.target.value))}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-mut">Mutation prob.</Label>
                      <Input
                        id="adv-mut"
                        data-testid="wizard-mutation-prob"
                        type="number"
                        step="0.05"
                        min="0"
                        max="1"
                        value={mutationProb}
                        onChange={(e) =>
                          setMutationProb(Number(e.target.value))
                        }
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-cross">Crossover prob.</Label>
                      <Input
                        id="adv-cross"
                        data-testid="wizard-crossover-prob"
                        type="number"
                        step="0.05"
                        min="0"
                        max="1"
                        value={crossoverProb}
                        onChange={(e) =>
                          setCrossoverProb(Number(e.target.value))
                        }
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-tourn">Tournament size</Label>
                      <Input
                        id="adv-tourn"
                        data-testid="wizard-tournament-size"
                        type="number"
                        min="1"
                        value={tournamentSize}
                        onChange={(e) =>
                          setTournamentSize(Number(e.target.value))
                        }
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-pat">Early stop patience</Label>
                      <Input
                        id="adv-pat"
                        data-testid="wizard-early-stopping"
                        type="number"
                        min="1"
                        value={patience}
                        onChange={(e) => setPatience(Number(e.target.value))}
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-1">
                    <div>
                      <Label htmlFor="adv-llm-mut">
                        Enable LLM-assisted rewrite mutations
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        Off by default. Uses extra model calls accounted against
                        your budget.
                      </p>
                    </div>
                    <Switch
                      id="adv-llm-mut"
                      data-testid="wizard-llm-mutation"
                      checked={llmMutationEnabled}
                      onCheckedChange={setLlmMutationEnabled}
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 6: CONSTRAINTS */}
        {step === 6 && (
          <>
            <CardHeader>
              <CardTitle>Step 6: Define quality and safety constraints</CardTitle>
              <CardDescription>
                Any candidate that drops below your quality floor or deletes
                mandatory lines is automatically rejected.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="space-y-2">
                <Label
                  htmlFor="wizard-min-quality"
                  className="flex items-center gap-1.5"
                >
                  Minimum quality retention (0.00 – 1.00)
                  <InfoTooltip content={GLOSSARY.quality_retention} />
                </Label>
                <div className="flex items-center gap-4">
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.01}
                    value={minQualityRetention}
                    onChange={(e) =>
                      setMinQualityRetention(Number(e.target.value))
                    }
                    className="flex-1 accent-primary"
                  />
                  <Input
                    id="wizard-min-quality"
                    data-testid="wizard-min-quality-retention"
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={minQualityRetention}
                    onChange={(e) =>
                      setMinQualityRetention(Number(e.target.value))
                    }
                    className="w-24 tabular-nums"
                  />
                </div>
                <p className="text-xs text-muted-foreground">
                  Recommended default: 0.95 (keeps at least 95% of baseline
                  quality).
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="wizard-must-keep">
                  Mandatory lines to preserve (one per line, optional)
                </Label>
                <Textarea
                  id="wizard-must-keep"
                  data-testid="wizard-must-keep"
                  rows={4}
                  value={mustKeepText}
                  onChange={(e) => setMustKeepText(e.target.value)}
                  placeholder="Do not invent policies or prices."
                />
                <p className="text-xs text-muted-foreground">
                  Safety instructions or compliance phrases listed here must
                  remain intact in every candidate.
                </p>
              </div>

              {advanced && (
                <div className="space-y-4 rounded-lg border bg-muted/20 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Advanced guardrails
                  </p>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-abs-qual">
                        Minimum absolute quality (optional, 0–1)
                      </Label>
                      <Input
                        id="adv-abs-qual"
                        data-testid="wizard-min-quality-absolute"
                        type="number"
                        step="0.05"
                        min="0"
                        max="1"
                        placeholder="Leave blank for none"
                        value={minQualityAbsolute}
                        onChange={(e) => setMinQualityAbsolute(e.target.value)}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-tools">
                        Tool allowlist (one per line)
                      </Label>
                      <Textarea
                        id="adv-tools"
                        data-testid="wizard-tool-allowlist"
                        rows={2}
                        value={toolAllowlistText}
                        onChange={(e) => setToolAllowlistText(e.target.value)}
                        placeholder="lookup_order"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-models">
                        Allowed models (one per line)
                      </Label>
                      <Textarea
                        id="adv-models"
                        data-testid="wizard-allowed-models"
                        rows={2}
                        value={allowedModelsText}
                        onChange={(e) => setAllowedModelsText(e.target.value)}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="adv-nodes">
                        Mandatory flow nodes (one per line)
                      </Label>
                      <Textarea
                        id="adv-nodes"
                        data-testid="wizard-mandatory-nodes"
                        rows={2}
                        value={mandatoryNodesText}
                        onChange={(e) => setMandatoryNodesText(e.target.value)}
                      />
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 7: BUDGET */}
        {step === 7 && (
          <>
            <CardHeader>
              <CardTitle>Step 7: Configure execution budget</CardTitle>
              <CardDescription>
                Set hard stop limits so optimisation never exceeds your cost,
                token, or time allowance.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="space-y-2">
                  <Label htmlFor="wizard-max-cost">Max cost (USD)</Label>
                  <Input
                    id="wizard-max-cost"
                    data-testid="wizard-budget-max-cost"
                    type="number"
                    step="0.5"
                    min="0"
                    value={maxCostUsd}
                    onChange={(e) => setMaxCostUsd(Number(e.target.value))}
                  />
                  <p className="text-xs text-muted-foreground">
                    Default $0 blocks all paid remote API calls.
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="wizard-max-tokens">Max total tokens</Label>
                  <Input
                    id="wizard-max-tokens"
                    data-testid="wizard-budget-max-tokens"
                    type="number"
                    min="0"
                    value={maxTotalTokens}
                    onChange={(e) => setMaxTotalTokens(e.target.value)}
                    placeholder="50000"
                  />
                  <p className="text-xs text-muted-foreground">
                    Leave blank for no token cap.
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="wizard-max-runtime">
                    Max runtime (seconds)
                  </Label>
                  <Input
                    id="wizard-max-runtime"
                    data-testid="wizard-budget-max-runtime"
                    type="number"
                    min="0"
                    value={maxRuntimeSeconds}
                    onChange={(e) => setMaxRuntimeSeconds(e.target.value)}
                    placeholder="1800"
                  />
                  <p className="text-xs text-muted-foreground">
                    Default 1800 s (30 minutes).
                  </p>
                </div>
              </div>

              {advanced && (
                <div className="rounded-lg border bg-muted/20 p-4">
                  <div className="max-w-xs space-y-1.5">
                    <Label htmlFor="wizard-max-calls">
                      Max model calls (optional)
                    </Label>
                    <Input
                      id="wizard-max-calls"
                      data-testid="wizard-budget-max-calls"
                      type="number"
                      min="1"
                      value={maxModelCalls}
                      onChange={(e) => setMaxModelCalls(e.target.value)}
                      placeholder="Unlimited"
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </>
        )}

        {/* STEP 8: REVIEW */}
        {step === 8 && (
          <>
            <CardHeader>
              <CardTitle>Step 8: Review experiment configuration</CardTitle>
              <CardDescription>
                Double-check your settings before launching the optimisation
                run.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {paidWarning && (
                <Alert variant="warning">
                  <div className="flex items-start gap-2">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>
                      You selected a paid provider ({provider}) while remote
                      calls are disabled or Max cost is $0. The backend will
                      mark this experiment as validation_failed unless you allow
                      remote calls and set a positive USD budget.
                    </span>
                  </div>
                </Alert>
              )}

              <dl
                data-testid="wizard-review-summary"
                className="grid gap-3 rounded-lg border bg-muted/20 p-4 text-sm sm:grid-cols-2"
              >
                <div>
                  <dt className="text-xs text-muted-foreground">Name</dt>
                  <dd className="font-medium">{payload.name}</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Engine</dt>
                  <dd className="font-medium capitalize">{payload.engine}</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">
                    Provider / Model
                  </dt>
                  <dd className="font-medium">
                    {payload.provider} / {payload.model}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Dataset</dt>
                  <dd className="font-medium">
                    {selectedDataset
                      ? `${selectedDataset.name} (${selectedDataset.record_count} records)`
                      : payload.dataset_id || "None selected"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Objectives</dt>
                  <dd className="font-medium tabular-nums">
                    Tokens {Math.round(payload.objectives.token_efficiency * 100)}
                    % / Cost{" "}
                    {Math.round(payload.objectives.cost_efficiency * 100)}%
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">
                    Quality constraint
                  </dt>
                  <dd className="font-medium tabular-nums">
                    Retain ≥{" "}
                    {Math.round(
                      payload.constraints.minimum_quality_retention * 100
                    )}
                    % · {payload.constraints.must_keep.length} mandatory line(s)
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Budget caps</dt>
                  <dd className="font-medium tabular-nums">
                    {formatUsd(payload.budget.max_cost_usd)} ·{" "}
                    {payload.budget.max_total_tokens !== null
                      ? `${formatInteger(payload.budget.max_total_tokens)} tokens`
                      : "No token cap"}{" "}
                    ·{" "}
                    {payload.budget.max_runtime_seconds !== null
                      ? `${payload.budget.max_runtime_seconds}s`
                      : "No time cap"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">
                    Search schedule
                  </dt>
                  <dd className="font-medium tabular-nums">
                    {payload.population_size} candidates × {payload.generations}{" "}
                    generations (seed {payload.seed})
                  </dd>
                </div>
              </dl>

              <div>
                <Button
                  variant="outline"
                  size="sm"
                  data-testid="wizard-toggle-raw-json"
                  onClick={() => setShowRawJson((v) => !v)}
                >
                  {showRawJson ? "Hide" : "Show"} API JSON payload
                </Button>
                {showRawJson && (
                  <pre className="mt-3 max-h-72 overflow-auto rounded-lg border bg-muted/40 p-3 text-xs">
                    {JSON.stringify(payload, null, 2)}
                  </pre>
                )}
              </div>
            </CardContent>
          </>
        )}

        {/* STEP 9: START */}
        {step === 9 && (
          <>
            <CardHeader>
              <CardTitle>Step 9: Start experiment</CardTitle>
              <CardDescription>
                Ready to create and launch your optimisation run. You will be
                taken immediately to the live monitoring view.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-start gap-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                <div>
                  <p className="font-medium text-emerald-900 dark:text-emerald-200">
                    Configuration ready: {payload.name}
                  </p>
                  <p className="mt-1 text-xs text-emerald-800 dark:text-emerald-300">
                    Clicking &ldquo;Start Experiment&rdquo; sends your
                    configuration to <code>POST /v1/experiments</code> and
                    immediately triggers <code>POST /start</code>.
                  </p>
                </div>
              </div>

              {submitError && (
                <Alert variant="destructive" data-testid="wizard-submit-error">
                  <strong>Could not start experiment:</strong> {submitError}
                </Alert>
              )}

              <div className="pt-2">
                <Button
                  size="lg"
                  data-testid="wizard-start"
                  onClick={() => void handleStartExperiment()}
                  disabled={submitting}
                  className="w-full sm:w-auto"
                >
                  <Play className="h-4 w-4" />
                  {submitting ? "Creating & starting…" : "Start Experiment"}
                </Button>
              </div>
            </CardContent>
          </>
        )}

        <CardFooter className="flex items-center justify-between border-t pt-4">
          <Button
            variant="outline"
            data-testid="wizard-back"
            onClick={handleBack}
            disabled={step === 1 || submitting}
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>

          {step < 9 ? (
            <Button data-testid="wizard-next" onClick={handleNext}>
              Next
              <ArrowRight className="h-4 w-4" />
            </Button>
          ) : (
            <span className="text-xs text-muted-foreground">
              Final step — click Start Experiment above
            </span>
          )}
        </CardFooter>
      </Card>
    </div>
  );
}
