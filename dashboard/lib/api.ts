import type {
  Budget,
  CandidateRow,
  Dataset,
  DatasetListResponse,
  EngineInfo,
  EventRow,
  Experiment,
  ExperimentConfig,
  ExperimentSummary,
  ExportPayload,
  HealthResponse,
  Metrics,
  ProviderInfo,
} from "./types";

export const DEFAULT_API_BASE =
  process.env.NEXT_PUBLIC_EVOTUNE_API?.replace(/\/+$/, "") ||
  "http://localhost:8000";

const API_BASE_STORAGE_KEY = "evotune_api_base";

export function getApiBase(): string {
  if (typeof window !== "undefined") {
    const stored = window.localStorage.getItem(API_BASE_STORAGE_KEY);
    if (stored && stored.trim().length > 0) {
      return stored.trim().replace(/\/+$/, "");
    }
  }
  return DEFAULT_API_BASE;
}

export function setApiBase(url: string): void {
  if (typeof window !== "undefined") {
    const cleaned = url.trim().replace(/\/+$/, "");
    if (!cleaned || cleaned === DEFAULT_API_BASE) {
      window.localStorage.removeItem(API_BASE_STORAGE_KEY);
    } else {
      window.localStorage.setItem(API_BASE_STORAGE_KEY, cleaned);
    }
  }
}

export class ApiClientError extends Error {
  status: number;
  code: string;
  details: unknown;
  isNetworkError: boolean;

  constructor(
    message: string,
    opts: {
      status?: number;
      code?: string;
      details?: unknown;
      isNetworkError?: boolean;
    } = {}
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = opts.status ?? 0;
    this.code = opts.code ?? "unknown";
    this.details = opts.details ?? null;
    this.isNetworkError = opts.isNetworkError ?? false;
  }
}

async function parseErrorResponse(res: Response): Promise<ApiClientError> {
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    try {
      const text = await res.text();
      return new ApiClientError(text || `HTTP ${res.status}`, {
        status: res.status,
        code: "http_error",
      });
    } catch {
      return new ApiClientError(`HTTP ${res.status}`, {
        status: res.status,
        code: "http_error",
      });
    }
  }

  if (body && typeof body === "object") {
    const obj = body as Record<string, unknown>;
    if (obj.error && typeof obj.error === "object") {
      const err = obj.error as Record<string, unknown>;
      return new ApiClientError(
        String(err.message || `Request failed (${res.status})`),
        {
          status: res.status,
          code: String(err.code || "api_error"),
          details: err.details ?? null,
        }
      );
    }
    if (obj.detail) {
      const msg =
        typeof obj.detail === "string"
          ? obj.detail
          : JSON.stringify(obj.detail);
      return new ApiClientError(msg, {
        status: res.status,
        code: "validation_error",
        details: obj.detail,
      });
    }
  }

  return new ApiClientError(`Request failed with status ${res.status}`, {
    status: res.status,
    code: "http_error",
    details: body,
  });
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  baseOverride?: string
): Promise<T> {
  const base = (baseOverride ?? getApiBase()).replace(/\/+$/, "");
  const url = `${base}${path}`;
  let res: Response;
  try {
    res = await fetch(url, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init.body && !(init.body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
        ...(init.headers || {}),
      },
      cache: "no-store",
    });
  } catch (err) {
    throw new ApiClientError(
      `Cannot connect to EvoTune API at ${base}. Ensure the backend server is running.`,
      {
        status: 0,
        code: "network_error",
        details: err instanceof Error ? err.message : String(err),
        isNetworkError: true,
      }
    );
  }

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  return (await res.json()) as T;
}

async function requestText(
  path: string,
  init: RequestInit = {},
  baseOverride?: string
): Promise<string> {
  const base = (baseOverride ?? getApiBase()).replace(/\/+$/, "");
  const url = `${base}${path}`;
  let res: Response;
  try {
    res = await fetch(url, {
      ...init,
      cache: "no-store",
    });
  } catch (err) {
    throw new ApiClientError(
      `Cannot connect to EvoTune API at ${base}. Ensure the backend server is running.`,
      {
        status: 0,
        code: "network_error",
        details: err instanceof Error ? err.message : String(err),
        isNetworkError: true,
      }
    );
  }

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  return await res.text();
}

export async function getHealth(baseOverride?: string): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health", {}, baseOverride);
}

export async function getEngines(): Promise<{ engines: EngineInfo[] }> {
  return requestJson<{ engines: EngineInfo[] }>("/v1/engines");
}

export async function getProviders(): Promise<{ providers: ProviderInfo[] }> {
  return requestJson<{ providers: ProviderInfo[] }>("/v1/providers");
}

export async function getDatasets(params?: {
  limit?: number;
  offset?: number;
}): Promise<DatasetListResponse> {
  const qs = new URLSearchParams();
  if (params?.limit !== undefined) qs.set("limit", String(params.limit));
  if (params?.offset !== undefined) qs.set("offset", String(params.offset));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<DatasetListResponse>(`/v1/datasets${suffix}`);
}

export async function uploadDataset(
  file: File,
  name: string,
  split?: "dev" | "holdout"
): Promise<Dataset> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("name", name);
  if (split) {
    formData.append("split", split);
  }
  return requestJson<Dataset>("/v1/datasets", {
    method: "POST",
    body: formData,
  });
}

export async function createDatasetJson(payload: {
  name: string;
  split?: "dev" | "holdout" | null;
  records: Array<{
    id?: string;
    input: string;
    expected?: unknown;
    metadata?: Record<string, unknown>;
  }>;
}): Promise<Dataset> {
  return requestJson<Dataset>("/v1/datasets", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getExperiments(params?: {
  status?: string;
  engine?: string;
  limit?: number;
  offset?: number;
}): Promise<{ items: ExperimentSummary[]; total: number }> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.engine) qs.set("engine", params.engine);
  if (params?.limit !== undefined) qs.set("limit", String(params.limit));
  if (params?.offset !== undefined) qs.set("offset", String(params.offset));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<{ items: ExperimentSummary[]; total: number }>(
    `/v1/experiments${suffix}`
  );
}

export async function getExperiment(id: string): Promise<Experiment> {
  return requestJson<Experiment>(`/v1/experiments/${encodeURIComponent(id)}`);
}

export async function createExperiment(
  config: ExperimentConfig
): Promise<Experiment> {
  return requestJson<Experiment>("/v1/experiments", {
    method: "POST",
    body: JSON.stringify(config),
  });
}

export async function startExperiment(id: string): Promise<Experiment> {
  return requestJson<Experiment>(
    `/v1/experiments/${encodeURIComponent(id)}/start`,
    { method: "POST" }
  );
}

export async function stopExperiment(id: string): Promise<Experiment> {
  return requestJson<Experiment>(
    `/v1/experiments/${encodeURIComponent(id)}/stop`,
    { method: "POST" }
  );
}

export async function resumeExperiment(
  id: string,
  budget?: Partial<Budget>
): Promise<Experiment> {
  return requestJson<Experiment>(
    `/v1/experiments/${encodeURIComponent(id)}/resume`,
    {
      method: "POST",
      body: budget ? JSON.stringify({ budget }) : undefined,
    }
  );
}

export async function getExperimentMetrics(id: string): Promise<Metrics> {
  return requestJson<Metrics>(
    `/v1/experiments/${encodeURIComponent(id)}/metrics`
  );
}

export async function getExperimentCandidates(
  id: string,
  params?: {
    generation?: number;
    status?: string;
    feasible?: boolean;
    limit?: number;
    offset?: number;
    sort?: string;
  }
): Promise<{ items: CandidateRow[]; total: number }> {
  const qs = new URLSearchParams();
  if (params?.generation !== undefined)
    qs.set("generation", String(params.generation));
  if (params?.status) qs.set("status", params.status);
  if (params?.feasible !== undefined)
    qs.set("feasible", String(params.feasible));
  if (params?.limit !== undefined) qs.set("limit", String(params.limit));
  if (params?.offset !== undefined) qs.set("offset", String(params.offset));
  if (params?.sort) qs.set("sort", params.sort);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<{ items: CandidateRow[]; total: number }>(
    `/v1/experiments/${encodeURIComponent(id)}/candidates${suffix}`
  );
}

export async function getExperimentEvents(
  id: string,
  params?: { after_seq?: number; limit?: number }
): Promise<{ items: EventRow[]; last_seq: number }> {
  const qs = new URLSearchParams();
  if (params?.after_seq !== undefined)
    qs.set("after_seq", String(params.after_seq));
  if (params?.limit !== undefined) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<{ items: EventRow[]; last_seq: number }>(
    `/v1/experiments/${encodeURIComponent(id)}/events${suffix}`
  );
}

export async function exportExperimentText(
  id: string,
  format: "json" | "yaml"
): Promise<string> {
  return requestText(
    `/v1/experiments/${encodeURIComponent(id)}/export?format=${format}`
  );
}

export async function exportExperimentJson(id: string): Promise<ExportPayload> {
  return requestJson<ExportPayload>(
    `/v1/experiments/${encodeURIComponent(id)}/export?format=json`
  );
}

export async function getExperimentReportText(
  id: string,
  format: "md" | "json"
): Promise<string> {
  return requestText(
    `/v1/experiments/${encodeURIComponent(id)}/report?format=${format}`
  );
}
