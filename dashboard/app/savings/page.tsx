"use client";

import * as React from "react";
import { useSearchParams } from "next/navigation";
import { Calculator, Info } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getExperimentMetrics, getExperiments } from "@/lib/api";
import { GLOSSARY } from "@/lib/defaults";
import type { ExperimentSummary } from "@/lib/types";
import { calculateSavings, formatUsd } from "@/lib/utils";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { InfoTooltip } from "@/components/ui/tooltip";

function SavingsCalculatorInner() {
  const searchParams = useSearchParams();
  const initialExpId = searchParams.get("experimentId") ?? "";

  const [experiments, setExperiments] = React.useState<ExperimentSummary[]>([]);
  const [selectedExpId, setSelectedExpId] = React.useState<string>(initialExpId);
  const [prefillNote, setPrefillNote] = React.useState<string | null>(null);
  const [prefillError, setPrefillError] = React.useState<string | null>(null);
  const [costsMeasured, setCostsMeasured] = React.useState<boolean>(false);
  const [costSource, setCostSource] = React.useState<string | null>(null);
  const costBadge = !costsMeasured ? "Hypothetical" : costSource === "estimated" ? "Estimated" : "Measured";

  // PRD §17 inputs
  const [monthlyRequests, setMonthlyRequests] = React.useState<number>(100000);
  const [baselineCost, setBaselineCost] = React.useState<number>(0.002);
  const [optimisedCost, setOptimisedCost] = React.useState<number>(0.0012);
  const [optimisationExpenditure, setOptimisationExpenditure] =
    React.useState<number>(25);
  const [monthlyMaintenance, setMonthlyMaintenance] = React.useState<number>(10);
  const [deploymentMonths, setDeploymentMonths] = React.useState<number>(12);

  React.useEffect(() => {
    let cancelled = false;
    async function loadExperiments() {
      try {
        const res = await getExperiments({ limit: 100 });
        if (!cancelled) setExperiments(res.items ?? []);
      } catch {
        // Offline calculator still works with manual inputs
      }
    }
    void loadExperiments();
    return () => {
      cancelled = true;
    };
  }, []);

  React.useEffect(() => {
    if (!selectedExpId) {
      setPrefillNote(null);
      setPrefillError(null);
      setCostsMeasured(false);
      return;
    }
    let cancelled = false;
    async function prefillFromExperiment() {
      setPrefillError(null);
      try {
        const met = await getExperimentMetrics(selectedExpId);
        if (cancelled) return;
        const cmp = met.comparison?.holdout ?? met.comparison?.dev ?? null;
        if (
          cmp &&
          cmp.baseline_mean_cost_usd !== null &&
          cmp.best_mean_cost_usd !== null
        ) {
          setBaselineCost(cmp.baseline_mean_cost_usd);
          setOptimisedCost(cmp.best_mean_cost_usd);
          setOptimisationExpenditure(met.expenditure?.total?.cost_usd ?? 0);
          setCostsMeasured(true);
          setCostSource(cmp.cost_source ?? null);
          const splitLabel = met.comparison?.holdout ? "holdout" : "dev";
          setPrefillNote(
            `Prefilled baseline cost, optimised cost, and one-time optimisation expenditure from ${splitLabel} split results (${cmp.cost_source ?? "unknown"} cost source; "estimated" means simulated or non-billed prices). Monthly volume, maintenance, and duration remain hypothetical.`
          );
        } else {
          setCostsMeasured(false);
          setPrefillNote(
            "Selected experiment does not have measured per-request cost comparison yet; adjust values manually."
          );
        }
      } catch (err) {
        if (!cancelled) {
          setPrefillError(
            err instanceof Error
              ? err.message
              : "Could not load metrics for the selected experiment."
          );
        }
      }
    }
    void prefillFromExperiment();
    return () => {
      cancelled = true;
    };
  }, [selectedExpId]);

  const result = React.useMemo(
    () =>
      calculateSavings({
        monthlyRequests: Math.max(0, monthlyRequests || 0),
        baselineCostPerRequest: Math.max(0, baselineCost || 0),
        optimisedCostPerRequest: Math.max(0, optimisedCost || 0),
        optimisationExpenditure: Math.max(0, optimisationExpenditure || 0),
        monthlyMaintenance: Math.max(0, monthlyMaintenance || 0),
        deploymentMonths: Math.max(1, Math.round(deploymentMonths || 1)),
      }),
    [
      monthlyRequests,
      baselineCost,
      optimisedCost,
      optimisationExpenditure,
      monthlyMaintenance,
      deploymentMonths,
    ]
  );

  const timelineData = React.useMemo(() => {
    const months = Math.max(1, Math.min(60, Math.round(deploymentMonths || 12)));
    const rows = [];
    for (let m = 0; m <= months; m++) {
      rows.push({
        month: m,
        cumulativeNet: Number(
          (m * result.monthlyNetSavings - (optimisationExpenditure || 0)).toFixed(2)
        ),
      });
    }
    return rows;
  }, [deploymentMonths, result.monthlyNetSavings, optimisationExpenditure]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">
              Business Savings Calculator
            </h1>
            <Badge variant="warning">Hypothetical projection</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Transparent cost-benefit analysis separating measured experiment
            costs from hypothetical deployment volume and duration assumptions.
          </p>
        </div>
      </div>

      <Alert variant="info">
        <div className="flex items-start gap-2">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            <strong>Hypothetical projection:</strong> All projected savings
            depend on your assumed monthly request volume, recurring
            maintenance, and deployment duration. When monthly net savings are
            zero or negative, payback is reported as{" "}
            <strong>No payback</strong> rather than a misleading number.
          </span>
        </div>
      </Alert>

      {/* Optional experiment prefill */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Prefill from an experiment (optional)
          </CardTitle>
          <CardDescription>
            Load measured per-request costs and one-time optimisation
            expenditure directly from a completed run.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <Select
            aria-label="Select experiment to prefill calculator"
            data-testid="savings-experiment-select"
            value={selectedExpId}
            onChange={(e) => setSelectedExpId(e.target.value)}
            className="max-w-lg"
          >
            <option value="">Manual hypothetical inputs (no experiment)</option>
            {experiments.map((exp) => (
              <option key={exp.id} value={exp.id}>
                {exp.name} ({exp.engine} · {exp.provider}/{exp.model} ·{" "}
                {exp.status})
              </option>
            ))}
          </Select>
          {prefillNote && (
            <p className="text-xs text-muted-foreground">{prefillNote}</p>
          )}
          {prefillError && <Alert variant="warning">{prefillError}</Alert>}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-5">
        {/* Inputs */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Calculator className="h-4 w-4 text-primary" />
              Calculator inputs
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="calc-req">Monthly request volume</Label>
                <Badge variant="outline" className="text-[10px]">
                  Hypothetical
                </Badge>
              </div>
              <Input
                id="calc-req"
                data-testid="savings-monthly-requests"
                type="number"
                min="0"
                step="1000"
                value={monthlyRequests}
                onChange={(e) => setMonthlyRequests(Number(e.target.value))}
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="calc-base-cost">
                  Baseline cost per request (USD)
                </Label>
                <Badge
                  variant={costsMeasured && costSource !== "estimated" ? "success" : "outline"}
                  className="text-[10px]"
                >
                  {costBadge}
                </Badge>
              </div>
              <Input
                id="calc-base-cost"
                data-testid="savings-baseline-cost"
                type="number"
                min="0"
                step="0.0001"
                value={baselineCost}
                onChange={(e) => {
                  setBaselineCost(Number(e.target.value));
                  setCostsMeasured(false);
                }}
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="calc-opt-cost">
                  Optimised cost per request (USD)
                </Label>
                <Badge
                  variant={costsMeasured && costSource !== "estimated" ? "success" : "outline"}
                  className="text-[10px]"
                >
                  {costBadge}
                </Badge>
              </div>
              <Input
                id="calc-opt-cost"
                data-testid="savings-optimised-cost"
                type="number"
                min="0"
                step="0.0001"
                value={optimisedCost}
                onChange={(e) => {
                  setOptimisedCost(Number(e.target.value));
                  setCostsMeasured(false);
                }}
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label
                  htmlFor="calc-opt-exp"
                  className="flex items-center gap-1"
                >
                  One-time optimisation expenditure (USD)
                  <InfoTooltip content={GLOSSARY.optimisation_expenditure} />
                </Label>
                <Badge
                  variant={costsMeasured && costSource !== "estimated" ? "success" : "outline"}
                  className="text-[10px]"
                >
                  {costBadge}
                </Badge>
              </div>
              <Input
                id="calc-opt-exp"
                data-testid="savings-opt-expenditure"
                type="number"
                min="0"
                step="1"
                value={optimisationExpenditure}
                onChange={(e) => {
                  setOptimisationExpenditure(Number(e.target.value));
                  setCostsMeasured(false);
                }}
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="calc-maint">
                  Recurring monthly maintenance (USD)
                </Label>
                <Badge variant="outline" className="text-[10px]">
                  Hypothetical
                </Badge>
              </div>
              <Input
                id="calc-maint"
                data-testid="savings-maintenance"
                type="number"
                min="0"
                step="1"
                value={monthlyMaintenance}
                onChange={(e) => setMonthlyMaintenance(Number(e.target.value))}
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="calc-months">
                  Expected deployment duration (months)
                </Label>
                <Badge variant="outline" className="text-[10px]">
                  Hypothetical
                </Badge>
              </div>
              <Input
                id="calc-months"
                data-testid="savings-duration"
                type="number"
                min="1"
                max="120"
                value={deploymentMonths}
                onChange={(e) => setDeploymentMonths(Number(e.target.value))}
              />
            </div>
          </CardContent>
        </Card>

        {/* Outputs & Chart */}
        <div className="space-y-6 lg:col-span-3">
          <div className="grid gap-4 sm:grid-cols-2">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">
                  Monthly gross savings
                </p>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums">
                  {formatUsd(result.monthlyGrossSavings, 2)}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  Requests × (Baseline − Optimised)
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">
                  Monthly net savings
                </p>
                <p
                  className={`mt-1.5 text-2xl font-semibold tabular-nums ${
                    result.monthlyNetSavings > 0
                      ? "text-emerald-700 dark:text-emerald-400"
                      : "text-red-600 dark:text-red-400"
                  }`}
                >
                  {formatUsd(result.monthlyNetSavings, 2)}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  Monthly gross − Monthly maintenance
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">
                  First-year net savings
                </p>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums">
                  {formatUsd(result.firstYearNetSavings, 2)}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  12 × Monthly net − Optimisation expenditure
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-4">
                <p className="flex items-center gap-1 text-xs text-muted-foreground">
                  Payback period
                  <InfoTooltip content={GLOSSARY.payback_period} />
                </p>
                <p
                  data-testid="savings-payback-value"
                  className="mt-1.5 text-2xl font-semibold tabular-nums"
                >
                  {result.paybackLabel}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {result.paybackReason ??
                    "Optimisation expenditure ÷ Monthly net savings"}
                </p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <div>
                  <CardTitle className="text-base">
                    Cumulative net savings ({deploymentMonths} months)
                  </CardTitle>
                  <CardDescription>
                    Net over deployment:{" "}
                    <strong className="text-foreground tabular-nums">
                      {formatUsd(result.deploymentNetSavings, 2)}
                    </strong>
                  </CardDescription>
                </div>
                <Badge variant="warning">Hypothetical projection</Badge>
              </div>
            </CardHeader>
            <CardContent className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timelineData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis
                    dataKey="month"
                    label={{
                      value: "Month",
                      position: "insideBottom",
                      offset: -2,
                    }}
                  />
                  <YAxis />
                  <Tooltip
                    formatter={(value: number) => [
                      formatUsd(value, 2),
                      "Cumulative net savings",
                    ]}
                  />
                  <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
                  <Area
                    type="monotone"
                    dataKey="cumulativeNet"
                    stroke="#3b82f6"
                    fill="#3b82f6"
                    fillOpacity={0.18}
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function SavingsCalculatorPage() {
  return (
    <React.Suspense
      fallback={
        <p className="text-sm text-muted-foreground">Loading calculator…</p>
      }
    >
      <SavingsCalculatorInner />
    </React.Suspense>
  );
}
