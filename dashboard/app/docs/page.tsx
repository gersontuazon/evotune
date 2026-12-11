"use client";

import * as React from "react";
import { BookOpen, ExternalLink, FileText } from "lucide-react";
import { GLOSSARY } from "@/lib/defaults";
import { useApp } from "@/components/app-provider";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const REPO_DOCS = [
  {
    title: "Architecture & REST API Contract",
    path: "ARCHITECTURE.md",
    description:
      "Core interfaces, state machine transitions, REST API endpoints, and export schemas.",
  },
  {
    title: "Product Requirements (PRD)",
    path: "PRD.md",
    description:
      "Full specification covering evolutionary engines, fitness formulas, dashboard UX, and savings calculator.",
  },
  {
    title: "Documentation Directory",
    path: "docs/",
    description:
      "User guides, setup instructions, provider configuration, and operational notes.",
  },
  {
    title: "Customer Support Synthetic Example",
    path: "examples/customer_support/",
    description:
      "End-to-end synthetic baseline config and evaluation dataset ready to run with the mock provider.",
  },
  {
    title: "Dashboard E2E Test Selectors",
    path: "dashboard/TESTIDS.md",
    description:
      "Stable data-testid reference for the 9-step experiment wizard, live view, results, and savings calculator.",
  },
];

export default function DocumentationPage() {
  const { apiBase } = useApp();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Documentation</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Interactive REST API references, repository guides, and a plain-English
          glossary of EvoTune terms.
        </p>
      </div>

      {/* Live API Docs */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <BookOpen className="h-4 w-4 text-primary" />
            Interactive REST API Docs
          </CardTitle>
          <CardDescription>
            Served directly by your running EvoTune backend ({apiBase}).
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-3">
          <a
            href={`${apiBase}/docs`}
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between rounded-lg border p-3.5 text-sm font-medium transition-colors hover:bg-accent"
          >
            <span>Swagger UI (/docs)</span>
            <ExternalLink className="h-4 w-4 text-muted-foreground" />
          </a>
          <a
            href={`${apiBase}/redoc`}
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between rounded-lg border p-3.5 text-sm font-medium transition-colors hover:bg-accent"
          >
            <span>ReDoc (/redoc)</span>
            <ExternalLink className="h-4 w-4 text-muted-foreground" />
          </a>
          <a
            href={`${apiBase}/openapi.json`}
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between rounded-lg border p-3.5 text-sm font-medium transition-colors hover:bg-accent"
          >
            <span>OpenAPI JSON</span>
            <ExternalLink className="h-4 w-4 text-muted-foreground" />
          </a>
        </CardContent>
      </Card>

      {/* Repository docs */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FileText className="h-4 w-4 text-primary" />
            Repository documentation files
          </CardTitle>
          <CardDescription>
            Reference documents included in the EvoTune repository (
            <code>docs/</code> and project root).
          </CardDescription>
        </CardHeader>
        <CardContent className="divide-y">
          {REPO_DOCS.map((doc) => (
            <div
              key={doc.path}
              className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="text-sm font-medium">{doc.title}</p>
                <p className="text-xs text-muted-foreground">
                  {doc.description}
                </p>
              </div>
              <code className="self-start rounded bg-muted px-2 py-1 text-xs sm:self-center">
                {doc.path}
              </code>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Plain-language Glossary */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Plain-language glossary</CardTitle>
          <CardDescription>
            Key optimisation concepts explained without jargon.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2">
          {Object.entries(GLOSSARY).map(([term, def]) => (
            <div key={term} className="rounded-lg border bg-muted/20 p-3.5">
              <p className="text-sm font-semibold capitalize">
                {term.replace(/_/g, " ")}
              </p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                {def}
              </p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
