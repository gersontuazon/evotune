"use client";

import * as React from "react";
import Link from "next/link";
import { FlaskConical, PlusCircle, RefreshCw, Search } from "lucide-react";
import { getExperiments } from "@/lib/api";
import type { ExperimentSummary } from "@/lib/types";
import {
  formatDateTime,
  formatNumber,
  formatPct,
  formatRatioPct,
  shortId,
} from "@/lib/utils";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input, Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/ui/status-badge";

export default function ExperimentsPage() {
  const [items, setItems] = React.useState<ExperimentSummary[]>([]);
  const [total, setTotal] = React.useState(0);
  const [statusFilter, setStatusFilter] = React.useState("");
  const [engineFilter, setEngineFilter] = React.useState("");
  const [search, setSearch] = React.useState("");
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getExperiments({
        status: statusFilter || undefined,
        engine: engineFilter || undefined,
        limit: 100,
      });
      setItems(res.items ?? []);
      setTotal(res.total ?? 0);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load experiments."
      );
    } finally {
      setLoading(false);
    }
  }, [statusFilter, engineFilter]);

  React.useEffect(() => {
    void load();
  }, [load]);

  const filtered = React.useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (e) =>
        e.name.toLowerCase().includes(q) ||
        e.id.toLowerCase().includes(q) ||
        e.model.toLowerCase().includes(q) ||
        e.provider.toLowerCase().includes(q)
    );
  }, [items, search]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Experiments</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Track running and completed optimisation experiments ({total} total).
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
          <Link href="/experiments/new">
            <Button size="sm">
              <PlusCircle className="h-3.5 w-3.5" />
              New Experiment
            </Button>
          </Link>
        </div>
      </div>

      <Card>
        <CardHeader className="pb-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search by name, model, or ID…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8"
              />
            </div>
            <Select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              <option value="draft">Draft</option>
              <option value="queued">Queued</option>
              <option value="running">Running</option>
              <option value="stopping">Stopping</option>
              <option value="stopped">Stopped</option>
              <option value="completed">Completed</option>
              <option value="budget_exhausted">Budget limit reached</option>
              <option value="validation_failed">Validation failed</option>
              <option value="failed">Failed</option>
            </Select>
            <Select
              aria-label="Filter by engine"
              value={engineFilter}
              onChange={(e) => setEngineFilter(e.target.value)}
            >
              <option value="">All engines</option>
              <option value="prompt">Prompt</option>
              <option value="agent">Agent</option>
              <option value="model">Model</option>
              <option value="flow">Flow</option>
              <option value="swarm">Swarm (Experimental)</option>
            </Select>
          </div>
        </CardHeader>

        <CardContent>
          {error && (
            <Alert variant="warning" className="mb-4">
              {error}
            </Alert>
          )}

          {!loading && filtered.length === 0 ? (
            <EmptyState
              icon={<FlaskConical className="h-6 w-6" />}
              title="No matching experiments"
              description={
                items.length === 0
                  ? "You haven't created any experiments yet."
                  : "Try adjusting your search or filter criteria."
              }
              action={
                <Link href="/experiments/new">
                  <Button>
                    <PlusCircle className="h-4 w-4" />
                    New Experiment
                  </Button>
                </Link>
              }
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="pb-2 pr-4 font-medium">Experiment</th>
                    <th className="pb-2 pr-4 font-medium">Engine</th>
                    <th className="pb-2 pr-4 font-medium">Provider / Model</th>
                    <th className="pb-2 pr-4 font-medium">Status</th>
                    <th className="pb-2 pr-4 font-medium text-right">
                      Best fitness
                    </th>
                    <th className="pb-2 pr-4 font-medium text-right">
                      Token reduction
                    </th>
                    <th className="pb-2 pr-4 font-medium text-right">
                      Quality retention
                    </th>
                    <th className="pb-2 pr-4 font-medium">Created</th>
                    <th className="pb-2 font-medium text-right">View</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {filtered.map((exp) => (
                    <tr key={exp.id} className="hover:bg-muted/40">
                      <td className="py-3 pr-4">
                        <Link
                          href={`/experiments/${exp.id}`}
                          className="font-medium hover:text-primary hover:underline"
                        >
                          {exp.name}
                        </Link>
                        <div className="text-xs text-muted-foreground font-mono">
                          {shortId(exp.id)}
                        </div>
                      </td>
                      <td className="py-3 pr-4 capitalize">{exp.engine}</td>
                      <td className="py-3 pr-4 text-muted-foreground">
                        {exp.provider} / {exp.model}
                      </td>
                      <td className="py-3 pr-4">
                        <StatusBadge status={exp.status} />
                      </td>
                      <td className="py-3 pr-4 text-right tabular-nums">
                        {formatNumber(exp.best_fitness, 4)}
                      </td>
                      <td className="py-3 pr-4 text-right tabular-nums">
                        {formatPct(exp.token_reduction_pct)}
                      </td>
                      <td className="py-3 pr-4 text-right tabular-nums">
                        {formatRatioPct(exp.quality_retention)}
                      </td>
                      <td className="py-3 pr-4 text-xs text-muted-foreground whitespace-nowrap">
                        {formatDateTime(exp.created_at)}
                      </td>
                      <td className="py-3 text-right whitespace-nowrap">
                        <div className="inline-flex gap-2">
                          <Link href={`/experiments/${exp.id}`}>
                            <Button variant="outline" size="sm">
                              Live
                            </Button>
                          </Link>
                          <Link href={`/experiments/${exp.id}/results`}>
                            <Button variant="ghost" size="sm">
                              Results
                            </Button>
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
