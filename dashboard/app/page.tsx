"use client";

import * as React from "react";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Clock,
  DollarSign,
  FlaskConical,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import {
  getExperimentCandidates,
  getExperimentMetrics,
  getExperiments,
} from "@/lib/api";
import { GLOSSARY } from "@/lib/defaults";
import type { CandidateRow, ExperimentSummary, Metrics } from "@/lib/types";
import {
  calculateSavings,
  formatDuration,
  formatInteger,
  formatNumber,
  formatPct,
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
import { EmptyState } from "@/components/ui/empty-state";
import { Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ui/status-badge";
import { InfoTooltip } from "@/components/ui/tooltip";

const ACTIVE_STATUSES = new Set(["queued", "running", "stopping"]);

interface KpiProps {
  title: string;
  value: string;
  subtitle?: string;
  tooltip?: string;
  badge?: string;
}

function KpiCard({ title, value, subtitle, tooltip, badge }: KpiProps) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-2">
          <p className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
            {title}
            {tooltip && <InfoTooltip content={tooltip} />}
          </p>
          {badge && (
            <Badge variant="outline" className="text-[10px]">
              {badge}
            </Badge>
          )}
        </div>
        <p className="mt-2 text-2xl font-semibold tracking-tight tabular-nums">
          {value}
        </p>
        {subtitle && (
          <p className="mt-1 text-xs text-muted-foreground">{subtitle}</p>
        )}
      </CardContent>
    </Card>
  );
}

export default function OverviewPage() {
  const [experiments, setExperiments] = React.useState<ExperimentSummary[]>([]);
  const [totalExperiments, setTotalExperiments] = React.useState<number>(0);
  const [metricsById, setMetricsById] = React.useState<Record<string, Metrics>>(
    {}
  );
  const [selectedId, setSelectedId] = React.useState<string>("");
  const [candidates, setCandidates] = React.useState<CandidateRow[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const loadData = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const listRes = await getExperiments({ limit: 100 });
      const items = listRes.items ?? [];
      setExperiments(items);
      setTotalExperiments(listRes.total ?? items.length);

      // Load real metrics for up to 12 most recent experiments to compute aggregate KPIs
      const sample = items.slice(0, 12);
      const settled = await Promise.allSettled(
        sample.map(async (exp) => ({
          id: exp.id,
          metrics: await getExperimentMetrics(exp.id),
        }))
      );
      const map: Record<string, Metrics> = {};
      for (const s of settled) {
        if (s.status === "fulfilled") {
          map[s.value.id] = s.value.metrics;
        }
      }
      setMetricsById(map);

      // Pick most recent experiment that has generations, else first experiment
      const withGens = items.find(
        (e) => (map[e.id]?.generations?.length ?? 0) > 0
      );
      const targetId = withGens?.id ?? items[0]?.id ?? "";
      setSelectedId((prev) =>
        prev && items.some((i) => i.id === prev) ? prev : targetId
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load overview metrics."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void loadData();
  }, [loadData]);

  // Fetch metrics + candidates whenever selectedId changes
  React.useEffect(() => {
    if (!selectedId) {
      setCandidates([]);
      return;
    }
    let cancelled = false;
    async function loadSelected() {
      try {
        if (!metricsById[selectedId]) {
          const m = await getExperimentMetrics(selectedId);
          if (!cancelled) {
            setMetricsById((prev) => ({ ...prev, [selectedId]: m }));
          }
        }
        const candRes = await getExperimentCandidates(selectedId, {
          limit: 50,
          sort: "fitness",
        });
        if (!cancelled) {
          setCandidates(candRes.items ?? []);
        }
      } catch {
        if (!cancelled) setCandidates([]);
      }
    }
    void loadSelected();
    return () => {
      cancelled = true;
    };
  }, [selectedId, metricsById]);

  // Compute aggregate real metrics across loaded experiments
  const aggregates = React.useMemo(() => {
    const activeCount = experiments.filter((e) =>
      ACTIVE_STATUSES.has(e.status)
    ).length;
    const completedCount = experiments.filter(
      (e) => e.status === "completed"
    ).length;

    const loadedMetrics = Object.values(metricsById);
    const cmps = loadedMetrics
      .map((m) => m.comparison?.holdout ?? m.comparison?.dev ?? null)
      .filter((c): c is NonNullable<typeof c> => c !== null);

    const avg = (nums: Array<number | null | undefined>): number | null => {
      const valid = nums.filter(
        (v): v is number => typeof v === "number" && !Number.isNaN(v)
      );
      if (valid.length === 0) return null;
      return valid.reduce((a, b) => a + b, 0) / valid.length;
    };

    const baselineTokens = avg(cmps.map((c) => c.baseline_mean_tokens));
    const optimisedTokens = avg(cmps.map((c) => c.best_mean_tokens));
    const tokenReductionPct =
      avg(cmps.map((c) => c.token_reduction_pct)) ??
      avg(experiments.map((e) => e.token_reduction_pct));
    const baselineCost = avg(cmps.map((c) => c.baseline_mean_cost_usd));
    const optimisedCost = avg(cmps.map((c) => c.best_mean_cost_usd));
    const qualityRetention =
      avg(cmps.map((c) => c.quality_retention)) ??
      avg(experiments.map((e) => e.quality_retention));
    const baselineLatency = avg(cmps.map((c) => c.baseline_mean_latency_s));
    const optimisedLatency = avg(cmps.map((c) => c.best_mean_latency_s));

    let totalExpCost = 0;
    let totalExpTokens = 0;
    let totalModelCalls = 0;
    let totalCacheHits = 0;
    let hasExpenditure = false;
    for (const m of loadedMetrics) {
      if (m.expenditure?.total) {
        hasExpenditure = true;
        totalExpCost += m.expenditure.total.cost_usd ?? 0;
        totalExpTokens += m.expenditure.total.tokens ?? 0;
        totalModelCalls += m.expenditure.total.model_calls ?? 0;
        totalCacheHits += m.expenditure.total.cache_hits ?? 0;
      }
    }

    const totalRequestsAttempted = totalModelCalls + totalCacheHits;
    const cacheAvoidancePct =
      totalRequestsAttempted > 0
        ? (totalCacheHits / totalRequestsAttempted) * 100
        : null;

    // Hypothetical deployment savings estimate based on average measured per-request delta @ 100k req/mo
    let hypotheticalMonthlyNet: number | null = null;
    if (baselineCost !== null && optimisedCost !== null) {
      const calc = calculateSavings({
        monthlyRequests: 100_000,
        baselineCostPerRequest: baselineCost,
        optimisedCostPerRequest: optimisedCost,
        optimisationExpenditure: totalExpCost,
        monthlyMaintenance: 0,
        deploymentMonths: 12,
      });
      hypotheticalMonthlyNet = calc.monthlyNetSavings;
    }

    return {
      activeCount,
      completedCount,
      baselineTokens,
      optimisedTokens,
      tokenReductionPct,
      baselineCost,
      optimisedCost,
      qualityRetention,
      baselineLatency,
      optimisedLatency,
      totalExpCost: hasExpenditure ? totalExpCost : null,
      totalExpTokens: hasExpenditure ? totalExpTokens : null,
      totalModelCalls: hasExpenditure ? totalModelCalls : null,
      totalCacheHits: hasExpenditure ? totalCacheHits : null,
      cacheAvoidancePct,
      hypotheticalMonthlyNet,
    };
  }, [experiments, metricsById]);

  const selectedExp = experiments.find((e) => e.id === selectedId) ?? null;
  const selectedMetrics = selectedId ? metricsById[selectedId] ?? null : null;
  const selectedGens = selectedMetrics?.generations ?? [];
  const selectedCmp =
    selectedMetrics?.comparison?.holdout ??
    selectedMetrics?.comparison?.dev ??
    null;

  const baselineVsOptimisedData = React.useMemo(() => {
    if (!selectedCmp) return [];
    return [
      {
        metric: "Mean Tokens",
        Baseline: selectedCmp.baseline_mean_tokens ?? 0,
        Optimised: selectedCmp.best_mean_tokens ?? 0,
      },
      {
        metric: "Quality (%)",
        Baseline: (selectedCmp.baseline_quality ?? 0) * 100,
        Optimised: (selectedCmp.best_quality ?? 0) * 100,
      },
      {
        metric: "Latency (ms)",
        Baseline: (selectedCmp.baseline_mean_latency_s ?? 0) * 1000,
        Optimised: (selectedCmp.best_mean_latency_s ?? 0) * 1000,
      },
    ];
  }, [selectedCmp]);

  const candidateScatterData = React.useMemo(
    () =>
      candidates
        .filter(
          (c) =>
            c.status === "evaluated" &&
            c.mean_tokens !== null &&
            c.quality !== null
        )
        .map((c) => ({
          id: c.id,
          tokens: Number((c.mean_tokens ?? 0).toFixed(2)),
          qualityPct: Number(((c.quality ?? 0) * 100).toFixed(2)),
          fitness: Number((c.fitness ?? 0).toFixed(4)),
          feasible: c.feasible,
          operator: c.operator,
        })),
    [candidates]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Live efficiency metrics computed directly from your EvoTune
            experiments.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => void loadData()}
            disabled={loading}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Link href="/experiments/new">
            <Button size="sm">
              <PlusCircle className="h-3.5 w-3.5" />
              New Experiment
            </Button>
          </Link>
        </div>
      </div>

      {error && (
        <Alert variant="warning">
          <strong>Could not load experiments:</strong> {error}
        </Alert>
      )}

      {!loading && experiments.length === 0 ? (
        <EmptyState
          icon={<FlaskConical className="h-6 w-6" />}
          title="No experiments recorded yet"
          description="Create your first optimisation experiment to measure real baseline vs optimised token usage, cost, and quality. No synthetic placeholder numbers are shown."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Link href="/experiments/new">
                <Button>
                  <PlusCircle className="h-4 w-4" />
                  Create First Experiment
                </Button>
              </Link>
              <Link href="/savings">
                <Button variant="outline">Open Savings Calculator</Button>
              </Link>
            </div>
          }
        />
      ) : (
        <>
          {/* Experiment Counts */}
          <section aria-label="Experiment summary counts">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                title="Total experiments"
                value={loading ? "…" : formatInteger(totalExperiments)}
                subtitle="All experiments tracked by the API"
              />
              <KpiCard
                title="Active experiments"
                value={loading ? "…" : formatInteger(aggregates.activeCount)}
                subtitle="Queued, running, or stopping"
              />
              <KpiCard
                title="Completed experiments"
                value={loading ? "…" : formatInteger(aggregates.completedCount)}
                subtitle="Finished full search & validation"
              />
              <KpiCard
                title="Task quality retention"
                value={formatRatioPct(aggregates.qualityRetention)}
                subtitle="Average retained quality vs baseline"
                tooltip={GLOSSARY.quality_retention}
              />
            </div>
          </section>

          {/* Token, Cost, Latency, Expenditure & Savings */}
          <section aria-label="Efficiency and expenditure metrics">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                title="Baseline vs optimised tokens"
                value={
                  aggregates.baselineTokens !== null &&
                  aggregates.optimisedTokens !== null
                    ? `${formatNumber(aggregates.baselineTokens, 1)} → ${formatNumber(aggregates.optimisedTokens, 1)}`
                    : "—"
                }
                subtitle={
                  aggregates.tokenReductionPct !== null
                    ? `Avg token reduction: ${formatPct(aggregates.tokenReductionPct)}`
                    : "Mean tokens per request"
                }
                tooltip={GLOSSARY.token_source}
              />
              <KpiCard
                title="Baseline vs optimised cost"
                value={
                  aggregates.baselineCost !== null &&
                  aggregates.optimisedCost !== null
                    ? `${formatUsd(aggregates.baselineCost)} → ${formatUsd(aggregates.optimisedCost)}`
                    : "—"
                }
                subtitle="Mean cost per request (USD)"
              />
              <KpiCard
                title="Total optimisation expenditure"
                value={formatUsd(aggregates.totalExpCost)}
                subtitle={
                  aggregates.totalExpTokens !== null
                    ? `${formatInteger(aggregates.totalExpTokens)} total tokens spent searching`
                    : "Measured across loaded runs"
                }
                tooltip={GLOSSARY.optimisation_expenditure}
              />
              <KpiCard
                title="Estimated deployment savings"
                value={
                  aggregates.hypotheticalMonthlyNet !== null
                    ? `${formatUsd(aggregates.hypotheticalMonthlyNet)} / mo`
                    : "—"
                }
                subtitle="Assumes 100,000 req/mo (adjust in Calculator)"
                badge="Hypothetical"
              />
            </div>

            <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <KpiCard
                title="Percentage token reduction"
                value={formatPct(aggregates.tokenReductionPct)}
                subtitle="Average reduction across evaluated runs"
              />
              <KpiCard
                title="Model calls avoided via cache"
                value={
                  aggregates.cacheAvoidancePct !== null
                    ? formatPct(aggregates.cacheAvoidancePct)
                    : "—"
                }
                subtitle={
                  aggregates.totalCacheHits !== null &&
                  aggregates.totalModelCalls !== null
                    ? `${formatInteger(aggregates.totalCacheHits)} cache hits vs ${formatInteger(aggregates.totalModelCalls)} model calls`
                    : "Cache reuse during search"
                }
              />
              <KpiCard
                title="Execution latency"
                value={
                  aggregates.baselineLatency !== null &&
                  aggregates.optimisedLatency !== null
                    ? `${formatDuration(aggregates.baselineLatency)} → ${formatDuration(aggregates.optimisedLatency)}`
                    : "—"
                }
                subtitle="Mean baseline vs optimised latency"
              />
            </div>
          </section>

          {/* Charts selector */}
          <Card>
            <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-4 w-4 text-primary" />
                  Generation &amp; Candidate Charts
                </CardTitle>
                <CardDescription>
                  Showing real generation history for the selected experiment.
                </CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Select
                  aria-label="Select experiment for charts"
                  value={selectedId}
                  onChange={(e) => setSelectedId(e.target.value)}
                  className="w-64"
                >
                  {experiments.map((exp) => (
                    <option key={exp.id} value={exp.id}>
                      {exp.name} ({exp.engine} · {exp.status})
                    </option>
                  ))}
                </Select>
                {selectedExp && (
                  <Link href={`/experiments/${selectedExp.id}/results`}>
                    <Button variant="outline" size="sm">
                      Results
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </Link>
                )}
              </div>
            </CardHeader>
          </Card>

          {selectedGens.length === 0 ? (
            <EmptyState
              icon={<Sparkles className="h-6 w-6" />}
              title="No generation metrics yet for this experiment"
              description="Once the selected experiment evaluates at least one generation, charts for tokens, fitness, cost, and quality will appear here."
              action={
                selectedExp && (
                  <Link href={`/experiments/${selectedExp.id}`}>
                    <Button variant="outline">Open Live Experiment View</Button>
                  </Link>
                )
              }
            />
          ) : (
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Token consumption by generation */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Zap className="h-4 w-4 text-sky-500" />
                    Token consumption by generation
                  </CardTitle>
                  <CardDescription>
                    Best candidate mean tokens per request across generations
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedGens}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="generation" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="best_mean_tokens"
                        name="Best mean tokens"
                        stroke="#0ea5e9"
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              {/* Fitness by generation */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Sparkles className="h-4 w-4 text-indigo-500" />
                    Fitness by generation
                    <InfoTooltip content={GLOSSARY.fitness} />
                  </CardTitle>
                  <CardDescription>
                    Best and population-average fitness score per generation
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedGens}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="generation" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="best_fitness"
                        name="Best fitness"
                        stroke="#6366f1"
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="mean_fitness"
                        name="Mean fitness"
                        stroke="#94a3b8"
                        strokeWidth={1.5}
                        strokeDasharray="4 4"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              {/* Cost by generation */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <DollarSign className="h-4 w-4 text-emerald-500" />
                    Cost by generation (USD)
                  </CardTitle>
                  <CardDescription>
                    Best per-request cost and cumulative optimisation cost
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedGens}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="generation" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="best_mean_cost_usd"
                        name="Best cost / req ($)"
                        stroke="#10b981"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="cumulative_cost_usd"
                        name="Cumulative spend ($)"
                        stroke="#f59e0b"
                        strokeWidth={1.5}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              {/* Quality by generation */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <ShieldCheck className="h-4 w-4 text-emerald-600" />
                    Quality by generation
                  </CardTitle>
                  <CardDescription>
                    Best candidate evaluation quality score (0 to 1)
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedGens}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="generation" />
                      <YAxis domain={[0, 1]} />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="best_quality"
                        name="Best quality"
                        stroke="#059669"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              {/* Candidate performance comparison */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">
                    Candidate performance comparison
                  </CardTitle>
                  <CardDescription>
                    Evaluated candidates plotted by mean tokens vs quality (%)
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  {candidateScatterData.length === 0 ? (
                    <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
                      No evaluated candidates available for scatter comparison.
                    </div>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <ScatterChart>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                        <XAxis
                          type="number"
                          dataKey="tokens"
                          name="Mean tokens"
                        />
                        <YAxis
                          type="number"
                          dataKey="qualityPct"
                          name="Quality"
                          unit="%"
                        />
                        <ZAxis
                          type="number"
                          dataKey="fitness"
                          range={[40, 180]}
                          name="Fitness"
                        />
                        <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                        <Legend />
                        <Scatter
                          name="Feasible candidates"
                          data={candidateScatterData.filter((c) => c.feasible)}
                          fill="#10b981"
                        />
                        <Scatter
                          name="Infeasible candidates"
                          data={candidateScatterData.filter((c) => !c.feasible)}
                          fill="#f43f5e"
                        />
                      </ScatterChart>
                    </ResponsiveContainer>
                  )}
                </CardContent>
              </Card>

              {/* Baseline vs Optimised */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Clock className="h-4 w-4 text-primary" />
                    Baseline vs optimised performance
                  </CardTitle>
                  <CardDescription>
                    {selectedMetrics?.comparison?.holdout
                      ? "Holdout validation split comparison"
                      : "Development split comparison"}
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-64">
                  {baselineVsOptimisedData.length === 0 ? (
                    <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
                      Baseline vs optimised comparison is not available yet.
                    </div>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={baselineVsOptimisedData}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                        <XAxis dataKey="metric" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Baseline" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="Optimised" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  )}
                </CardContent>
              </Card>
            </div>
          )}

          {/* Recent experiments table */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Recent experiments</CardTitle>
                <CardDescription>
                  Click any experiment to monitor progress or inspect results.
                </CardDescription>
              </div>
              <Link href="/experiments">
                <Button variant="ghost" size="sm">
                  View all
                  <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-xs text-muted-foreground">
                      <th className="pb-2 pr-4 font-medium">Name</th>
                      <th className="pb-2 pr-4 font-medium">Engine</th>
                      <th className="pb-2 pr-4 font-medium">Provider / Model</th>
                      <th className="pb-2 pr-4 font-medium">Status</th>
                      <th className="pb-2 pr-4 font-medium text-right">
                        Token reduction
                      </th>
                      <th className="pb-2 pr-4 font-medium text-right">
                        Quality retention
                      </th>
                      <th className="pb-2 font-medium text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {experiments.slice(0, 6).map((exp) => (
                      <tr key={exp.id} className="hover:bg-muted/40">
                        <td className="py-3 pr-4 font-medium">
                          <Link
                            href={`/experiments/${exp.id}`}
                            className="hover:text-primary hover:underline"
                          >
                            {exp.name}
                          </Link>
                        </td>
                        <td className="py-3 pr-4 capitalize">{exp.engine}</td>
                        <td className="py-3 pr-4 text-muted-foreground">
                          {exp.provider} / {exp.model}
                        </td>
                        <td className="py-3 pr-4">
                          <StatusBadge status={exp.status} />
                        </td>
                        <td className="py-3 pr-4 text-right tabular-nums">
                          {formatPct(exp.token_reduction_pct)}
                        </td>
                        <td className="py-3 pr-4 text-right tabular-nums">
                          {formatRatioPct(exp.quality_retention)}
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-2">
                            <Link
                              href={`/experiments/${exp.id}`}
                              className="text-xs font-medium text-primary hover:underline"
                            >
                              Live
                            </Link>
                            <Link
                              href={`/experiments/${exp.id}/results`}
                              className="text-xs font-medium text-muted-foreground hover:text-foreground hover:underline"
                            >
                              Results
                            </Link>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
