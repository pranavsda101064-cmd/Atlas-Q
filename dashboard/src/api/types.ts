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

export interface CalibrationSet {
  id: string;
  name: string;
  method: string;
  seed: number;
  image_count: number;
  defect_boxes: number;
  images_with_defects: number;
  layout: string;
  tensor_shape: number[];
  tensor_dtype: string;
  selection_sha256: string | null;
  tensor_sha256: string | null;
  manifest_path: string;
  manifest_json: Record<string, unknown>;
  created_at: string;
}

export interface QuantizationRun {
  id: string;
  name: string;
  precision: string;
  calibration_set: string | null;
  method: string | null;
  status: string;
  provenance: string;
  target: string;
  config_path: string;
  config_sha256: string | null;
  config_json: Record<string, unknown>;
  created_at: string;
}

export interface CompilationRun {
  id: string;
  name: string;
  config_path: string;
  status: string;
  provenance: string;
  target: string;
  mpk_path: string | null;
  mpk_sha256: string | null;
  command: string | null;
  log_path: string | null;
  request_json: Record<string, unknown>;
  created_at: string;
}

export interface LatencyMetrics {
  count: number;
  min_ms: number | null;
  max_ms: number | null;
  mean_ms: number | null;
  std_ms: number | null;
  p50_ms: number | null;
  p95_ms: number | null;
  p99_ms: number | null;
}

export interface BenchmarkBundle {
  schema_version: string;
  run_id: string;
  created_at: string;
  provenance: string;
  experiment: string;
  precision: string;
  device: {
    name: string;
    kind: string;
    platform: string;
    os: string;
    accelerator: string;
  };
  runtime: string;
  runtime_version: string;
  model: {
    name: string;
    path: string;
    format: string;
    sha256: string | null;
    size_bytes: number | null;
    opset: number | null;
  };
  input: Record<string, unknown>;
  config: Record<string, unknown>;
  latency: LatencyMetrics & { samples_ms: number[] };
  throughput: {
    fps: number | null;
    inferences_per_second: number | null;
    batch_size: number;
  };
  stages_ms?: Record<string, number | null>;
  memory: Record<string, unknown>;
  power: {
    status: string;
    watts: number | null;
    source: string | null;
    note?: string | null;
  };
  accuracy: {
    status: string;
    metrics: Record<string, unknown>;
    source?: string | null;
    note?: string | null;
  };
  limitations: string[];
  notes: string[];
  bundle_sha256?: string;
}

export interface BenchmarkRun {
  id: string;
  experiment_id: string | null;
  device: string;
  runtime: string;
  provenance: string;
  metrics_json: {
    latency?: LatencyMetrics;
    throughput?: { fps: number | null; inferences_per_second: number | null; batch_size: number };
    stages_ms?: Record<string, number | null>;
    power?: { status: string; watts: number | null; source: string | null };
    accuracy?: { status: string; metrics: Record<string, unknown> };
    memory?: Record<string, unknown>;
    bundle_sha256?: string;
    limitations?: string[];
  };
  raw_json: BenchmarkBundle;
  created_at: string;
}

export interface Experiment {
  id: string;
  name: string;
  model_id: string | null;
  dataset_id: string | null;
  precision: string;
  calibration_method: string | null;
  provenance: string;
  config_json: Record<string, unknown>;
  created_at: string;
}

export interface CompilationInspection {
  status: string;
  reason?: string;
  path?: string;
  onnx?: string;
  onnx_sha256?: string;
  ir_version?: number;
  opsets?: { domain: string; version: number }[];
  inputs?: { name: string; shape: number[]; dtype: string }[];
  outputs?: { name: string; shape: number[]; dtype: string }[];
  node_count?: number;
  initializer_count?: number;
  op_counts?: Record<string, number>;
  watched_ops?: Record<string, number>;
}

export interface ResultImportResponse {
  imported: boolean;
  bundle_sha256: string;
  run: BenchmarkRun;
}

export interface SyncReport {
  workspace: string;
  artifact_root: string;
  config_root: string;
  counts: Record<string, number>;
  warnings: string[];
  error?: string;
}

export interface TrainingEpoch {
  epoch: number;
  time_s?: number | null;
  train_box_loss?: number | null;
  train_cls_loss?: number | null;
  train_dfl_loss?: number | null;
  precision?: number | null;
  recall?: number | null;
  map50?: number | null;
  map50_95?: number | null;
  val_box_loss?: number | null;
  val_cls_loss?: number | null;
  val_dfl_loss?: number | null;
}

export interface TrainingPlot {
  name: string;
  path: string;
  exists: boolean;
}

export interface TrainingRun {
  name: string;
  path: string;
  root: string;
  dataset: string | null;
  base_model: string | null;
  epochs_configured: number | null;
  batch: number | null;
  imgsz: number | null;
  seed: number | null;
  device: string | null;
  optimizer: string | null;
  created_at: string;
  epochs_completed: number;
  train_seconds: number | null;
  epochs: TrainingEpoch[];
  best_epoch: TrainingEpoch | null;
  weights: { path: string; sha256: string; size_bytes: number } | null;
  plots: TrainingPlot[];
  provenance: string;
  note: string;
}

export interface TrainingClassScore {
  precision: number | null;
  recall: number | null;
  ap50: number | null;
  ap50_95: number | null;
}

export interface TrainingEvaluation {
  path: string;
  sha256: string;
  created_at: string | null;
  split: string | null;
  provenance: string | null;
  weights: string | null;
  weights_sha256: string | null;
  results: Record<string, number>;
  per_class: Record<string, TrainingClassScore>;
  present_classes: string[];
  absent_classes: string[];
  confusion_matrix: number[][];
  speed_ms: Record<string, number>;
  fitness: number | null;
}

export interface CrossValStat {
  mean: number;
  std: number;
}

export interface CrossValidationReport {
  path: string;
  created_at: string | null;
  provenance: string | null;
  /** "frame" holds out whole source frames; "image" leaks augmentation siblings. */
  group: string;
  folds: number;
  seed: number;
  imgsz: number;
  batch: number;
  evaluated_split: string;
  weights_sha256: string | null;
  aggregates: Record<string, CrossValStat>;
  per_class_aggregates: Record<string, Record<string, CrossValStat>>;
  leakage: { frames_also_in_train_total?: number; val_frames_total?: number };
  fold_records: Record<string, unknown>[];
}

export interface TrainingIndex {
  run_root: string;
  metrics_dir: string;
  provenance: string;
  classes: string[];
  runs: TrainingRun[];
  evaluations: TrainingEvaluation[];
  cross_validation: CrossValidationReport[];
  notes: string[];
  checked: { run_root_exists: boolean; metrics_dir_exists: boolean };
}

export interface DevkitAuditCheck {
  name: string;
  command: string[];
  executable: string | null;
  exit_code: number | null;
  stdout: string;
  stderr: string;
}

export interface DevkitAudit {
  path: string;
  created_at: string | null;
  hostname: string | null;
  os_release: string | null;
  read_only: boolean;
  checks: DevkitAuditCheck[];
  found: string[];
  missing: string[];
  sdks: { path: string; exists: boolean }[];
  python_packages: Record<string, string>;
  serial_devices: string[];
  notes: string[];
}

export interface DeploymentReadiness {
  artifact_root: string;
  status: string;
  summary_path: string | null;
  audit: DevkitAudit | null;
  compile_records: number;
  mpk_artifacts: number;
  measured_hardware_benchmarks: number;
  checklist: { step: string; status: string; evidence: string | null }[];
  warnings: string[];
  notes: string[];
}

export interface AppSettings {
  app: string;
  version: string;
  environment: string;
  log_level: string;
  python: string;
  platform: string;
  cpu_count: number;
  memory_total_bytes: number;
  paths: {
    data_root: string;
    artifact_root: string;
    database_url: string;
  };
  database_kind: string;
  remote_execution: {
    sima_remote_enabled: boolean;
    sima_ssh_host: string | null;
    sima_ssh_user: string | null;
    sima_ssh_key: string | null;
    sima_devkit_host: string | null;
  };
  defaults: {
    default_page_size: number;
    sync_on_startup: boolean;
    cors_origins: string;
  };
  hardware: HardwareInfo[];
  notes: string[];
}

export interface PackageVersions {
  packages: Record<string, string | null>;
  missing: string[];
  note: string;
}

export interface ReportSummary {
  generated_at: string;
  summary: {
    runs: number;
    measured_hardware: number;
    measured_desktop: number;
    experiments: number;
    compile_records: number;
    mpk_artifacts: number;
  };
  limitations: string[];
  evidence_digest: string;
}

