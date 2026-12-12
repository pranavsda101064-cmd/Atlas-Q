import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Binary, Cpu, ShieldAlert } from "lucide-react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asString, shortHash } from "../lib/format";

export default function Quantization() {
  const runs = useQuery({ queryKey: ["quantization"], queryFn: api.quantizationRuns });
  const calibration = useQuery({ queryKey: ["calibration"], queryFn: api.calibrationSets });

  const data = runs.data ?? [];
  const int8 = data.filter((run) => run.precision === "int8").length;
  const bf16 = data.filter((run) => run.precision === "bf16").length;
  const calibrationByName = new Map(
    (calibration.data ?? []).map((item) => [item.name, item]),
  );

  return (
    <div>
      <PageHeader
        title="Quantization"
        description="Prepared INT8 and BF16 request configurations. Status and provenance stay unavailable until a real compiler and hardware run produce evidence."
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Request configs"
          value={data.length}
          hint="INT8 variants and BF16 preview"
          icon={<Binary size={18} />}
        />
        <StatCard
          label="INT8 variants"
          value={int8}
          hint="Calibration A / B / C"
          icon={<Cpu size={18} />}
        />
        <StatCard
          label="BF16 preview"
          value={bf16}
          hint="Guarded by compiler support"
          icon={<ShieldAlert size={18} />}
        />
      </div>

      <div className="mt-6 rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-sm text-amber-200">
        These are request manifests only. No SiMa compile, MPK, or hardware benchmark exists for
        them yet. <Link to="/compilation" className="underline decoration-amber-300/50">Review compilation</Link>{" "}
        or <Link to="/benchmarks" className="underline decoration-amber-300/50">import hardware results</Link>.
      </div>

      {runs.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load quantization configs. Is the backend running?
        </div>
      ) : null}

      {data.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No quantization configs"
            description="Generate request configs with make quant-configs, then sync the workspace."
          />
        </div>
      ) : (
        <div className="mt-6 grid gap-5 xl:grid-cols-2">
          {data.map((run) => {
            const calibrationSet = run.calibration_set
              ? calibrationByName.get(run.calibration_set)
              : undefined;
            return (
              <section key={run.id} className="card p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-base font-semibold text-white">{run.name}</h2>
                      <span className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                        {run.precision}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">{run.target}</p>
                  </div>
                  <ProvenanceBadge value={run.provenance} />
                </div>

                <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
                  <span className="rounded-full border border-slate-500/40 bg-slate-500/10 px-2.5 py-1 text-slate-400">
                    status: {run.status}
                  </span>
                  <span className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2.5 py-1 text-slate-400">
                    method: {asString(run.method, "pending")}
                  </span>
                </div>

                <dl className="mt-5 grid gap-3 text-xs sm:grid-cols-2">
                  <div>
                    <dt className="text-slate-500">Calibration set</dt>
                    <dd className="mt-1 text-slate-300">
                      {run.calibration_set ?? "n/a"}
                      {calibrationSet
                        ? ` · ${calibrationSet.image_count} images / ${calibrationSet.defect_boxes} defects`
                        : ""}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Layout</dt>
                    <dd className="mt-1 text-slate-300">
                      {calibrationSet
                        ? `${calibrationSet.layout} ${calibrationSet.tensor_shape.join(" x ")}`
                        : "n/a"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-slate-500">Config</dt>
                    <dd className="mono mt-1 break-all text-slate-400">{run.config_path}</dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-slate-500">Config SHA256</dt>
                    <dd className="mono mt-1 break-all text-slate-400">
                      {shortHash(run.config_sha256, 24)}
                    </dd>
                  </div>
                </dl>

                <div className="mt-5 flex items-center justify-between border-t border-atlas-line pt-4">
                  <span className="text-xs text-slate-500">
                    {calibrationSet?.tensor_sha256
                      ? `tensor ${shortHash(calibrationSet.tensor_sha256, 10)}`
                      : "tensor hash unavailable"}
                  </span>
                  <Link
                    to="/compilation"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-atlas-accent hover:text-cyan-200"
                  >
                    Compile handoff <ArrowRight size={13} />
                  </Link>
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
