export interface Health {
  status: string;
  app: string;
  version: string;
  environment: string;
}

export interface HardwareInfo {
  name: string;
  kind: string;
  description: string;
  available: boolean;
  provenance: string;
}

export interface HardwareAudit {
  adapter: string;
  available: boolean;
  provenance: string;
  checks: Record<string, unknown>;
  notes: string[];
}

export interface SystemInfo {
  app: string;
  version: string;
  environment: string;
  python: string;
  platform: string;
  cpu_count: number;
  memory_total_bytes: number;
  paths: {
    data_root: string;
    artifact_root: string;
    database_url: string;
  };
  sima_remote_enabled: boolean;
  hardware: HardwareInfo[];
}

export interface Dataset {
  id: string;
  name: string;
  version: string;
  source_uri: string;
  license: string | null;
  sha256: string | null;
  image_count: number;
  class_count: number;
  classes: string[];
  manifest: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface DatasetCreate {
  name: string;
  version: string;
  source_uri: string;
  license: string | null;
  classes: string[];
  image_count: number;
  class_count: number;
  manifest: Record<string, unknown>;
}

export interface ModelArtifact {
  id: string;
  name: string;
  framework: string;
  format: string;
  path: string;
  sha256: string | null;
  size_bytes: number;
  classes: string[];
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface Job {
  id: string;
  type: string;
  status: string;
  stage: string;
  progress: number;
  payload: Record<string, unknown>;
  result: Record<string, unknown> | null;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  updated_at: string;
}
