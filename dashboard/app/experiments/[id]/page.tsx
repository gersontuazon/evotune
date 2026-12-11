"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Activity,
  BarChart3,
  Play,
  RefreshCw,
  RotateCcw,
  Square,
  Terminal,
  Trophy,
} from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  getExperiment,
  getExperimentCandidates,
  getExperimentEvents,
  getExperimentMetrics,
  resumeExperiment,
  startExperiment,
  stopExperiment,
} from "@/lib/api";
import { GLOSSARY } from "@/lib/defaults";
import type {
  Budget,
  CandidateRow,
  EventRow,
  Experiment,
  Metrics,
} from "@/lib/types";
import {
  formatDateTime,
  formatDuration,
  formatInteger,
  formatNumber,
  formatRatioPct,
  formatUsd,
} from "@/lib/utils";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ui/status-badge";
import { InfoTooltip } from "@/components/ui/tooltip";

const ACTIVE_POLL_STATUSES = new Set([
  "draft",
  "queued",
  "running",
  "stopping",
]);
const RESUMABLE_STATUSES = new Set(["stopped", "failed", "budget_exhausted"]);

function formatRemaining(
  limit: number | null | undefined,
  used: number | null | undefined,
  formatter: (n: number) => string
): string {
  if (limit === null || limit === undefined) return "Unlimited";
  const remaining = Math.max(0, limit - (used ?? 0));
  return `${formatter(remaining)} left`;
}

function summarizeEventPayload(ev: EventRow): string {
  const p = ev.payload ?? {};
  if (ev.type === "state_changed" && p.from && p.to) {
    return `${String(p.from)} → ${String(p.to)}`;
  }
  if (ev.type === "generation_completed") {
    const bf =
      typeof p.best_fitness === "number" ? p.best_fitness.toFixed(4) : "—";
    const feas = typeof p.feasible === "number" ? p.feasible : "—";
    return `best fitness ${bf}, feasible ${feas}`;
  }
  if (typeof p.message === "string") return p.message;
  if (typeof p.reason === "string") return p.reason;
  const entries = Object.entries(p).slice(0, 4);
  if (entries.length === 0) return "";
  return entries
    .map(([k, v]) => `${k}=${typeof v === "object" ? JSON.stringify(v) : String(v)}`)
    .join(" · ");
}

export default function LiveExperimentPage() {
  const params = useParams();
  const id = typeof params?.id === "string" ? params.id : "";

  const [experiment, setExperiment] = React.useState<Experiment | null>(null);
  const [metrics, setMetrics] = React.useState<Metrics | null>(null);
  const [candidates, setCandidates] = React.useState<CandidateRow[]>([]);
  const [events, setEvents] = React.useState<EventRow[]>([]);
  const lastSeqRef = React.useRef<number>(0);

  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [actionBusy, setActionBusy] = React.useState<boolean>(false);
  const [actionMessage, setActionMessage] = React.useState<string | null>(null);

  // Filters for population table
  const [genFilter, setGenFilter] = React.useState<string>("all");
  const [statusFilter, setStatusFilter] = React.useState<string>("all");

  // Optional budget override for resuming a budget_exhausted run
  const [showBudgetResume, setShowBudgetResume] = React.useState(false);
  const [resumeMaxCost, setResumeMaxCost] = React.useState<string>("");
  const [resumeMaxTokens, setResumeMaxTokens] = React.useState<string>("");
  const [resumeMaxRuntime, setResumeMaxRuntime] = React.useState<string>("");

  const fetchSnapshot = React.useCallback(async () => {
    if (!id) return;
    try {
      const [expRes, metRes, candRes, evRes] = await Promise.all([
        getExperiment(id),
        getExperimentMetrics(id).catch(() => null),
        getExperimentCandidates(id, { limit: 150, sort: "fitness" }).catch(
          () => ({ items: [], total: 0 })
        ),
        getExperimentEvents(id, {
          after_seq: lastSeqRef.current,
          limit: 100,
        }).catch(() => ({ items: [], last_seq: lastSeqRef.current })),
      ]);

      setExperiment(expRes);
      if (metRes) setMetrics(metRes);
      setCandidates(candRes.items ?? []);

      if (evRes.items && evRes.items.length > 0) {
        setEvents((prev) => {
          const seen = new Set(prev.map((e) => e.seq));
          const merged = [...prev];
          for (const item of evRes.items) {
            if (!seen.has(item.seq)) {
              merged.push(item);
              seen.add(item.seq);
            }
          }
          merged.sort((a, b) => a.seq - b.seq);
          return merged;
        });
      }
      if (typeof evRes.last_seq === "number" && evRes.last_seq > lastSeqRef.current) {
        lastSeqRef.current = evRes.last_seq;
      }
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load experiment data."
      );
    } finally {
      setLoading(false);
    }
  }, [id]);

  React.useEffect(() => {
    lastSeqRef.current = 0;
    setEvents([]);
    setLoading(true);
    void fetchSnapshot();
  }, [id, fetchSnapshot]);

  // Poll every 1.5 seconds while active
  React.useEffect(() => {
    if (!id) return;
    const status = experiment?.status;
    const shouldPoll = !status || ACTIVE_POLL_STATUSES.has(status);
    if (!shouldPoll) return;

    const timer = window.setInterval(() => {
      void fetchSnapshot();
    }, 1500);
    return () => window.clearInterval(timer);
  }, [id, experiment?.status, fetchSnapshot]);

  const handleStart = async () => {
    if (!id) return;
    setActionBusy(true);
    setActionMessage(null);
    try {
      const updated = await startExperiment(id);
      setExperiment(updated);
      setActionMessage("Experiment queued to start.");
      void fetchSnapshot();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start.");
    } finally {
      setActionBusy(false);
    }
  };

  const handleStop = async () => {
    if (!id) return;
    setActionBusy(true);
    setActionMessage(null);
    try {
      const updated = await stopExperiment(id);
      setExperiment(updated);
      setActionMessage("Stop requested — finishing current step safely.");
      void fetchSnapshot();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to stop.");
    } finally {
      setActionBusy(false);
    }
  };

  const handleResume = async () => {
    if (!id) return;
    setActionBusy(true);
    setActionMessage(null);
    try {
      let budgetOverride: Partial<Budget> | undefined;
      if (showBudgetResume) {
        const b: Partial<Budget> = {};
        if (resumeMaxCost.trim()) b.max_cost_usd = Number(resumeMaxCost);
        if (resumeMaxTokens.trim())
          b.max_total_tokens = Number(resumeMaxTokens);
        if (resumeMaxRuntime.trim())
          b.max_runtime_seconds = Number(resumeMaxRuntime);
        if (Object.keys(b).length > 0) budgetOverride = b;
      }
      const updated = await resumeExperiment(id, budgetOverride);
      setExperiment(updated);
      setShowBudgetResume(false);
      setActionMessage("Experiment resumed from latest checkpoint.");
      void fetchSnapshot();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resume.");
    } finally {
      setActionBusy(false);
    }
  };

  const bestCandidate = React.useMemo(() => {
    const feasible = candidates.filter(
      (c) => c.feasible && c.status === "evaluated"
    );
    const pool = feasible.length > 0 ? feasible : candidates;
    if (pool.length === 0) return null;
    return [...pool].sort((a, b) => (b.fitness ?? -Infinity) - (a.fitness ?? -Infinity))[0];
  }, [candidates]);

  const generationNumbers = React.useMemo(() => {
    const set = new Set<number>();
    for (const c of candidates) set.add(c.generation);
    return Array.from(set).sort((a, b) => b - a);
  }, [candidates]);

  const filteredCandidates = React.useMemo(() => {
    return candidates.filter((c) => {
      if (genFilter !== "all" && String(c.generation) !== genFilter) {
        return false;
      }
      if (statusFilter !== "all" && c.status !== statusFilter) {
        return false;
      }
      return true;
    });
  }, [candidates, genFilter, statusFilter]);

  const expenditure = metrics?.expenditure;
  const limits = expenditure?.limits ?? experiment?.config?.budget;
  const totalSpend = expenditure?.total;
  const generationsData = metrics?.generations ?? [];
  const isPolling =
    experiment !== null && ACTIVE_POLL_STATUSES.has(experiment.status);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">
              {experiment?.name ?? "Experiment Live View"}
            </h1>
            {experiment && (
              <span data-testid="live-status-badge">
                <StatusBadge status={experiment.status} />
              </span>
            )}
            {isPolling && (
              <Badge variant="outline" className="text-[11px]">
                <Activity className="h-3 w-3 animate-pulse text-primary" />
                Live polling (1.5s)
              </Badge>
            )}
          </div>
          {experiment && (
            <p className="mt-1 text-sm text-muted-foreground">
              Engine: <span className="capitalize">{experiment.engine}</span> ·
              Provider: {experiment.provider} / {experiment.model} · ID:{" "}
              <code className="text-xs">{experiment.id}</code>
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => void fetchSnapshot()}
            disabled={loading}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>

          {experiment?.status === "draft" && (
            <Button
              size="sm"
              onClick={() => void handleStart()}
              disabled={actionBusy}
            >
              <Play className="h-3.5 w-3.5" />
              Start
            </Button>
          )}

          {experiment &&
            (experiment.status === "queued" ||
              experiment.status === "running") && (
              <Button
                variant="destructive"
                size="sm"
                data-testid="live-stop-btn"
                onClick={() => void handleStop()}
                disabled={actionBusy}
              >
                <Square className="h-3.5 w-3.5" />
                Stop
              </Button>
            )}

          {experiment && RESUMABLE_STATUSES.has(experiment.status) && (
            <Button
              variant="default"
              size="sm"
              data-testid="live-resume-btn"
              onClick={() => {
                if (
                  experiment.status === "budget_exhausted" &&
                  !showBudgetResume
                ) {
                  setResumeMaxCost(
                    String((experiment.config.budget.max_cost_usd ?? 0) + 1)
                  );
                  setResumeMaxTokens(
                    experiment.config.budget.max_total_tokens
                      ? String(experiment.config.budget.max_total_tokens * 2)
                      : ""
                  );
                  setResumeMaxRuntime(
                    experiment.config.budget.max_runtime_seconds
                      ? String(experiment.config.budget.max_runtime_seconds * 2)
                      : ""
                  );
                  setShowBudgetResume(true);
                } else {
                  void handleResume();
                }
              }}
              disabled={actionBusy}
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Resume
            </Button>
          )}

          <Link href={`/experiments/${id}/results`} data-testid="live-results-link">
            <Button variant="secondary" size="sm">
              <BarChart3 className="h-3.5 w-3.5" />
              Results &amp; Export
            </Button>
          </Link>
        </div>
      </div>

      {actionMessage && <Alert variant="info">{actionMessage}</Alert>}
      {error && <Alert variant="destructive">{error}</Alert>}
      {experiment?.error && (
        <Alert variant="destructive">
          <strong>Experiment error:</strong> {experiment.error}
        </Alert>
      )}
      {experiment?.stop_reason && (
        <Alert variant="info">
          <strong>Stop reason:</strong> {experiment.stop_reason}
        </Alert>
      )}

      {/* Optional budget increase prompt before resuming budget_exhausted */}
      {showBudgetResume && (
        <Card className="border-amber-500/40">
          <CardHeader>
            <CardTitle className="text-base">
              Raise budget before resuming
            </CardTitle>
            <CardDescription>
              This run paused because a budget limit was reached. Increase any
              limit below and click Resume Run.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1">
              <Label>Max cost (USD)</Label>
              <Input
                type="number"
                step="0.5"
                min="0"
                value={resumeMaxCost}
                onChange={(e) => setResumeMaxCost(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label>Max total tokens</Label>
              <Input
                type="number"
                min="0"
                value={resumeMaxTokens}
                onChange={(e) => setResumeMaxTokens(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label>Max runtime (s)</Label>
              <Input
                type="number"
                min="0"
                value={resumeMaxRuntime}
                onChange={(e) => setResumeMaxRuntime(e.target.value)}
              />
            </div>
            <div className="sm:col-span-3 flex gap-2">
              <Button
                size="sm"
                onClick={() => void handleResume()}
                disabled={actionBusy}
              >
                Resume Run
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowBudgetResume(false)}
              >
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* KPI Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
        <Card>
          <CardContent className="p-4">
            <p className="flex items-center gap-1 text-xs text-muted-foreground">
              Generation
              <InfoTooltip content={GLOSSARY.generation} />
            </p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {experiment?.current_generation ?? 0} /{" "}
              {experiment?.config?.generations ?? "—"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <p className="flex items-center gap-1 text-xs text-muted-foreground">
              Current fitness
              <InfoTooltip content={GLOSSARY.fitness} />
            </p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {formatNumber(
                bestCandidate?.fitness ?? experiment?.best_fitness,
                4
              )}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Tokens spent</p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {formatInteger(totalSpend?.tokens)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {formatRemaining(
                limits?.max_total_tokens,
                totalSpend?.tokens,
                formatInteger
              )}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Cost spent</p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {formatUsd(totalSpend?.cost_usd)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {formatRemaining(
                limits?.max_cost_usd,
                totalSpend?.paid_cost_usd ?? totalSpend?.cost_usd,
                (v) => formatUsd(v)
              )}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Elapsed time</p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {formatDuration(expenditure?.elapsed_s)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {formatRemaining(
                limits?.max_runtime_seconds,
                expenditure?.elapsed_s,
                formatDuration
              )}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Model calls / cache</p>
            <p className="mt-1.5 text-xl font-semibold tabular-nums">
              {formatInteger(totalSpend?.model_calls)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {formatInteger(totalSpend?.cache_hits)} cache hits
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Best candidate + Live progress chart */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Trophy className="h-4 w-4 text-amber-500" />
              Best candidate
            </CardTitle>
            <CardDescription>
              Highest-fitness candidate satisfying quality and safety rules.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {bestCandidate ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <Badge variant="outline" className="font-mono">
                    {bestCandidate.id}
                  </Badge>
                  <Badge variant="secondary">
                    Gen {bestCandidate.generation}
                  </Badge>
                  <Badge variant="info">{bestCandidate.operator}</Badge>
                  {bestCandidate.is_baseline && (
                    <Badge variant="outline">Baseline</Badge>
                  )}
                  {bestCandidate.feasible ? (
                    <Badge variant="success">Feasible</Badge>
                  ) : (
                    <Badge variant="warning">Infeasible</Badge>
                  )}
                </div>

                <div className="grid grid-cols-2 gap-3 rounded-md bg-muted/40 p-3 text-sm sm:grid-cols-4">
                  <div>
                    <p className="text-[11px] text-muted-foreground">Fitness</p>
                    <p className="font-semibold tabular-nums">
                      {formatNumber(bestCandidate.fitness, 4)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-muted-foreground">Quality</p>
                    <p className="font-semibold tabular-nums">
                      {formatRatioPct(bestCandidate.quality)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-muted-foreground">
                      Mean tokens
                    </p>
                    <p className="font-semibold tabular-nums">
                      {formatNumber(bestCandidate.mean_tokens, 1)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-muted-foreground">
                      Mean cost
                    </p>
                    <p className="font-semibold tabular-nums">
                      {formatUsd(bestCandidate.mean_cost_usd)}
                    </p>
                  </div>
                </div>

                <div>
                  <p className="mb-1 text-xs font-medium text-muted-foreground">
                    Configuration preview
                  </p>
                  <pre className="max-h-40 overflow-auto rounded-md border bg-muted/30 p-3 text-xs whitespace-pre-wrap">
                    {typeof bestCandidate.config?.system_prompt === "string"
                      ? bestCandidate.config.system_prompt
                      : JSON.stringify(bestCandidate.config, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                Waiting for evaluated candidates…
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Progress by generation</CardTitle>
            <CardDescription>
              Live fitness and token trends updated every 1.5 seconds.
            </CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            {generationsData.length === 0 ? (
              <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
                Waiting for the first generation to complete…
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={generationsData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="generation" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="best_fitness"
                    name="Best fitness"
                    stroke="#6366f1"
                    strokeWidth={2}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="best_mean_tokens"
                    name="Best mean tokens"
                    stroke="#0ea5e9"
                    strokeWidth={2}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Candidate population table */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-1.5 text-base">
              Candidate population ({filteredCandidates.length})
              <InfoTooltip content={GLOSSARY.population} />
            </CardTitle>
            <CardDescription>
              Evaluation status, feasibility, tokens, and constraint checks for
              each candidate.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <Select
              aria-label="Filter by generation"
              value={genFilter}
              onChange={(e) => setGenFilter(e.target.value)}
              className="w-36"
            >
              <option value="all">All generations</option>
              {generationNumbers.map((g) => (
                <option key={g} value={String(g)}>
                  Generation {g}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter by candidate status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-36"
            >
              <option value="all">All statuses</option>
              <option value="evaluated">Evaluated</option>
              <option value="rejected">Rejected</option>
              <option value="invalid">Invalid</option>
              <option value="pending">Pending</option>
              <option value="error">Error</option>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table
              data-testid="live-population-table"
              className="w-full text-sm"
            >
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th className="pb-2 pr-3 font-medium">Candidate</th>
                  <th className="pb-2 pr-3 font-medium">Gen</th>
                  <th className="pb-2 pr-3 font-medium">Operator</th>
                  <th className="pb-2 pr-3 font-medium">Status</th>
                  <th className="pb-2 pr-3 font-medium">Feasible</th>
                  <th className="pb-2 pr-3 font-medium text-right">Fitness</th>
                  <th className="pb-2 pr-3 font-medium text-right">Quality</th>
                  <th className="pb-2 pr-3 font-medium text-right">
                    Mean tokens
                  </th>
                  <th className="pb-2 pr-3 font-medium text-right">
                    Mean cost
                  </th>
                  <th className="pb-2 font-medium">Violations</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {filteredCandidates.length === 0 ? (
                  <tr>
                    <td
                      colSpan={10}
                      className="py-8 text-center text-muted-foreground"
                    >
                      No candidates match the current filter.
                    </td>
                  </tr>
                ) : (
                  filteredCandidates.map((c) => (
                    <tr key={c.id} className="hover:bg-muted/40">
                      <td className="py-2.5 pr-3 font-mono text-xs">
                        <span>{c.id}</span>
                        {c.is_baseline && (
                          <Badge variant="outline" className="ml-1.5 text-[10px]">
                            Base
                          </Badge>
                        )}
                        {c.is_elite && (
                          <Badge variant="info" className="ml-1 text-[10px]">
                            Elite
                          </Badge>
                        )}
                      </td>
                      <td className="py-2.5 pr-3 tabular-nums">
                        {c.generation}
                      </td>
                      <td className="py-2.5 pr-3 text-xs text-muted-foreground">
                        {c.operator}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge status={c.status} />
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge variant={c.feasible ? "success" : "secondary"}>
                          {c.feasible ? "Yes" : "No"}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums">
                        {formatNumber(c.fitness, 4)}
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums">
                        {formatRatioPct(c.quality)}
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums">
                        {formatNumber(c.mean_tokens, 1)}
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums">
                        {formatUsd(c.mean_cost_usd)}
                      </td>
                      <td className="py-2.5 text-xs text-red-600 dark:text-red-400">
                        {c.violations?.length ? c.violations.join("; ") : "—"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Experiment logs */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Terminal className="h-4 w-4 text-muted-foreground" />
            Experiment logs ({events.length})
          </CardTitle>
          <CardDescription>
            Ordered event stream fetched incrementally from{" "}
            <code>/events?after_seq=…</code>.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div
            data-testid="live-events-log"
            className="max-h-72 space-y-1.5 overflow-y-auto rounded-md border bg-muted/30 p-3 font-mono text-xs"
          >
            {events.length === 0 ? (
              <p className="text-muted-foreground">No events recorded yet.</p>
            ) : (
              [...events].reverse().map((ev) => (
                <div
                  key={ev.seq}
                  className="flex flex-wrap items-baseline gap-2 border-b border-border/50 pb-1 last:border-0"
                >
                  <span className="text-muted-foreground">#{ev.seq}</span>
                  <span className="text-muted-foreground">
                    {formatDateTime(ev.created_at)}
                  </span>
                  <Badge variant="outline" className="text-[10px] font-mono">
                    {ev.type}
                  </Badge>
                  <span className="text-muted-foreground">
                    gen={ev.generation}
                  </span>
                  <span className="text-foreground">
                    {summarizeEventPayload(ev)}
                  </span>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
