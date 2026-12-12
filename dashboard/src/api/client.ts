import type {
  Dataset,
  DatasetCreate,
  HardwareAudit,
  HardwareInfo,
  Health,
  Job,
  ModelArtifact,
  SystemInfo,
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
