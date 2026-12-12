import type {
  AppSettings,
  BenchmarkRun,
  CalibrationSet,
  CompilationInspection,
  CompilationRun,
  Dataset,
  DatasetCreate,
  DeploymentReadiness,
  Experiment,
  HardwareAudit,
  HardwareInfo,
  Health,
  Job,
  ModelArtifact,
  PackageVersions,
  QuantizationRun,
  ResultImportResponse,
  ReportSummary,
  SyncReport,
  SystemInfo,
  TrainingIndex,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${detail}`);
  }
  return (await response.json()) as T;
}

export const api = {
  health: () => request<Health>("/api/health"),
  systemInfo: () => request<SystemInfo>("/api/system/info"),

  hardware: () => request<HardwareInfo[]>("/api/hardware"),
  auditHardware: (name: string) =>
    request<HardwareAudit>(`/api/hardware/${name}/audit`, { method: "POST" }),

  datasets: () => request<Dataset[]>("/api/datasets"),
  createDataset: (payload: DatasetCreate) =>
    request<Dataset>("/api/datasets", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  models: () => request<ModelArtifact[]>("/api/models"),

  calibrationSets: () => request<CalibrationSet[]>("/api/calibration/sets"),
  quantizationRuns: () => request<QuantizationRun[]>("/api/quantization/runs"),
  compilationRuns: () => request<CompilationRun[]>("/api/compilation/runs"),
  compilationInspection: () =>
    request<CompilationInspection>("/api/compilation/inspection"),

  benchmarkRuns: (limit = 100) => request<BenchmarkRun[]>(`/api/benchmarks/runs?limit=${limit}`),
  experiments: () => request<Experiment[]>("/api/experiments"),
  training: () => request<TrainingIndex>("/api/training/runs"),
  trainingPlotUrl: (start: number, end: number) =>
    `/api/training/runs/plots/${encodeURIComponent(`${start}-${end}`)}`,
  deployment: () => request<DeploymentReadiness>("/api/deployment/readiness"),
  settings: () => request<AppSettings>("/api/settings"),
  versions: () => request<PackageVersions>("/api/settings/versions"),
  importResult: (payload: { bundle?: Record<string, unknown>; path?: string }) =>
    request<ResultImportResponse>("/api/results/import", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  syncWorkspace: () =>
    request<SyncReport>("/api/system/sync", { method: "POST" }),

  reportSummary: () => request<ReportSummary>("/api/reports/summary"),
  reportExportUrl: (format: string) =>
    `${API_BASE}/api/reports/export?format=${encodeURIComponent(format)}`,

  jobs: (limit = 25) => request<Job[]>(`/api/jobs?limit=${limit}`),
  job: (id: string) => request<Job>(`/api/jobs/${id}`),
  createDemoJob: () =>
    request<Job>("/api/jobs/demo", {
      method: "POST",
      body: JSON.stringify({ message: "Demo job from dashboard" }),
    }),
  cancelJob: (id: string) =>
    request<Job>(`/api/jobs/${id}/cancel`, { method: "POST" }),
};
