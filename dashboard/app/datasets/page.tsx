"use client";

import * as React from "react";
import { Database, RefreshCw, Upload } from "lucide-react";
import { createDatasetJson, getDatasets, uploadDataset } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { formatDateTime, formatInteger } from "@/lib/utils";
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
import { Input, Label, Select, Textarea } from "@/components/ui/input";

const SAMPLE_JSON_RECORDS = JSON.stringify(
  [
    {
      id: "ex-1",
      input: "What is your return policy?",
      expected: "30-day return window",
    },
    {
      id: "ex-2",
      input: "Do you offer express shipping?",
      expected: "express shipping",
    },
  ],
  null,
  2
);

export default function DatasetsPage() {
  const [datasets, setDatasets] = React.useState<Dataset[]>([]);
  const [total, setTotal] = React.useState(0);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  // File upload state
  const [name, setName] = React.useState("");
  const [split, setSplit] = React.useState<"dev" | "holdout">("dev");
  const [file, setFile] = React.useState<File | null>(null);
  const [uploading, setUploading] = React.useState(false);
  const [uploadMsg, setUploadMsg] = React.useState<string | null>(null);
  const [uploadErr, setUploadErr] = React.useState<string | null>(null);

  // Inline JSON create state
  const [jsonName, setJsonName] = React.useState("");
  const [jsonText, setJsonText] = React.useState(SAMPLE_JSON_RECORDS);
  const [creatingJson, setCreatingJson] = React.useState(false);

  const load = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getDatasets({ limit: 100 });
      setDatasets(res.items ?? []);
      setTotal(res.total ?? 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load datasets.");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const handleFileUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setUploadErr("Choose a .jsonl, .json, or .yaml file to upload.");
      return;
    }
    setUploading(true);
    setUploadErr(null);
    setUploadMsg(null);
    try {
      const dsName = name.trim() || file.name.replace(/\.[^.]+$/, "");
      const created = await uploadDataset(file, dsName, split);
      setUploadMsg(
        `Uploaded "${created.name}" with ${created.record_count} records.`
      );
      setName("");
      setFile(null);
      await load();
    } catch (err) {
      setUploadErr(
        err instanceof Error ? err.message : "Failed to upload dataset."
      );
    } finally {
      setUploading(false);
    }
  };

  const handleCreateJson = async (e: React.FormEvent) => {
    e.preventDefault();
    setUploadErr(null);
    setUploadMsg(null);
    let records: unknown;
    try {
      records = JSON.parse(jsonText);
      if (!Array.isArray(records) || records.length === 0) {
        setUploadErr("JSON must be a non-empty array of record objects.");
        return;
      }
    } catch {
      setUploadErr("Invalid JSON format in records editor.");
      return;
    }

    setCreatingJson(true);
    try {
      const created = await createDatasetJson({
        name: jsonName.trim() || "Synthetic dataset",
        split: "dev",
        records: records as Array<{
          id?: string;
          input: string;
          expected?: unknown;
          metadata?: Record<string, unknown>;
        }>,
      });
      setUploadMsg(
        `Created "${created.name}" (${created.record_count} records).`
      );
      setJsonName("");
      await load();
    } catch (err) {
      setUploadErr(
        err instanceof Error ? err.message : "Failed to create dataset."
      );
    } finally {
      setCreatingJson(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Datasets</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage synthetic evaluation datasets ({total} stored).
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
      {uploadErr && <Alert variant="destructive">{uploadErr}</Alert>}
      {uploadMsg && <Alert variant="success">{uploadMsg}</Alert>}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upload dataset file</CardTitle>
            <CardDescription>
              Upload a synthetic <code>.jsonl</code>, <code>.json</code>, or{" "}
              <code>.yaml</code> dataset (up to 50 MB).
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleFileUpload(e)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="ds-name">Dataset name</Label>
                <Input
                  id="ds-name"
                  placeholder="e.g., Customer support synthetic dev"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="ds-split">Split</Label>
                  <Select
                    id="ds-split"
                    value={split}
                    onChange={(e) =>
                      setSplit(e.target.value as "dev" | "holdout")
                    }
                  >
                    <option value="dev">Development (dev)</option>
                    <option value="holdout">Holdout validation</option>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="ds-file">File</Label>
                  <Input
                    id="ds-file"
                    type="file"
                    accept=".jsonl,.json,.yaml,.yml"
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                  />
                </div>
              </div>
              <Button type="submit" disabled={uploading || !file}>
                <Upload className="h-4 w-4" />
                {uploading ? "Uploading…" : "Upload dataset"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Quick-create synthetic JSON dataset
            </CardTitle>
            <CardDescription>
              Paste an array of <code>{"{id, input, expected}"}</code> objects
              to create a dataset directly.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleCreateJson(e)} className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="json-ds-name">Dataset name</Label>
                <Input
                  id="json-ds-name"
                  placeholder="Synthetic QA sample"
                  value={jsonName}
                  onChange={(e) => setJsonName(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="json-ds-records">Records (JSON array)</Label>
                <Textarea
                  id="json-ds-records"
                  rows={5}
                  className="font-mono text-xs"
                  value={jsonText}
                  onChange={(e) => setJsonText(e.target.value)}
                />
              </div>
              <Button type="submit" variant="secondary" disabled={creatingJson}>
                {creatingJson ? "Creating…" : "Create from JSON"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Stored datasets</CardTitle>
        </CardHeader>
        <CardContent>
          {!loading && datasets.length === 0 ? (
            <EmptyState
              icon={<Database className="h-6 w-6" />}
              title="No datasets uploaded yet"
              description="Upload a synthetic JSONL/JSON/YAML file or create one from JSON above."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="pb-2 pr-4 font-medium">Name</th>
                    <th className="pb-2 pr-4 font-medium">Split</th>
                    <th className="pb-2 pr-4 font-medium text-right">Records</th>
                    <th className="pb-2 pr-4 font-medium">Checksum</th>
                    <th className="pb-2 font-medium">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {datasets.map((ds) => (
                    <tr key={ds.id} className="hover:bg-muted/40">
                      <td className="py-2.5 pr-4 font-medium">
                        {ds.name}
                        <div className="font-mono text-[11px] text-muted-foreground">
                          {ds.id}
                        </div>
                      </td>
                      <td className="py-2.5 pr-4">
                        <Badge variant="outline">{ds.split ?? "unspecified"}</Badge>
                      </td>
                      <td className="py-2.5 pr-4 text-right tabular-nums">
                        {formatInteger(ds.record_count)}
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-xs text-muted-foreground">
                        {ds.checksum ? `${ds.checksum.slice(0, 12)}…` : "—"}
                      </td>
                      <td className="py-2.5 text-xs text-muted-foreground">
                        {formatDateTime(ds.created_at)}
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
