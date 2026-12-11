"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, Calculator, RefreshCw } from "lucide-react";
import { getExperiments } from "@/lib/api";
import type { ExperimentSummary } from "@/lib/types";
import { formatDateTime, formatPct, formatRatioPct } from "@/lib/utils";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { StatusBadge } from "@/components/ui/status-badge";

export default function ResultsIndexPage() {
  const [items, setItems] = React.useState<ExperimentSummary[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getExperiments({ limit: 100 });
      setItems(res.items ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load experiment results."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Results</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Inspect side-by-side diffs, holdout validation, expenditure, and
            exports for any experiment.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => void load()}
            disabled={loading}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Link href="/savings">
            <Button size="sm" variant="secondary">
              <Calculator className="h-3.5 w-3.5" />
              Savings Calculator
            </Button>
          </Link>
        </div>
      </div>

      {error && <Alert variant="warning">{error}</Alert>}

      {!loading && items.length === 0 ? (
        <EmptyState
          icon={<BarChart3 className="h-6 w-6" />}
          title="No experiment results yet"
          description="Run an optimisation experiment to view side-by-side configuration diffs, quality checks, and downloadable reports."
          action={
            <Link href="/experiments/new">
              <Button>Create New Experiment</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((exp) => (
            <Card key={exp.id} className="flex flex-col justify-between">
              <CardHeader>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">{exp.name}</CardTitle>
                    <CardDescription className="mt-0.5">
                      <span className="capitalize">{exp.engine}</span> ·{" "}
                      {exp.provider} / {exp.model} ·{" "}
                      {formatDateTime(exp.updated_at)}
                    </CardDescription>
                  </div>
                  <StatusBadge status={exp.status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3 rounded-md bg-muted/40 p-3 text-sm">
                  <div>
                    <p className="text-xs text-muted-foreground">
                      Token reduction
                    </p>
                    <p className="mt-0.5 font-semibold tabular-nums">
                      {formatPct(exp.token_reduction_pct)}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">
                      Quality retention
                    </p>
                    <p className="mt-0.5 font-semibold tabular-nums">
                      {formatRatioPct(exp.quality_retention)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <Link
                    href={`/savings?experimentId=${encodeURIComponent(exp.id)}`}
                    className="text-xs font-medium text-muted-foreground hover:text-foreground hover:underline"
                  >
                    Estimate savings
                  </Link>
                  <Link href={`/experiments/${exp.id}/results`}>
                    <Button variant="outline" size="sm">
                      Open Results
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
