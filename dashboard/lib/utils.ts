import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { GenStats } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatNumber(
  value: number | null | undefined,
  decimals = 2
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: decimals,
    minimumFractionDigits: Number.isInteger(value) ? 0 : Math.min(decimals, 2),
  }).format(value);
}

export function formatInteger(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatUsd(
  value: number | null | undefined,
  decimals?: number
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  const abs = Math.abs(value);
  const d =
    decimals !== undefined
      ? decimals
      : abs === 0
      ? 2
      : abs < 0.01
      ? 6
      : abs < 1
      ? 4
      : 2;
  const sign = value < 0 ? "-" : "";
  return `${sign}$${abs.toLocaleString("en-US", {
    minimumFractionDigits: Math.min(d, 2),
    maximumFractionDigits: d,
  })}`;
}

export function formatPct(
  value: number | null | undefined,
  decimals = 1
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return `${value.toFixed(decimals)}%`;
}

export function formatRatioPct(
  value: number | null | undefined,
  decimals = 1
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(decimals)}%`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || Number.isNaN(seconds)) {
    return "—";
  }
  if (seconds < 1) {
    return `${(seconds * 1000).toFixed(0)} ms`;
  }
  if (seconds < 60) {
    return `${seconds.toFixed(1)} s`;
  }
  const mins = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  if (mins < 60) {
    return `${mins}m ${rem}s`;
  }
  const hrs = Math.floor(mins / 60);
  const remMins = mins % 60;
  return `${hrs}h ${remMins}m`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function shortId(id: string | null | undefined): string {
  if (!id) return "—";
  return id.length > 10 ? `${id.slice(0, 8)}…` : id;
}

export interface SavingsInput {
  monthlyRequests: number;
  baselineCostPerRequest: number;
  optimisedCostPerRequest: number;
  optimisationExpenditure: number;
  monthlyMaintenance: number;
  deploymentMonths: number;
}

export interface SavingsResult {
  monthlyGrossSavings: number;
  monthlyNetSavings: number;
  firstYearNetSavings: number;
  deploymentNetSavings: number;
  paybackMonths: number | null;
  paybackLabel: string;
  paybackReason: string | null;
}

/**
 * PRD §17 exact formulas:
 * Monthly gross savings = Monthly requests * (Baseline cost - Optimised cost)
 * Monthly net savings = Monthly gross savings - Monthly maintenance expenditure
 * First-year net savings = 12 * Monthly net savings - Optimisation expenditure
 * Payback period = Optimisation expenditure / Monthly net savings
 * Zero or negative monthly net savings => "No payback" (never a misleading number).
 */
export function calculateSavings(input: SavingsInput): SavingsResult {
  const monthlyGrossSavings =
    input.monthlyRequests *
    (input.baselineCostPerRequest - input.optimisedCostPerRequest);
  const monthlyNetSavings = monthlyGrossSavings - input.monthlyMaintenance;
  const firstYearNetSavings =
    12 * monthlyNetSavings - input.optimisationExpenditure;
  const deploymentNetSavings =
    input.deploymentMonths * monthlyNetSavings - input.optimisationExpenditure;

  if (monthlyNetSavings <= 0) {
    return {
      monthlyGrossSavings,
      monthlyNetSavings,
      firstYearNetSavings,
      deploymentNetSavings,
      paybackMonths: null,
      paybackLabel: "No payback",
      paybackReason: "Monthly net savings are zero or negative.",
    };
  }

  if (input.optimisationExpenditure <= 0) {
    return {
      monthlyGrossSavings,
      monthlyNetSavings,
      firstYearNetSavings,
      deploymentNetSavings,
      paybackMonths: 0,
      paybackLabel: "Immediate (0 months)",
      paybackReason: "No one-time optimisation expenditure to recover.",
    };
  }

  const paybackMonths = input.optimisationExpenditure / monthlyNetSavings;
  return {
    monthlyGrossSavings,
    monthlyNetSavings,
    firstYearNetSavings,
    deploymentNetSavings,
    paybackMonths,
    paybackLabel: `${paybackMonths.toFixed(2)} months`,
    paybackReason: null,
  };
}

export interface DiffLine {
  type: "same" | "added" | "removed";
  leftLine?: number;
  rightLine?: number;
  text: string;
}

/**
 * Simple LCS line diff between original and optimised configuration text.
 */
export function computeLineDiff(original: string, optimised: string): DiffLine[] {
  const a = original.replace(/\r\n/g, "\n").split("\n");
  const b = optimised.replace(/\r\n/g, "\n").split("\n");
  const m = a.length;
  const n = b.length;

  // Guard against huge inputs by falling back to simple linear comparison if > 1500 lines
  if (m * n > 2_250_000) {
    const out: DiffLine[] = [];
    const maxLen = Math.max(m, n);
    for (let i = 0; i < maxLen; i++) {
      if (i < m && i < n && a[i] === b[i]) {
        out.push({ type: "same", leftLine: i + 1, rightLine: i + 1, text: a[i] });
      } else {
        if (i < m) out.push({ type: "removed", leftLine: i + 1, text: a[i] });
        if (i < n) out.push({ type: "added", rightLine: i + 1, text: b[i] });
      }
    }
    return out;
  }

  const dp: number[][] = Array.from({ length: m + 1 }, () =>
    new Array<number>(n + 1).fill(0)
  );
  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      if (a[i] === b[j]) {
        dp[i][j] = dp[i + 1][j + 1] + 1;
      } else {
        dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
  }

  const result: DiffLine[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (a[i] === b[j]) {
      result.push({ type: "same", leftLine: i + 1, rightLine: j + 1, text: a[i] });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      result.push({ type: "removed", leftLine: i + 1, text: a[i] });
      i++;
    } else {
      result.push({ type: "added", rightLine: j + 1, text: b[j] });
      j++;
    }
  }
  while (i < m) {
    result.push({ type: "removed", leftLine: i + 1, text: a[i] });
    i++;
  }
  while (j < n) {
    result.push({ type: "added", rightLine: j + 1, text: b[j] });
    j++;
  }
  return result;
}

const METRIC_CSV_FIELDS: (keyof GenStats)[] = [
  "generation",
  "population",
  "evaluated",
  "feasible",
  "rejected",
  "invalid",
  "dedup_hits",
  "cache_hits",
  "model_calls",
  "best_candidate_id",
  "best_fitness",
  "best_quality",
  "best_mean_tokens",
  "best_mean_cost_usd",
  "mean_fitness",
  "cumulative_tokens",
  "cumulative_cost_usd",
  "cumulative_model_calls",
];

function escapeCsvCell(val: unknown): string {
  if (val === null || val === undefined) return "";
  const str = String(val);
  if (str.includes(",") || str.includes('"') || str.includes("\n")) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function buildMetricsCsv(generations: GenStats[]): string {
  const header = METRIC_CSV_FIELDS.join(",");
  const rows = generations.map((g) =>
    METRIC_CSV_FIELDS.map((field) => escapeCsvCell(g[field])).join(",")
  );
  return [header, ...rows].join("\n") + "\n";
}

export function triggerFileDownload(
  content: string,
  filename: string,
  mimeType: string
) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
