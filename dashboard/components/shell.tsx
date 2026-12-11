"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  BookOpen,
  Calculator,
  Cpu,
  Database,
  FlaskConical,
  LayoutDashboard,
  Menu,
  Moon,
  Plug,
  PlusCircle,
  RefreshCw,
  Settings,
  Sun,
  WifiOff,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useApp } from "./app-provider";
import { Button } from "./ui/button";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  matchExact?: boolean;
}

const MAIN_NAV: NavItem[] = [
  { label: "Overview", href: "/", icon: LayoutDashboard, matchExact: true },
  { label: "New Experiment", href: "/experiments/new", icon: PlusCircle },
  { label: "Experiments", href: "/experiments", icon: FlaskConical },
  { label: "Datasets", href: "/datasets", icon: Database },
  { label: "Models", href: "/models", icon: Cpu },
  { label: "Results", href: "/results", icon: BarChart3 },
  { label: "Integrations", href: "/integrations", icon: Plug },
  { label: "Settings", href: "/settings", icon: Settings },
  { label: "Documentation", href: "/docs", icon: BookOpen },
];

const TOOLS_NAV: NavItem[] = [
  { label: "Savings Calculator", href: "/savings", icon: Calculator },
];

function isNavActive(pathname: string, item: NavItem): boolean {
  if (item.matchExact) return pathname === item.href;
  if (item.href === "/experiments") {
    return (
      pathname === "/experiments" ||
      (pathname.startsWith("/experiments/") &&
        !pathname.startsWith("/experiments/new") &&
        !pathname.endsWith("/results"))
    );
  }
  if (item.href === "/results") {
    return pathname === "/results" || pathname.endsWith("/results");
  }
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const {
    resolvedTheme,
    toggleTheme,
    apiBase,
    apiStatus,
    apiVersion,
    checkHealth,
  } = useApp();
  const [mobileOpen, setMobileOpen] = React.useState(false);

  React.useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  const navContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center gap-2.5 border-b px-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold text-sm shadow-sm">
          ET
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold tracking-tight">
            EvoTune
          </p>
          <p className="truncate text-[11px] text-muted-foreground">
            AI Efficiency Workbench
          </p>
        </div>
      </div>

      <nav
        aria-label="Main navigation"
        className="flex-1 space-y-6 overflow-y-auto px-3 py-4"
      >
        <div className="space-y-1">
          {MAIN_NAV.map((item) => {
            const Icon = item.icon;
            const active = isNavActive(pathname, item);
            return (
              <Link
                key={item.href}
                href={item.href}
                data-testid={`nav-${item.label.toLowerCase().replace(/\s+/g, "-")}`}
                className={cn(
                  "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-accent hover:text-foreground"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </div>

        <div>
          <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Analysis
          </p>
          <div className="space-y-1">
            {TOOLS_NAV.map((item) => {
              const Icon = item.icon;
              const active = isNavActive(pathname, item);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  data-testid="nav-savings-calculator"
                  className={cn(
                    "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                    active
                      ? "bg-primary/10 text-primary"
                      : "text-muted-foreground hover:bg-accent hover:text-foreground"
                  )}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>
      </nav>

      <div className="border-t p-3">
        <div className="flex items-center justify-between rounded-md bg-muted/60 px-2.5 py-2 text-xs">
          <span className="flex items-center gap-2 truncate">
            <span
              className={cn(
                "h-2 w-2 shrink-0 rounded-full",
                apiStatus === "online"
                  ? "bg-emerald-500"
                  : apiStatus === "checking"
                  ? "bg-amber-400 animate-pulse"
                  : "bg-red-500"
              )}
            />
            <span className="truncate text-muted-foreground">
              {apiStatus === "online"
                ? `API online${apiVersion ? ` v${apiVersion}` : ""}`
                : apiStatus === "checking"
                ? "Checking API…"
                : "API offline"}
            </span>
          </span>
          <button
            type="button"
            onClick={() => void checkHealth()}
            title="Refresh API status"
            className="rounded p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop sidebar */}
      <aside className="hidden w-60 shrink-0 border-r bg-card lg:block">
        <div className="sticky top-0 h-screen">{navContent}</div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/50"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 bg-card shadow-xl">
            <button
              type="button"
              aria-label="Close navigation"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-3 rounded-md p-1.5 text-muted-foreground hover:bg-accent"
            >
              <X className="h-4 w-4" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b bg-card/90 px-4 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              aria-label="Open navigation"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </Button>
            <span className="text-sm font-medium text-muted-foreground hidden sm:inline">
              EvoTune Dashboard
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href="/experiments/new"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground shadow-sm hover:bg-primary/90"
            >
              <PlusCircle className="h-3.5 w-3.5" />
              New Experiment
            </Link>
            <Button
              variant="outline"
              size="icon"
              data-testid="theme-toggle"
              aria-label={
                resolvedTheme === "dark"
                  ? "Switch to light mode"
                  : "Switch to dark mode"
              }
              title={
                resolvedTheme === "dark"
                  ? "Switch to light mode"
                  : "Switch to dark mode"
              }
              onClick={toggleTheme}
            >
              {resolvedTheme === "dark" ? (
                <Sun className="h-4 w-4" />
              ) : (
                <Moon className="h-4 w-4" />
              )}
            </Button>
          </div>
        </header>

        {apiStatus === "offline" && (
          <div
            data-testid="api-offline-banner"
            role="alert"
            className="border-b border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-950 dark:text-amber-200 lg:px-6"
          >
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <WifiOff className="h-4 w-4 shrink-0" />
                <div>
                  <span className="font-medium">
                    EvoTune API is not reachable
                  </span>{" "}
                  at{" "}
                  <code className="rounded bg-amber-500/20 px-1.5 py-0.5 text-xs">
                    {apiBase}
                  </code>
                  . Start the backend server or update the API address in{" "}
                  <Link href="/settings" className="underline font-medium">
                    Settings
                  </Link>
                  .
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => void checkHealth()}
              >
                <Activity className="h-3.5 w-3.5" />
                Retry connection
              </Button>
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
