import { useQuery } from "@tanstack/react-query";
import { ArrowLeftRight, FlaskConical, Gauge, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { api } from "../api/client";
import type { BenchmarkRun, Experiment } from "../api/types";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asString, formatMs, formatNumber, shortHash } from "../lib/format";

function latestRun(experiment: Experiment, runs: BenchmarkRun[]): BenchmarkRun | undefined {
  return runs
    .filter((run) => run.experiment_id === experiment.id)
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
}

export default function Experiments() {
  const experiments = useQuery({ queryKey: ["experiments"], queryFn: api.experiments });
  const runs = useQuery({ queryKey: ["benchmarks"], queryFn: () => api.benchmarkRuns() });
  const [leftId, setLeftId] = useState<string | null>(null);
  const [rightId, setRightId] = useState<string | null>(null);

  const data = experiments.data ?? [];
  const runData = runs.data ?? [];
  // Fallbacks must never resolve to the same experiment, otherwise the table compares
  // a variant against itself and still looks like real evidence.
  const left = data.find((item) => item.id === leftId) ?? data[0];
  const rightFallback = data.find((item) => item.id !== left?.id);
  const right = data.find((item) => item.id === rightId) ?? rightFallback;
  const leftRun = left ? latestRun(left, runData) : undefined;
  const rightRun = right ? latestRun(right, runData) : undefined;

  const withRuns = data.filter((experiment) => latestRun(experiment, runData)).length;
  const hardware = data.filter((experiment) => experiment.provenance === "measured_hardware").length;
  const precisions = new Set(data.map((experiment) => experiment.precision));

  return (
    <div>
      <PageHeader
        title="Experiments"
        description="Side-by-side comparison of precision variants, calibration strategies, and evidence. Missing numbers stay missing instead of being filled with guesses."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Experiments"
          value={data.length}
          hint="Registered quantization variants"
          icon={<FlaskConical size={18} />}
        />
        <StatCard
          label="With benchmark evidence"
          value={withRuns}
          hint="At least one imported run"
          icon={<Gauge size={18} />}
        />
        <StatCard
          label="Hardware-backed"
          value={hardware}
          hint="measured_hardware only"
          icon={<ShieldCheck size={18} />}
        />
        <StatCard
          label="Precision modes"
          value={precisions.size}
          hint={[...precisions].join(", ") || "none"}
          icon={<ArrowLeftRight size={18} />}
        />
      </div>

      {experiments.isError || runs.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load experiments. Is the backend running?
        </div>
      ) : null}

      {data.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No experiments"
            description="Quantization request configs create experiments when the workspace is synced."
          />
        </div>
      ) : (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <ExperimentPicker
              label="Left"
              value={left?.id ?? ""}
              experiments={data}
              onChange={setLeftId}
            />
            <ExperimentPicker
              label="Right"
              value={right?.id ?? ""}
              experiments={data}
              onChange={setRightId}
            />
          </div>

          <section className="card mt-6 overflow-hidden">
            <div className="border-b border-atlas-line px-5 py-4">
              <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Comparison
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Latest imported run per experiment. Empty cells mean no evidence, not zero.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-atlas-line text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-3 font-medium">Field</th>
                    <th className="px-5 py-3 font-medium">{left?.name ?? "Left"}</th>
                    <th className="px-5 py-3 font-medium">{right?.name ?? "Right"}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-atlas-line/70">
                  <ComparisonRow label="Precision" left={left?.precision} right={right?.precision} />
                  <ComparisonRow
                    label="Calibration"
                    left={left?.calibration_method ?? "n/a"}
                    right={right?.calibration_method ?? "n/a"}
                  />
                  <ComparisonRow
                    label="Provenance"
                    left={left ? <ProvenanceBadge value={left.provenance} /> : "n/a"}
                    right={right ? <ProvenanceBadge value={right.provenance} /> : "n/a"}
                  />
                  <ComparisonRow
                    label="Device"
                    left={leftRun?.device ?? "n/a"}
                    right={rightRun?.device ?? "n/a"}
                  />
                  <ComparisonRow
                    label="Runtime"
                    left={leftRun?.runtime ?? "n/a"}
                    right={rightRun?.runtime ?? "n/a"}
                  />
                  <ComparisonRow
                    label="p50 latency"
                    left={formatMs(leftRun?.metrics_json.latency?.p50_ms)}
                    right={formatMs(rightRun?.metrics_json.latency?.p50_ms)}
                  />
                  <ComparisonRow
                    label="p95 latency"
                    left={formatMs(leftRun?.metrics_json.latency?.p95_ms)}
                    right={formatMs(rightRun?.metrics_json.latency?.p95_ms)}
                  />
                  <ComparisonRow
                    label="p99 latency"
                    left={formatMs(leftRun?.metrics_json.latency?.p99_ms)}
                    right={formatMs(rightRun?.metrics_json.latency?.p99_ms)}
                  />
                  <ComparisonRow
                    label="Throughput"
                    left={
                      leftRun
                        ? `${formatNumber(leftRun.metrics_json.throughput?.fps)} fps`
                        : "n/a"
                    }
                    right={
                      rightRun
                        ? `${formatNumber(rightRun.metrics_json.throughput?.fps)} fps`
                        : "n/a"
                    }
                  />
                  <ComparisonRow
                    label="Power"
                    left={leftRun?.metrics_json.power?.status ?? "n/a"}
                    right={rightRun?.metrics_json.power?.status ?? "n/a"}
                  />
                  <ComparisonRow
                    label="Model SHA256"
                    left={shortHash(leftRun?.raw_json.model.sha256, 12)}
                    right={shortHash(rightRun?.raw_json.model.sha256, 12)}
                  />
                  <ComparisonRow
                    label="Bundle SHA256"
                    left={shortHash(leftRun?.metrics_json.bundle_sha256, 12)}
                    right={shortHash(rightRun?.metrics_json.bundle_sha256, 12)}
                  />
                  <ComparisonRow
                    label="Limitations"
                    left={asString(leftRun?.raw_json.limitations[0], "n/a")}
                    right={asString(rightRun?.raw_json.limitations[0], "n/a")}
                  />
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

function ExperimentPicker({
  label,
  value,
  experiments,
  onChange,
}: {
  label: string;
  value: string;
  experiments: Experiment[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="card block p-4">
      <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
        {label}
      </span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-xl border border-atlas-line bg-atlas-ink/60 px-3.5 py-2.5 text-sm text-slate-200 outline-none focus:border-atlas-accent/60"
      >
        {experiments.map((experiment) => (
          <option key={experiment.id} value={experiment.id}>
            {experiment.name} · {experiment.precision}
          </option>
        ))}
      </select>
    </label>
  );
}

function ComparisonRow({
  label,
  left,
  right,
}: {
  label: string;
  left: React.ReactNode;
  right: React.ReactNode;
}) {
  return (
    <tr className="hover:bg-atlas-line/20">
      <td className="px-5 py-3 text-xs font-medium text-slate-500">{label}</td>
      <td className="px-5 py-3 text-xs text-slate-300">{left ?? "n/a"}</td>
      <td className="px-5 py-3 text-xs text-slate-300">{right ?? "n/a"}</td>
    </tr>
  );
}
