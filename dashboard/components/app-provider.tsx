"use client";

import * as React from "react";
import {
  DEFAULT_API_BASE,
  getApiBase,
  getHealth,
  setApiBase as persistApiBase,
} from "@/lib/api";

export type ThemePreference = "light" | "dark" | "system";
export type ApiStatus = "checking" | "online" | "offline";

interface AppContextValue {
  theme: ThemePreference;
  resolvedTheme: "light" | "dark";
  setTheme: (theme: ThemePreference) => void;
  toggleTheme: () => void;
  apiBase: string;
  updateApiBase: (url: string) => void;
  resetApiBase: () => void;
  apiStatus: ApiStatus;
  apiVersion: string | null;
  apiError: string | null;
  checkHealth: (overrideUrl?: string) => Promise<boolean>;
}

const AppContext = React.createContext<AppContextValue | null>(null);

const THEME_STORAGE_KEY = "evotune_theme";

function applyThemeClass(resolved: "light" | "dark") {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  if (resolved === "dark") {
    root.classList.add("dark");
  } else {
    root.classList.remove("dark");
  }
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = React.useState<ThemePreference>("system");
  const [resolvedTheme, setResolvedTheme] = React.useState<"light" | "dark">(
    "light"
  );
  const [apiBase, setApiBaseState] = React.useState<string>(DEFAULT_API_BASE);
  const [apiStatus, setApiStatus] = React.useState<ApiStatus>("checking");
  const [apiVersion, setApiVersion] = React.useState<string | null>(null);
  const [apiError, setApiError] = React.useState<string | null>(null);

  // Hydrate theme + API base from localStorage
  React.useEffect(() => {
    const storedTheme = window.localStorage.getItem(
      THEME_STORAGE_KEY
    ) as ThemePreference | null;
    const initialTheme: ThemePreference =
      storedTheme === "light" ||
      storedTheme === "dark" ||
      storedTheme === "system"
        ? storedTheme
        : "system";
    setThemeState(initialTheme);

    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const resolve = (pref: ThemePreference): "light" | "dark" =>
      pref === "system" ? (media.matches ? "dark" : "light") : pref;

    const r = resolve(initialTheme);
    setResolvedTheme(r);
    applyThemeClass(r);

    setApiBaseState(getApiBase());

    const onMediaChange = () => {
      const current =
        (window.localStorage.getItem(THEME_STORAGE_KEY) as ThemePreference) ||
        "system";
      if (current === "system") {
        const next = media.matches ? "dark" : "light";
        setResolvedTheme(next);
        applyThemeClass(next);
      }
    };
    media.addEventListener("change", onMediaChange);
    return () => media.removeEventListener("change", onMediaChange);
  }, []);

  const setTheme = React.useCallback((next: ThemePreference) => {
    setThemeState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(THEME_STORAGE_KEY, next);
      const prefersDark = window.matchMedia(
        "(prefers-color-scheme: dark)"
      ).matches;
      const resolved =
        next === "system" ? (prefersDark ? "dark" : "light") : next;
      setResolvedTheme(resolved);
      applyThemeClass(resolved);
    }
  }, []);

  const toggleTheme = React.useCallback(() => {
    setTheme(resolvedTheme === "dark" ? "light" : "dark");
  }, [resolvedTheme, setTheme]);

  const checkHealth = React.useCallback(
    async (overrideUrl?: string): Promise<boolean> => {
      const target = overrideUrl ?? getApiBase();
      setApiStatus("checking");
      try {
        const res = await getHealth(target);
        setApiStatus("online");
        setApiVersion(res.version ?? null);
        setApiError(null);
        return true;
      } catch (err) {
        setApiStatus("offline");
        setApiVersion(null);
        setApiError(
          err instanceof Error
            ? err.message
            : `Unable to reach EvoTune API at ${target}`
        );
        return false;
      }
    },
    []
  );

  React.useEffect(() => {
    void checkHealth(apiBase);
  }, [apiBase, checkHealth]);

  const updateApiBase = React.useCallback((url: string) => {
    const cleaned = url.trim().replace(/\/+$/, "") || DEFAULT_API_BASE;
    persistApiBase(cleaned);
    setApiBaseState(cleaned);
  }, []);

  const resetApiBase = React.useCallback(() => {
    persistApiBase(DEFAULT_API_BASE);
    setApiBaseState(DEFAULT_API_BASE);
  }, []);

  return (
    <AppContext.Provider
      value={{
        theme,
        resolvedTheme,
        setTheme,
        toggleTheme,
        apiBase,
        updateApiBase,
        resetApiBase,
        apiStatus,
        apiVersion,
        apiError,
        checkHealth,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = React.useContext(AppContext);
  if (!ctx) {
    throw new Error("useApp must be used inside AppProvider");
  }
  return ctx;
}
