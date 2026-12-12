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
            className="inline-flex items-center gap-2 rounded-xl border border-atlas-line bg-atlas-panel px-4 py-2.5 text-sm font-semibold text-slate-300 transition hover:border-atlas-accent/40 hover:text-atlas-accent disabled:opacity-60"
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
        <div className="mt-6 flex gap-3 rounded-xl border border-sky-400/30 bg-sky-400/10 px-4 py-3 text-sm text-sky-200">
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
              <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Import result bundle
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Schema <span className="mono">atlasq.result_bundle/v1</span>; provenance is enforced.
              </p>
            </div>
            <Upload size={18} className="text-atlas-accent" />
          </div>

          <div className="mt-4 flex rounded-xl border border-atlas-line bg-atlas-ink/50 p-1 text-xs">
            <button
              type="button"
              onClick={() => setMode("json")}
              className={
                mode === "json"
                  ? "flex-1 rounded-lg bg-atlas-accent/15 px-3 py-2 font-semibold text-atlas-accent"
                  : "flex-1 rounded-lg px-3 py-2 text-slate-400 hover:text-slate-200"
              }
            >
              Paste JSON
            </button>
            <button
              type="button"
              onClick={() => setMode("path")}
              className={
                mode === "path"
                  ? "flex-1 rounded-lg bg-atlas-accent/15 px-3 py-2 font-semibold text-atlas-accent"
                  : "flex-1 rounded-lg px-3 py-2 text-slate-400 hover:text-slate-200"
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
              className="mono mt-4 w-full resize-y rounded-xl border border-atlas-line bg-atlas-ink/60 p-4 text-[11px] leading-5 text-slate-300 outline-none placeholder:text-slate-600 focus:border-atlas-accent/60"
            />
          ) : (
            <input
              value={pathValue}
              onChange={(event) => setPathValue(event.target.value)}
              placeholder="artifacts/results/sima/benchmark_bundle.json"
              className="mono mt-4 w-full rounded-xl border border-atlas-line bg-atlas-ink/60 px-3.5 py-2.5 text-xs text-slate-300 outline-none placeholder:text-slate-600 focus:border-atlas-accent/60"
            />
          )}

          {formError || importResult.isError ? (
            <div className="mt-3 rounded-lg border border-rose-400/30 bg-rose-400/10 px-3 py-2 text-xs text-rose-200">
              {formError ?? importResult.error?.message}
            </div>
          ) : null}
          {importResult.isSuccess ? (
            <div className="mt-3 rounded-lg border border-emerald-400/30 bg-emerald-400/10 px-3 py-2 text-xs text-emerald-200">
              {importResult.data.imported ? "Bundle imported." : "Bundle already imported."}{" "}
              Run <span className="mono">{importResult.data.run.id}</span> ·{" "}
              {shortHash(importResult.data.bundle_sha256, 12)}
            </div>
          ) : null}
          {sync.isSuccess ? (
            <div className="mt-3 rounded-lg border border-atlas-line bg-atlas-ink/40 px-3 py-2 text-xs text-slate-400">
              Synced: {sync.data.counts.benchmark_runs_imported ?? 0} new runs,{" "}
              {sync.data.counts.calibration_sets ?? 0} calibration sets.
            </div>
          ) : null}

          <button
            type="submit"
            disabled={importResult.isPending}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-atlas-accent px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-60"
          >
            <Upload size={16} />
            {importResult.isPending ? "Validating..." : "Import bundle"}
          </button>
        </form>

        <section className="card p-5">
          <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
            Provenance rules
          </h2>
          <ul className="mt-4 space-y-3 text-xs leading-5 text-slate-400">
            <li>
              <span className="font-semibold text-emerald-300">measured_hardware</span> requires a
              SiMa device identity, on-device attestation, the exact command, a log SHA256, and SDK
              and runtime versions.
            </li>
            <li>
              <span className="font-semibold text-sky-300">measured_desktop</span> requires a
              desktop device, a model SHA256, and raw latency samples.
            </li>
            <li>
              <span className="font-semibold text-amber-300">mock</span> and{" "}
              <span className="font-semibold text-violet-300">simulated</span> runs are accepted but
              never counted as hardware evidence.
            </li>
            <li>
              <span className="font-semibold text-slate-300">unavailable</span> and{" "}
              <span className="font-semibold text-rose-300">unsupported</span> bundles must state a
              reason and cannot contain latency samples.
            </li>
            <li>Power is only valid from real on-device telemetry such as Sentinel.</li>
          </ul>
          <p className="mt-4 border-t border-atlas-line pt-4 text-xs leading-5 text-slate-500">
            Duplicate bundles are rejected by canonical hash. The raw bundle, including samples, is
            stored for audit.
          </p>
        </section>
      </div>

      <section className="card mt-6 overflow-hidden">
        <div className="border-b border-atlas-line px-5 py-4">
          <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
            Benchmark runs
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Select a run to inspect its evidence and limitations.
          </p>
        </div>

        {runs.isError ? (
          <div className="px-5 py-6 text-sm text-rose-200">Unable to load benchmark runs.</div>
        ) : data.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No benchmark runs"
              description="Run the desktop harness or import a SiMa result bundle. Real measurements only; no fixtures."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-atlas-line text-xs uppercase tracking-wide text-slate-500">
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
                      <div className="font-medium text-slate-200">
                        {run.raw_json.experiment}
                      </div>
                      <div className="mono text-[11px] text-slate-600">
                        {run.id} · {run.raw_json.precision} · {formatDate(run.created_at)}
                      </div>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-400">{run.device}</td>
                    <td className="whitespace-nowrap px-5 py-4 text-xs text-slate-300">
                      {formatMs(run.metrics_json.latency?.p50_ms)} /{" "}
                      {formatMs(run.metrics_json.latency?.p95_ms)}
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-300">
                      {formatNumber(run.metrics_json.throughput?.fps)}
                    </td>
                    <td className="px-5 py-4 text-xs">
                      <span
                        className={
                          run.metrics_json.power?.status === "measured"
                            ? "text-emerald-300"
                            : "text-slate-500"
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
              <h2 className="text-lg font-semibold text-white">{raw.experiment}</h2>
              <p className="mono mt-1 text-[11px] text-slate-500">{raw.run_id}</p>
            </div>
            <ProvenanceBadge value={active.provenance} />
          </div>

          <div className="mt-5 grid gap-4 text-xs sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Runtime</div>
              <div className="mt-1 text-slate-200">
                {raw.runtime} {raw.runtime_version}
              </div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Precision</div>
              <div className="mt-1 uppercase text-slate-200">{raw.precision}</div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Samples</div>
              <div className="mt-1 text-slate-200">{raw.latency.samples_ms.length}</div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Warmup / iterations</div>
              <div className="mt-1 text-slate-200">
                {asString(config.warmup)} / {asString(config.iterations)}
              </div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Model SHA256</div>
              <div className="mono mt-1 break-all text-slate-300">
                {shortHash(raw.model.sha256, 16)}
              </div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Input source</div>
              <div className="mt-1 text-slate-300">
                {asString(inputSource.kind)}
                {inputSource.index !== undefined ? ` #${asString(inputSource.index)}` : ""}
              </div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Preprocess p50</div>
              <div className="mt-1 text-slate-300">
                {formatMs(asNumber(raw.stages_ms?.preprocess_p50_ms, Number.NaN))}
              </div>
            </div>
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
              <div className="text-slate-500">Accuracy</div>
              <div className="mt-1 text-slate-300">{raw.accuracy.status}</div>
            </div>
          </div>

          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400">
                Latency
              </h3>
              <dl className="mt-3 grid grid-cols-3 gap-3 text-xs">
                {[
                  ["min", raw.latency.min_ms],
                  ["mean", raw.latency.mean_ms],
                  ["std", raw.latency.std_ms],
                  ["p50", raw.latency.p50_ms],
                  ["p95", raw.latency.p95_ms],
                  ["p99", raw.latency.p99_ms],
                ].map(([label, value]) => (
                  <div key={String(label)} className="rounded-lg border border-atlas-line p-3">
                    <dt className="text-slate-500">{label}</dt>
                    <dd className="mt-1 text-slate-300">{formatMs(value as number | null)}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400">
                Evidence notes
              </h3>
              <ul className="mt-3 space-y-1.5 text-xs leading-5 text-slate-400">
                {raw.limitations.map((note) => (
                  <li key={note}>- {note}</li>
                ))}
              </ul>
              <div className="mono mt-3 break-all text-[11px] text-slate-600">
                bundle {shortHash(raw.bundle_sha256 ?? active.metrics_json.bundle_sha256, 24)}
              </div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
