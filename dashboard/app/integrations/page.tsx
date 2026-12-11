"use client";

import * as React from "react";
import { Plug, RefreshCw, ShieldCheck } from "lucide-react";
import { getEngines } from "@/lib/api";
import type { EngineInfo } from "@/lib/types";
import { useApp } from "@/components/app-provider";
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

const ADAPTERS = [
  {
    key: "manaed",
    name: "ManaEd Adapter",
    summary:
      "Synthetic educational prompt and tutoring workflow optimisation adapter for offline benchmarking.",
  },
  {
    key: "manasim",
    name: "ManaSim Adapter",
    summary:
      "Synthetic simulation agent and scenario evaluation adapter for offline benchmarking.",
  },
];

export default function IntegrationsPage() {
  const { apiBase } = useApp();
  const [engines, setEngines] = React.useState<EngineInfo[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getEngines();
      setEngines(res.engines ?? []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not query /v1/engines from the API."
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
          <h1 className="text-2xl font-bold tracking-tight">Integrations</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Domain adapters, registered optimisation engines, and API
            connectivity.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void load()}
          disabled={loading}
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      <Alert variant="info">
        <div className="flex items-start gap-2">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            EvoTune operates strictly on synthetic data and never connects to
            ManaEd or ManaSim production systems.
          </span>
        </div>
      </Alert>

      {error && <Alert variant="warning">{error}</Alert>}

      {/* ManaEd & ManaSim adapters */}
      <div className="grid gap-4 md:grid-cols-2">
        {ADAPTERS.map((adapter) => {
          const matchedEngine = engines.find((e) =>
            e.name.toLowerCase().includes(adapter.key)
          );
          return (
            <Card key={adapter.key}>
              <CardHeader>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Plug className="h-4 w-4 text-primary" />
                    {adapter.name}
                  </CardTitle>
                  <Badge variant="warning">
                    Adapter (synthetic data only, not connected to production)
                  </Badge>
                </div>
                <CardDescription>{adapter.summary}</CardDescription>
              </CardHeader>
              <CardContent className="text-sm space-y-2">
                <div className="flex items-center justify-between border-t pt-3">
                  <span className="text-muted-foreground">
                    Status reported by <code>/v1/engines</code>
                  </span>
                  {matchedEngine ? (
                    <Badge variant="info">
                      Registered ({matchedEngine.name}
                      {matchedEngine.experimental ? " · Experimental" : ""})
                    </Badge>
                  ) : (
                    <Badge variant="secondary">
                      Standalone adapter (not registered as a core engine)
                    </Badge>
                  )}
                </div>
                {matchedEngine && (
                  <p className="text-xs text-muted-foreground">
                    {matchedEngine.description}
                  </p>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Registered Engines */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Engines reported by <code>/v1/engines</code>
          </CardTitle>
          <CardDescription>
            Live engine registry returned by {apiBase}/v1/engines.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {engines.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No engine list loaded yet. Ensure the EvoTune REST API is running.
            </p>
          ) : (
            <div className="divide-y">
              {engines.map((eng) => (
                <div
                  key={eng.name}
                  className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
                >
                  <div>
                    <p className="font-medium capitalize">{eng.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {eng.description}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {eng.priority && (
                      <Badge variant="outline">{eng.priority}</Badge>
                    )}
                    <Badge variant={eng.experimental ? "warning" : "success"}>
                      {eng.experimental ? "Experimental" : "Stable"}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
