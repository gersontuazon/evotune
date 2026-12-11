"use client";

import * as React from "react";
import { CheckCircle2, Moon, RotateCcw, Sun, Monitor, Wifi } from "lucide-react";
import { DEFAULT_API_BASE } from "@/lib/api";
import { type ThemePreference, useApp } from "@/components/app-provider";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { cn } from "@/lib/utils";

const THEME_OPTIONS: Array<{
  value: ThemePreference;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

export default function SettingsPage() {
  const {
    theme,
    setTheme,
    apiBase,
    updateApiBase,
    resetApiBase,
    apiStatus,
    apiVersion,
    checkHealth,
  } = useApp();

  const [urlInput, setUrlInput] = React.useState(apiBase);
  const [testing, setTesting] = React.useState(false);
  const [feedback, setFeedback] = React.useState<{
    variant: "success" | "destructive";
    text: string;
  } | null>(null);

  React.useEffect(() => {
    setUrlInput(apiBase);
  }, [apiBase]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    updateApiBase(urlInput);
    setTesting(true);
    const ok = await checkHealth(urlInput);
    setTesting(false);
    setFeedback(
      ok
        ? {
            variant: "success",
            text: `Saved and connected to EvoTune API at ${urlInput}.`,
          }
        : {
            variant: "destructive",
            text: `Saved ${urlInput}, but /health did not respond.`,
          }
    );
  };

  const handleTest = async () => {
    setFeedback(null);
    setTesting(true);
    const ok = await checkHealth(urlInput);
    setTesting(false);
    setFeedback(
      ok
        ? {
            variant: "success",
            text: `Connection succeeded at ${urlInput}.`,
          }
        : {
            variant: "destructive",
            text: `Could not reach ${urlInput}/health.`,
          }
    );
  };

  const handleReset = () => {
    resetApiBase();
    setUrlInput(DEFAULT_API_BASE);
    setFeedback(null);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Configure dashboard API connectivity and appearance.
        </p>
      </div>

      {/* API Configuration */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">REST API connection</CardTitle>
          <CardDescription>
            The dashboard communicates exclusively with the EvoTune REST API
            (never directly with the database). Default from{" "}
            <code>NEXT_PUBLIC_EVOTUNE_API</code>: <code>{DEFAULT_API_BASE}</code>
            .
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleSave(e)} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="settings-api-url">API base URL</Label>
              <Input
                id="settings-api-url"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="http://localhost:8000"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" disabled={testing}>
                <CheckCircle2 className="h-4 w-4" />
                Save API URL
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleTest()}
                disabled={testing}
              >
                <Wifi className="h-4 w-4" />
                {testing ? "Testing…" : "Test connection"}
              </Button>
              <Button type="button" variant="ghost" onClick={handleReset}>
                <RotateCcw className="h-4 w-4" />
                Reset to default
              </Button>
            </div>

            <p className="text-xs text-muted-foreground">
              Current status:{" "}
              <strong className="text-foreground capitalize">{apiStatus}</strong>
              {apiVersion ? ` (API v${apiVersion})` : ""}
            </p>

            {feedback && (
              <Alert variant={feedback.variant}>{feedback.text}</Alert>
            )}
          </form>
        </CardContent>
      </Card>

      {/* Theme */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Appearance</CardTitle>
          <CardDescription>
            Choose light mode, dark mode, or follow your operating system.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 sm:grid-cols-3">
            {THEME_OPTIONS.map((opt) => {
              const Icon = opt.icon;
              const active = theme === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setTheme(opt.value)}
                  className={cn(
                    "flex items-center justify-center gap-2 rounded-lg border p-3.5 text-sm font-medium transition-colors",
                    active
                      ? "border-primary bg-primary/10 text-primary"
                      : "hover:bg-accent"
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {opt.label}
                </button>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
