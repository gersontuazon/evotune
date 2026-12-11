"use client";

import * as React from "react";
import { Cpu, RefreshCw } from "lucide-react";
import { getProviders } from "@/lib/api";
import type { ProviderInfo } from "@/lib/types";
import { formatInteger, formatUsd } from "@/lib/utils";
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

export default function ModelsPage() {
  const [providers, setProviders] = React.useState<ProviderInfo[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getProviders();
      setProviders(res.providers ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load model providers."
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
          <h1 className="text-2xl font-bold tracking-tight">Models</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Configured local and remote model providers reported by{" "}
            <code>/v1/providers</code>. API keys are managed only via backend
            environment variables.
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

      {error && <Alert variant="warning">{error}</Alert>}

      {!loading && providers.length === 0 ? (
        <EmptyState
          icon={<Cpu className="h-6 w-6" />}
          title="No providers reported"
          description="Connect to the EvoTune REST API to view available local and remote providers."
        />
      ) : (
        <div className="space-y-4">
          {providers.map((p) => (
            <Card key={p.name}>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="capitalize">{p.name}</CardTitle>
                    <CardDescription>
                      {p.models?.length ?? 0} model(s) listed
                    </CardDescription>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant={p.available ? "success" : "destructive"}>
                      {p.available ? "Available" : "Unavailable"}
                    </Badge>
                    <Badge variant="outline">
                      {p.local ? "Local" : "Remote"}
                    </Badge>
                    <Badge variant={p.is_paid ? "warning" : "info"}>
                      {p.is_paid ? "Paid API" : "Free / No keys"}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {p.models && p.models.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b text-left text-xs text-muted-foreground">
                          <th className="pb-2 pr-4 font-medium">Model ID</th>
                          <th className="pb-2 pr-4 font-medium text-right">
                            Context length
                          </th>
                          <th className="pb-2 pr-4 font-medium text-right">
                            Input / 1k
                          </th>
                          <th className="pb-2 pr-4 font-medium text-right">
                            Output / 1k
                          </th>
                          <th className="pb-2 pr-4 font-medium">Price source</th>
                          <th className="pb-2 font-medium">Quantizations</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y tabular-nums">
                        {p.models.map((m) => (
                          <tr key={m.id}>
                            <td className="py-2 pr-4 font-mono text-xs font-medium">
                              {m.id}
                            </td>
                            <td className="py-2 pr-4 text-right">
                              {m.context_length
                                ? formatInteger(m.context_length)
                                : "—"}
                            </td>
                            <td className="py-2 pr-4 text-right">
                              {m.input_price_per_1k !== undefined &&
                              m.input_price_per_1k !== null
                                ? formatUsd(m.input_price_per_1k)
                                : "—"}
                            </td>
                            <td className="py-2 pr-4 text-right">
                              {m.output_price_per_1k !== undefined &&
                              m.output_price_per_1k !== null
                                ? formatUsd(m.output_price_per_1k)
                                : "—"}
                            </td>
                            <td className="py-2 pr-4 text-xs text-muted-foreground">
                              {m.price_source ?? "—"}
                            </td>
                            <td className="py-2 text-xs text-muted-foreground">
                              {m.quantizations?.length
                                ? m.quantizations.join(", ")
                                : "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No models reported for this provider.
                  </p>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
