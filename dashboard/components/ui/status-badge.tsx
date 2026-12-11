import * as React from "react";
import { Badge, type BadgeProps } from "./badge";

const STATUS_MAP: Record<
  string,
  { label: string; variant: BadgeProps["variant"] }
> = {
  draft: { label: "Draft", variant: "secondary" },
  queued: { label: "Queued", variant: "info" },
  running: { label: "Running", variant: "default" },
  stopping: { label: "Stopping", variant: "warning" },
  stopped: { label: "Stopped", variant: "secondary" },
  completed: { label: "Completed", variant: "success" },
  failed: { label: "Failed", variant: "destructive" },
  budget_exhausted: { label: "Budget limit reached", variant: "warning" },
  validation_failed: { label: "Validation failed", variant: "destructive" },
  evaluated: { label: "Evaluated", variant: "success" },
  rejected: { label: "Rejected", variant: "warning" },
  invalid: { label: "Invalid", variant: "destructive" },
  pending: { label: "Pending", variant: "secondary" },
  error: { label: "Error", variant: "destructive" },
};

export function StatusBadge({
  status,
  className,
}: {
  status: string;
  className?: string;
}) {
  const entry = STATUS_MAP[status] ?? {
    label: status.replace(/_/g, " "),
    variant: "secondary" as const,
  };
  return (
    <Badge variant={entry.variant} className={className}>
      {status === "running" && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />
      )}
      {entry.label}
    </Badge>
  );
}
