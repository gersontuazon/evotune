"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  Calculator,
  CheckCircle2,
  Download,
  FileCode2,
  FileSpreadsheet,
  FileText,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  exportExperimentJson,
  exportExperimentText,
  getExperiment,
  getExperimentCandidates,
  getExperimentMetrics,
  getExperimentReportText,
} from "@/lib/api";
import { GLOSSARY } from "@/lib/defaults";
import type {
  CandidateRow,
  Cmp,
  Experiment,
  ExportPayload,
  Metrics,
} from "@/lib/types";
import {
  buildMetricsCsv,
  calculateSavings,
  cn,
  computeLineDiff,
  formatDuration,
  formatInteger,
  formatNumber,
  formatPct,
  formatRatioPct,
  formatUsd,
  triggerFileDownload,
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
import { StatusBadge } from "@/components/ui/status-badge";
import { InfoTooltip } from "@/components/ui/tooltip";

function formatConfigText(
  engine: string,
  cfg: Record<string, unknown> | null | undefined
): string {
  if (!cfg) return "";
  if (engine === "prompt" && typeof cfg.system_prompt === "string") {
    return cfg.system_prompt;
  }
  return JSON.stringify(cfg, null, 2);
}

function ComparisonTable({ title, cmp }: { title: string; cmp: Cmp | null }) {
  if (!cmp) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Not available for this experiment.
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-base">{title}</CardTitle>
          <div className="flex gap-1.5">
            {cmp.token_source && (
              <Badge variant="outline" className="text-[10px]">
                Tokens: {cmp.token_source}
              </Badge>
            )}
            {cmp.cost_source && (
              <Badge variant="outline" className="text-[10px]">
                Cost: {cmp.cost_source}
              </Badge>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs text-muted-foreground">
                <th className="pb-2 pr-4 font-medium">Metric</th>
                <th className="pb-2 pr-4 font-medium text-right">Baseline</th>
                <th className="pb-2 pr-4 font-medium text-right">Optimised</th>
                <th className="pb-2 font-medium text-right">Change</th>
              </tr>
            </thead>
            <tbody className="divide-y tabular-nums">
              <tr>
                <td className="py-2.5 pr-4">Quality score</td>
                <td className="py-2.5 pr-4 text-right">
                  {formatRatioPct(cmp.baseline_quality)}
                </td>
                <td className="py-2.5 pr-4 text-right">
                  {formatRatioPct(cmp.best_quality)}
                </td>
                <td className="py-2.5 text-right font-medium">
                  Retained {formatRatioPct(cmp.quality_retention)}
                </td>
              </tr>
              <tr>
                <td className="py-2.5 pr-4">Mean tokens / request</td>
                <td className="py-2.5 pr-4 text-right">
                  {formatNumber(cmp.baseline_mean_tokens, 2)}
                </td>
                <td className="py-2.5 pr-4 text-right">
                  {formatNumber(cmp.best_mean_tokens, 2)}
                </td>
                <td className="py-2.5 text-right font-medium text-emerald-700 dark:text-emerald-400">
                  {cmp.token_reduction_pct !== null
                    ? `-${formatPct(cmp.token_reduction_pct)}`
                    : "—"}
                </td>
              </tr>
              <tr>
                <td className="py-2.5 pr-4">Mean cost / request</td>
                <td className="py-2.5 pr-4 text-right">
                  {formatUsd(cmp.baseline_mean_cost_usd)}
                </td>
                <td className="py-2.5 pr-4 text-right">
                  {formatUsd(cmp.best_mean_cost_usd)}
                </td>
                <td className="py-2.5 text-right font-medium text-emerald-700 dark:text-emerald-400">
                  {cmp.cost_reduction_pct !== null
                    ? `-${formatPct(cmp.cost_reduction_pct)}`
                    : "—"}
                </td>
              </tr>
              <tr>
                <td className="py-2.5 pr-4">Mean latency</td>
                <td className="py-2.5 pr-4 text-right">
                  {formatDuration(cmp.baseline_mean_latency_s)}
                </td>
                <td className="py-2.5 pr-4 text-right">
                  {formatDuration(cmp.best_mean_latency_s)}
                </td>
                <td className="py-2.5 text-right text-muted-foreground">—</td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}

export default function ExperimentResultsPage() {
  const params = useParams();
  const id = typeof params?.id === "string" ? params.id : "";

  const [experiment, setExperiment] = React.useState<Experiment | null>(null);
  const [metrics, setMetrics] = React.useState<Metrics | null>(null);
  const [exportData, setExportData] = React.useState<ExportPayload | null>(null);
  const [candidates, setCandidates] = React.useState<CandidateRow[]>([]);
  const [diffMode, setDiffMode] = React.useState<"side-by-side" | "diff">(
    "side-by-side"
  );
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [exportError, setExportError] = React.useState<string | null>(null);
  const [exporting, setExporting] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!id) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [exp, met, expJson, cand] = await Promise.all([
          getExperiment(id),
          getExperimentMetrics(id).catch(() => null),
          exportExperimentJson(id).catch(() => null),
          getExperimentCandidates(id, { limit: 150, sort: "fitness" }).catch(
            () => ({ items: [], total: 0 })
          ),
        ]);
        if (cancelled) return;
        setExperiment(exp);
        setMetrics(met);
        setExportData(expJson);
        setCandidates(cand.items ?? []);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Failed to load experiment results."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [id]);

  const bestCandidate = React.useMemo(() => {
    const feasible = candidates.filter(
      (c) => c.feasible && c.status === "evaluated"
    );
    const pool = feasible.length > 0 ? feasible : candidates;
    if (pool.length === 0) return null;
    return [...pool].sort(
      (a, b) => (b.fitness ?? -Infinity) - (a.fitness ?? -Infinity)
    )[0];
  }, [candidates]);

  const originalConfig = experiment?.config?.baseline ?? null;
  const optimisedConfig =
    exportData?.configuration ?? bestCandidate?.config ?? null;

  const originalText = React.useMemo(
    () => formatConfigText(experiment?.engine ?? "prompt", originalConfig),
    [experiment?.engine, originalConfig]
  );
  const optimisedText = React.useMemo(
    () => formatConfigText(experiment?.engine ?? "prompt", optimisedConfig),
    [experiment?.engine, optimisedConfig]
  );
  const diffLines = React.useMemo(
    () => computeLineDiff(originalText, optimisedText),
    [originalText, optimisedText]
  );

  const comparison = metrics?.comparison ?? experiment?.comparison ?? null;
  const primaryCmp = comparison?.holdout ?? comparison?.dev ?? null;
  const expenditure = metrics?.expenditure ?? null;

  // Projected deployment savings using PRD §17 exact formulas (hypothetical 100k req/mo preview)
  const projectedSavings = React.useMemo(() => {
    if (
      !primaryCmp ||
      primaryCmp.baseline_mean_cost_usd === null ||
      primaryCmp.best_mean_cost_usd === null
    ) {
      return null;
    }
    return calculateSavings({
      monthlyRequests: 100_000,
      baselineCostPerRequest: primaryCmp.baseline_mean_cost_usd,
      optimisedCostPerRequest: primaryCmp.best_mean_cost_usd,
      optimisationExpenditure: expenditure?.total?.cost_usd ?? 0,
      monthlyMaintenance: 0,
      deploymentMonths: 12,
    });
  }, [primaryCmp, expenditure]);

  const limitations = React.useMemo(() => {
    const list: string[] = [];
    if (experiment?.notes) list.push(...experiment.notes);
    if (metrics?.fitness_notes) list.push(...metrics.fitness_notes);
    if (experiment?.provider === "mock") {
      list.push(
        "Mock provider results are synthetic and intended for offline verification; token counts use whitespace estimation."
      );
    }
    if (primaryCmp?.token_source === "estimated") {
      list.push(
        "Token counts are labelled 'estimated' rather than provider-reported or directly measured."
      );
    }
    if (experiment?.engine === "swarm") {
      list.push("EvoSwarm is an experimental engine.");
    }
    if (experiment?.engine === "model") {
      list.push(
        "EvoModel optimises inference configuration only and does not modify model weights."
      );
    }
    if (!comparison?.holdout) {
      list.push(
        "No holdout validation split was evaluated; reported improvements are measured on the development split only."
      );
    }
    return Array.from(new Set(list));
  }, [experiment, metrics, primaryCmp, comparison]);

  const handleExport = async (kind: "json" | "yaml" | "csv" | "md") => {
    if (!id) return;
    setExportError(null);
    setExporting(kind);
    try {
      const prefix = (experiment?.name || id)
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .slice(0, 40);
      if (kind === "json") {
        const text = await exportExperimentText(id, "json");
        triggerFileDownload(text, `${prefix}-export.json`, "application/json");
      } else if (kind === "yaml") {
        const text = await exportExperimentText(id, "yaml");
        triggerFileDownload(text, `${prefix}-export.yaml`, "text/yaml");
      } else if (kind === "md") {
        const text = await getExperimentReportText(id, "md");
        triggerFileDownload(text, `${prefix}-report.md`, "text/markdown");
      } else if (kind === "csv") {
        const csv = buildMetricsCsv(metrics?.generations ?? []);
        triggerFileDownload(csv, `${prefix}-metrics.csv`, "text/csv");
      }
    } catch (err) {
      setExportError(
        err instanceof Error ? err.message : `Failed to export ${kind}.`
      );
    } finally {
      setExporting(null);
    }
  };

  const qMin = metrics?.fitness_params?.q_min ?? null;
  const bestQuality = primaryCmp?.best_quality ?? bestCandidate?.quality ?? null;
  const qualityPassed =
    qMin !== null && bestQuality !== null ? bestQuality >= qMin : null;
  const feasibleCount = candidates.filter((c) => c.feasible).length;
  const rejectedCount = candidates.filter(
    (c) => c.status === "rejected" || c.status === "invalid"
  ).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">
              Results: {experiment?.name ?? "Experiment"}
            </h1>
            {experiment && <StatusBadge status={experiment.status} />}
          </div>
          {experiment && (
            <p className="mt-1 text-sm text-muted-foreground">
              Engine: <span className="capitalize">{experiment.engine}</span> ·
              Provider: {experiment.provider} / {experiment.model}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link href={`/experiments/${id}`}>
            <Button variant="outline" size="sm">
              <Activity className="h-3.5 w-3.5" />
              Live View
            </Button>
          </Link>
          <Link href={`/savings?experimentId=${encodeURIComponent(id)}`}>
            <Button variant="secondary" size="sm">
              <Calculator className="h-3.5 w-3.5" />
              Savings Calculator
            </Button>
          </Link>
        </div>
      </div>

      {/* Export bar */}
      <Card>
        <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
          <div className="flex items-center gap-2 text-sm font-medium">
            <Download className="h-4 w-4 text-primary" />
            Export optimised configuration &amp; report
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              data-testid="export-json-btn"
              onClick={() => void handleExport("json")}
              disabled={exporting !== null}
            >
              <FileCode2 className="h-3.5 w-3.5" />
              {exporting === "json" ? "Exporting…" : "JSON"}
            </Button>
            <Button
              variant="outline"
              size="sm"
              data-testid="export-yaml-btn"
              onClick={() => void handleExport("yaml")}
              disabled={exporting !== null}
            >
              <FileCode2 className="h-3.5 w-3.5" />
              {exporting === "yaml" ? "Exporting…" : "YAML"}
            </Button>
            <Button
              variant="outline"
              size="sm"
              data-testid="export-csv-btn"
              onClick={() => void handleExport("csv")}
              disabled={exporting !== null}
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              CSV metrics
            </Button>
            <Button
              variant="outline"
              size="sm"
              data-testid="export-md-btn"
              onClick={() => void handleExport("md")}
              disabled={exporting !== null}
            >
              <FileText className="h-3.5 w-3.5" />
              {exporting === "md" ? "Exporting…" : "Markdown report"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {error && <Alert variant="destructive">{error}</Alert>}
      {exportError && <Alert variant="warning">{exportError}</Alert>}
      {loading && (
        <p className="text-sm text-muted-foreground">Loading results…</p>
      )}

      {/* Original vs Optimised side-by-side + Line Diff */}
      <Card data-testid="results-config-diff">
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-base">
              Original vs Optimised configuration
            </CardTitle>
            <CardDescription>
              Compare your baseline against the best feasible configuration
              produced by EvoTune.
            </CardDescription>
          </div>
          <div className="inline-flex rounded-md border bg-muted/40 p-0.5">
            <button
              type="button"
              onClick={() => setDiffMode("side-by-side")}
              className={cn(
                "rounded px-3 py-1 text-xs font-medium transition-colors",
                diffMode === "side-by-side"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Side-by-side
            </button>
            <button
              type="button"
              onClick={() => setDiffMode("diff")}
              className={cn(
                "rounded px-3 py-1 text-xs font-medium transition-colors",
                diffMode === "diff"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Line diff
            </button>
          </div>
        </CardHeader>
        <CardContent>
          {comparison?.best_is_baseline && (
            <Alert variant="info" className="mb-4">
              The baseline configuration remained the best feasible candidate;
              no variant improved efficiency while meeting all quality
              constraints.
            </Alert>
          )}

          {diffMode === "side-by-side" ? (
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Original (Baseline)
                </p>
                <pre className="max-h-96 overflow-auto rounded-md border bg-muted/30 p-3.5 font-mono text-xs whitespace-pre-wrap">
                  {originalText || "No baseline configuration available."}
                </pre>
              </div>
              <div className="space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                  Optimised (Best Candidate)
                </p>
                <pre className="max-h-96 overflow-auto rounded-md border border-emerald-500/30 bg-emerald-500/5 p-3.5 font-mono text-xs whitespace-pre-wrap">
                  {optimisedText || "No optimised configuration available yet."}
                </pre>
              </div>
            </div>
          ) : (
            <div className="max-h-96 overflow-auto rounded-md border font-mono text-xs">
              {diffLines.map((line, idx) => (
                <div
                  key={idx}
                  className={cn(
                    "flex gap-3 px-3 py-0.5 whitespace-pre-wrap",
                    line.type === "added" &&
                      "bg-emerald-500/15 text-emerald-900 dark:text-emerald-200",
                    line.type === "removed" &&
                      "bg-red-500/15 text-red-900 dark:text-red-200"
                  )}
                >
                  <span className="w-8 shrink-0 select-none text-right text-muted-foreground">
                    {line.leftLine ?? ""}
                  </span>
                  <span className="w-8 shrink-0 select-none text-right text-muted-foreground">
                    {line.rightLine ?? ""}
                  </span>
                  <span className="w-4 shrink-0 select-none font-bold">
                    {line.type === "added"
                      ? "+"
                      : line.type === "removed"
                      ? "-"
                      : " "}
                  </span>
                  <span className="flex-1 break-words">{line.text}</span>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Dev & Holdout performance */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ComparisonTable
          title="Development split performance"
          cmp={comparison?.dev ?? null}
        />
        <ComparisonTable
          title="Holdout validation performance"
          cmp={comparison?.holdout ?? null}
        />
      </div>

      {/* Quality & Safety Constraint Results + Projected Savings */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              {qualityPassed === false ? (
                <ShieldAlert className="h-4 w-4 text-red-500" />
              ) : (
                <ShieldCheck className="h-4 w-4 text-emerald-600" />
              )}
              Quality &amp; safety constraint results
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">
                Minimum quality threshold (Qmin)
              </span>
              <span className="font-medium tabular-nums">
                {formatRatioPct(qMin)}
              </span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">
                Best candidate quality
              </span>
              <span className="flex items-center gap-2 font-medium tabular-nums">
                {formatRatioPct(bestQuality)}
                {qualityPassed !== null && (
                  <Badge variant={qualityPassed ? "success" : "destructive"}>
                    {qualityPassed ? "Passed" : "Below floor"}
                  </Badge>
                )}
              </span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">
                Feasible vs rejected/invalid candidates
              </span>
              <span className="font-medium tabular-nums">
                {feasibleCount} feasible · {rejectedCount} rejected/invalid
              </span>
            </div>
            <div>
              <span className="text-muted-foreground">
                Mandatory lines enforced:
              </span>{" "}
              <span className="font-medium">
                {experiment?.config?.constraints?.must_keep?.length
                  ? `${experiment.config.constraints.must_keep.length} rule(s)`
                  : "None specified"}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle className="text-base">
                Projected deployment savings
              </CardTitle>
              <Badge variant="warning">Hypothetical projection</Badge>
            </div>
            <CardDescription>
              Preview assuming 100,000 requests/month and $0 maintenance. Adjust
              assumptions in the Savings Calculator.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {projectedSavings ? (
              <div className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-md bg-muted/40 p-3">
                    <p className="text-xs text-muted-foreground">
                      Monthly net savings
                    </p>
                    <p className="mt-1 text-lg font-semibold tabular-nums">
                      {formatUsd(projectedSavings.monthlyNetSavings)}
                    </p>
                  </div>
                  <div className="rounded-md bg-muted/40 p-3">
                    <p className="text-xs text-muted-foreground">
                      First-year net savings
                    </p>
                    <p className="mt-1 text-lg font-semibold tabular-nums">
                      {formatUsd(projectedSavings.firstYearNetSavings)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center justify-between border-t pt-2.5">
                  <span className="flex items-center gap-1 text-muted-foreground">
                    Payback period
                    <InfoTooltip content={GLOSSARY.payback_period} />
                  </span>
                  <span className="font-semibold tabular-nums">
                    {projectedSavings.paybackLabel}
                  </span>
                </div>
                <Link href={`/savings?experimentId=${encodeURIComponent(id)}`}>
                  <Button variant="outline" size="sm" className="w-full">
                    <Calculator className="h-3.5 w-3.5" />
                    Customise volume &amp; maintenance in Savings Calculator
                  </Button>
                </Link>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                Per-request cost data is not available yet for this experiment.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Total Optimisation Expenditure */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-1.5 text-base">
            Total optimisation expenditure
            <InfoTooltip content={GLOSSARY.optimisation_expenditure} />
          </CardTitle>
          <CardDescription>
            Complete accounting of search spend, disclosed alongside any savings
            claim.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {expenditure ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="pb-2 pr-4 font-medium">Category</th>
                    <th className="pb-2 pr-4 font-medium text-right">Tokens</th>
                    <th className="pb-2 pr-4 font-medium text-right">
                      Model calls
                    </th>
                    <th className="pb-2 pr-4 font-medium text-right">
                      Cache hits
                    </th>
                    <th className="pb-2 font-medium text-right">Cost (USD)</th>
                  </tr>
                </thead>
                <tbody className="divide-y tabular-nums">
                  {Object.entries(expenditure.by_category).map(([cat, u]) => (
                    <tr key={cat}>
                      <td className="py-2 pr-4 capitalize">{cat}</td>
                      <td className="py-2 pr-4 text-right">
                        {formatInteger(u.tokens)}
                      </td>
                      <td className="py-2 pr-4 text-right">
                        {formatInteger(u.model_calls)}
                      </td>
                      <td className="py-2 pr-4 text-right">
                        {formatInteger(u.cache_hits)}
                      </td>
                      <td className="py-2 text-right">
                        {formatUsd(u.cost_usd)}
                      </td>
                    </tr>
                  ))}
                  <tr className="bg-muted/40 font-semibold">
                    <td className="py-2.5 pr-4">Total</td>
                    <td className="py-2.5 pr-4 text-right">
                      {formatInteger(expenditure.total.tokens)}
                    </td>
                    <td className="py-2.5 pr-4 text-right">
                      {formatInteger(expenditure.total.model_calls)}
                    </td>
                    <td className="py-2.5 pr-4 text-right">
                      {formatInteger(expenditure.total.cache_hits)}
                    </td>
                    <td className="py-2.5 text-right">
                      {formatUsd(expenditure.total.cost_usd)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              Expenditure breakdown is not available yet.
            </p>
          )}
        </CardContent>
      </Card>

      {/* Experiment Limitations */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <AlertTriangle className="h-4 w-4 text-amber-500" />
            Experiment limitations &amp; disclosures
          </CardTitle>
        </CardHeader>
        <CardContent>
          {limitations.length === 0 ? (
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              No additional limitations reported by the backend.
            </p>
          ) : (
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground">
              {limitations.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
