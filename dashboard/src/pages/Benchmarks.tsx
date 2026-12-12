import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Cpu,
  Gauge,
  Monitor,
  RefreshCw,
  Upload,
} from "lucide-react";
import { useState, type FormEvent } from "react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import {
  asNumber,
  asRecord,
  asString,
  formatDate,
  formatMs,
  formatNumber,
  shortHash,
} from "../lib/format";

export default function Benchmarks() {
  const queryClient = useQueryClient();
  const runs = useQuery({ queryKey: ["benchmarks"], queryFn: () => api.benchmarkRuns() });
  const [mode, setMode] = useState<"json" | "path">("json");
  const [jsonText, setJsonText] = useState("");
  const [pathValue, setPathValue] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  const importResult = useMutation({
    mutationFn: api.importResult,
    onSuccess: () => {
      setJsonText("");
      setPathValue("");
      setFormError(null);
      queryClient.invalidateQueries({ queryKey: ["benchmarks"] });
      queryClient.invalidateQueries({ queryKey: ["experiments"] });
    },
  });
  const sync = useMutation({
    mutationFn: api.syncWorkspace,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["benchmarks"] });
      queryClient.invalidateQueries({ queryKey: ["experiments"] });
      queryClient.invalidateQueries({ queryKey: ["models"] });
      queryClient.invalidateQueries({ queryKey: ["calibration"] });
      queryClient.invalidateQueries({ queryKey: ["quantization"] });
      queryClient.invalidateQueries({ queryKey: ["compilation"] });
    },
  });

  const data = runs.data ?? [];
  const hardwareRuns = data.filter((run) => run.provenance === "measured_hardware").length;
  const desktopRuns = data.filter((run) => run.provenance === "measured_desktop").length;
  const p50Values = data
    .map((run) => run.metrics_json.latency?.p50_ms)
    .filter((value): value is number => typeof value === "number");
  const bestP50 = p50Values.length > 0 ? Math.min(...p50Values) : null;
  const active = data.find((run) => run.id === selected) ?? data[0];
  const raw = active?.raw_json;
  const inputSource = asRecord(raw?.input.source);
  const config = asRecord(raw?.config);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    try {
      if (mode === "json") {
        const parsed: unknown = JSON.parse(jsonText);
        if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
          throw new Error("Bundle JSON must be an object.");
        }
        importResult.mutate({ bundle: parsed as Record<string, unknown> });
      } else {
        if (!pathValue.trim()) {
          throw new Error("Enter a path to a result bundle.");
        }
        importResult.mutate({ path: pathValue.trim() });
      }
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Invalid bundle input.");
    }
  }

  return (
    <div>
      <PageHeader
        title="Benchmarks"
        description="Provenance-first latency and throughput evidence. Desktop runs are reference data; only an attested on-device bundle can be labeled measured_hardware."
        actions={
          <button
            type="button"
            onClick={() => sync.mutate()}
            disabled={sync.isPending}
            className="inline-flex items-center gap-2 rounded-card border border-atlas-line bg-atlas-raised px-4 py-2.5 text-[13px] font-semibold text-atlas-fg transition hover:border-atlas-accent/40 hover:text-atlas-accent disabled:opacity-60"
          >
            <RefreshCw size={16} className={sync.isPending ? "animate-spin" : ""} />
            {sync.isPending ? "Syncing..." : "Sync workspace"}
          </button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Benchmark runs"
          value={data.length}
          hint="Imported result bundles"
          icon={<Gauge size={18} />}
        />
        <StatCard
          label="Desktop evidence"
          value={desktopRuns}
          hint="measured_desktop only"
          icon={<Monitor size={18} />}
        />
        <StatCard
          label="Modalix evidence"
          value={hardwareRuns}
          hint="Attested measured_hardware"
          icon={<Cpu size={18} />}
        />
        <StatCard
          label="Best p50"
          value={bestP50 === null ? "n/a" : formatMs(bestP50)}
          hint={bestP50 === null ? "No latency samples" : "Across all imported runs"}
          icon={<Gauge size={18} />}
        />
      </div>

      {hardwareRuns === 0 ? (
        <div className="mt-6 flex gap-3 rounded-card border border-atlas-info/30 bg-atlas-info/5 px-4 py-3 text-[13px] text-atlas-info">
          <AlertTriangle size={18} className="mt-0.5 shrink-0" />
          <p>
            No <span className="mono">measured_hardware</span> runs are present. Desktop numbers
            below are reference measurements and cannot be presented as Modalix results.
          </p>
        </div>
      ) : null}

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.1fr_1fr]">
        <form onSubmit={submit} className="card p-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
                Import result bundle
              </h2>
              <p className="mt-1 text-2xs text-atlas-faint">
                Schema <span className="mono">atlasq.result_bundle/v1</span>; provenance is enforced.
              </p>
            </div>
            <Upload size={18} className="text-atlas-accent" />
          </div>

          <div className="mt-4 flex rounded-card border border-atlas-line bg-atlas-raised p-1 text-2xs">
            <button
              type="button"
              onClick={() => setMode("json")}
              className={
                mode === "json"
                  ? "flex-1 rounded-md bg-atlas-accent/15 px-3 py-2 font-semibold text-atlas-accent"
                  : "flex-1 rounded-md px-3 py-2 text-atlas-muted hover:text-atlas-fg"
              }
            >
              Paste JSON
            </button>
            <button
              type="button"
              onClick={() => setMode("path")}
              className={
                mode === "path"
                  ? "flex-1 rounded-md bg-atlas-accent/15 px-3 py-2 font-semibold text-atlas-accent"
                  : "flex-1 rounded-md px-3 py-2 text-atlas-muted hover:text-atlas-fg"
              }
            >
              Local path
            </button>
          </div>

          {mode === "json" ? (
            <textarea
              value={jsonText}
              onChange={(event) => setJsonText(event.target.value)}
              rows={10}
              spellCheck={false}
              placeholder='{"schema_version": "atlasq.result_bundle/v1", ...}'
              className="mono mt-4 w-full resize-y rounded-card border border-atlas-line bg-atlas-ink p-4 text-[11px] leading-5 text-atlas-fg outline-none placeholder:text-atlas-faint focus:border-atlas-accent/60"
            />
          ) : (
            <input
              value={pathValue}
              onChange={(event) => setPathValue(event.target.value)}
              placeholder="artifacts/results/sima/benchmark_bundle.json"
              className="mono mt-4 w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-2xs text-atlas-fg outline-none placeholder:text-atlas-faint focus:border-atlas-accent/60"
            />
          )}

          {formError || importResult.isError ? (
            <div className="mt-3 rounded-md border border-atlas-stop/30 bg-atlas-stop/5 px-3 py-2 text-2xs text-atlas-stop">
              {formError ?? importResult.error?.message}
            </div>
          ) : null}
          {importResult.isSuccess ? (
            <div className="mt-3 rounded-md border border-atlas-ok/30 bg-atlas-ok/5 px-3 py-2 text-2xs text-atlas-ok">
              {importResult.data.imported ? "Bundle imported." : "Bundle already imported."}{" "}
              Run <span className="mono">{importResult.data.run.id}</span> ·{" "}
              {shortHash(importResult.data.bundle_sha256, 12)}
            </div>
          ) : null}
          {sync.isSuccess ? (
            <div className="mt-3 rounded-md border border-atlas-line bg-atlas-raised px-3 py-2 text-2xs text-atlas-muted">
              Synced: {sync.data.counts.benchmark_runs_imported ?? 0} new runs,{" "}
              {sync.data.counts.calibration_sets ?? 0} calibration sets.
            </div>
          ) : null}

          <button
            type="submit"
            disabled={importResult.isPending}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-card bg-atlas-accent px-4 py-2.5 text-[13px] font-semibold text-atlas-ink transition hover:bg-atlas-accent/90 disabled:opacity-60"
          >
            <Upload size={16} />
            {importResult.isPending ? "Validating..." : "Import bundle"}
          </button>
        </form>

        <section className="card p-5">
          <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
            Provenance rules
          </h2>
          <ul className="mt-4 space-y-3 text-2xs leading-5 text-atlas-muted">
            <li>
              <span className="font-semibold text-atlas-ok">measured_hardware</span> requires a
              SiMa device identity, on-device attestation, the exact command, a log SHA256, and SDK
              and runtime versions.
            </li>
            <li>
              <span className="font-semibold text-atlas-info">measured_desktop</span> requires a
              desktop device, a model SHA256, and raw latency samples.
            </li>
            <li>
              <span className="font-semibold text-atlas-warn">mock</span> and{" "}
              <span className="font-semibold text-atlas-mock">simulated</span> runs are accepted but
              never counted as hardware evidence.
            </li>
            <li>
              <span className="font-semibold text-atlas-fg">unavailable</span> and{" "}
              <span className="font-semibold text-atlas-stop">unsupported</span> bundles must state a
              reason and cannot contain latency samples.
            </li>
            <li>Power is only valid from real on-device telemetry such as Sentinel.</li>
          </ul>
          <p className="mt-4 border-t border-atlas-line pt-4 text-2xs leading-5 text-atlas-faint">
            Duplicate bundles are rejected by canonical hash. The raw bundle, including samples, is
            stored for audit.
          </p>
        </section>
      </div>

      <section className="card mt-6 overflow-hidden">
        <div className="border-b border-atlas-line px-5 py-4">
          <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
            Benchmark runs
          </h2>
          <p className="mt-1 text-2xs text-atlas-faint">
            Select a run to inspect its evidence and limitations.
          </p>
        </div>

        {runs.isError ? (
          <div className="px-5 py-6 text-[13px] text-atlas-stop">Unable to load benchmark runs.</div>
        ) : data.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No benchmark runs"
              description="Run the desktop harness or import a SiMa result bundle. Real measurements only; no fixtures."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-atlas-line text-2xs uppercase tracking-label text-atlas-faint">
                <tr>
                  <th className="px-5 py-3 font-medium">Run</th>
                  <th className="px-5 py-3 font-medium">Device</th>
                  <th className="px-5 py-3 font-medium">p50 / p95</th>
                  <th className="px-5 py-3 font-medium">FPS</th>
                  <th className="px-5 py-3 font-medium">Power</th>
                  <th className="px-5 py-3 font-medium">Provenance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-atlas-line/70">
                {data.map((run) => (
                  <tr
                    key={run.id}
                    onClick={() => setSelected(run.id)}
                    className={
                      run.id === active?.id
                        ? "cursor-pointer bg-atlas-accent/5"
                        : "cursor-pointer hover:bg-atlas-line/20"
                    }
                  >
                    <td className="px-5 py-4">
                      <div className="font-medium text-atlas-fg">
                        {run.raw_json.experiment}
                      </div>
                      <div className="mono text-[11px] text-atlas-faint">
                        {run.id} · {run.raw_json.precision} · {formatDate(run.created_at)}
                      </div>
                    </td>
                    <td className="px-5 py-4 text-2xs text-atlas-muted">{run.device}</td>
                    <td className="whitespace-nowrap px-5 py-4 text-2xs text-atlas-fg">
                      {formatMs(run.metrics_json.latency?.p50_ms)} /{" "}
                      {formatMs(run.metrics_json.latency?.p95_ms)}
                    </td>
                    <td className="px-5 py-4 text-2xs text-atlas-fg">
                      {formatNumber(run.metrics_json.throughput?.fps)}
                    </td>
                    <td className="px-5 py-4 text-2xs">
                      <span
                        className={
                          run.metrics_json.power?.status === "measured"
                            ? "text-atlas-ok"
                            : "text-atlas-faint"
                        }
                      >
                        {run.metrics_json.power?.status ?? "unavailable"}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <ProvenanceBadge value={run.provenance} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {active && raw ? (
        <section className="card mt-6 p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 className="text-base font-semibold text-white">{raw.experiment}</h2>
              <p className="mono mt-1 text-[11px] text-atlas-faint">{raw.run_id}</p>
            </div>
            <ProvenanceBadge value={active.provenance} />
          </div>

          <div className="mt-5 grid gap-4 text-2xs sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Runtime</div>
              <div className="mt-1 text-atlas-fg">
                {raw.runtime} {raw.runtime_version}
              </div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Precision</div>
              <div className="mt-1 uppercase text-atlas-fg">{raw.precision}</div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Samples</div>
              <div className="mt-1 text-atlas-fg">{raw.latency.samples_ms.length}</div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Warmup / iterations</div>
              <div className="mt-1 text-atlas-fg">
                {asString(config.warmup)} / {asString(config.iterations)}
              </div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Model SHA256</div>
              <div className="mono mt-1 break-all text-atlas-fg">
                {shortHash(raw.model.sha256, 16)}
              </div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Input source</div>
              <div className="mt-1 text-atlas-fg">
                {asString(inputSource.kind)}
                {inputSource.index !== undefined ? ` #${asString(inputSource.index)}` : ""}
              </div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Preprocess p50</div>
              <div className="mt-1 text-atlas-fg">
                {formatMs(asNumber(raw.stages_ms?.preprocess_p50_ms, Number.NaN))}
              </div>
            </div>
            <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
              <div className="text-atlas-faint">Accuracy</div>
              <div className="mt-1 text-atlas-fg">{raw.accuracy.status}</div>
            </div>
          </div>

          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            <div>
              <h3 className="label text-atlas-muted">
                Latency
              </h3>
              <dl className="mt-3 grid grid-cols-3 gap-3 text-2xs">
                {[
                  ["min", raw.latency.min_ms],
                  ["mean", raw.latency.mean_ms],
                  ["std", raw.latency.std_ms],
                  ["p50", raw.latency.p50_ms],
                  ["p95", raw.latency.p95_ms],
                  ["p99", raw.latency.p99_ms],
                ].map(([label, value]) => (
                  <div key={String(label)} className="rounded-md border border-atlas-line p-3">
                    <dt className="text-atlas-faint">{label}</dt>
                    <dd className="mt-1 text-atlas-fg">{formatMs(value as number | null)}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div>
              <h3 className="label text-atlas-muted">
                Evidence notes
              </h3>
              <ul className="mt-3 space-y-1.5 text-2xs leading-5 text-atlas-muted">
                {raw.limitations.map((note) => (
                  <li key={note}>- {note}</li>
                ))}
              </ul>
              <div className="mono mt-3 break-all text-[11px] text-atlas-faint">
                bundle {shortHash(raw.bundle_sha256 ?? active.metrics_json.bundle_sha256, 24)}
              </div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
