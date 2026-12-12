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

      <div className="mt-6 rounded-card border border-atlas-warn/30 bg-atlas-warn/5 px-4 py-3 text-[13px] text-atlas-warn">
        These are request manifests only. No SiMa compile, MPK, or hardware benchmark exists for
        them yet. <Link to="/compilation" className="underline decoration-atlas-warn/40">Review compilation</Link>{" "}
        or <Link to="/benchmarks" className="underline decoration-atlas-warn/40">import hardware results</Link>.
      </div>

      {runs.isError ? (
        <div className="mt-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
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
                      <span className="rounded border border-atlas-line bg-atlas-raised px-2 py-0.5 text-[10px] font-semibold uppercase tracking-label text-atlas-muted">
                        {run.precision}
                      </span>
                    </div>
                    <p className="mt-1 text-2xs text-atlas-faint">{run.target}</p>
                  </div>
                  <ProvenanceBadge value={run.provenance} />
                </div>

                <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
                  <span className="rounded border border-atlas-line-strong bg-atlas-raised px-2.5 py-1 text-atlas-muted">
                    status: {run.status}
                  </span>
                  <span className="rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 text-atlas-muted">
                    method: {asString(run.method, "pending")}
                  </span>
                </div>

                <dl className="mt-5 grid gap-3 text-2xs sm:grid-cols-2">
                  <div>
                    <dt className="text-atlas-faint">Calibration set</dt>
                    <dd className="mt-1 text-atlas-fg">
                      {run.calibration_set ?? "n/a"}
                      {calibrationSet
                        ? ` · ${calibrationSet.image_count} images / ${calibrationSet.defect_boxes} defects`
                        : ""}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-atlas-faint">Layout</dt>
                    <dd className="mt-1 text-atlas-fg">
                      {calibrationSet
                        ? `${calibrationSet.layout} ${calibrationSet.tensor_shape.join(" x ")}`
                        : "n/a"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-atlas-faint">Config</dt>
                    <dd className="mono mt-1 break-all text-atlas-muted">{run.config_path}</dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-atlas-faint">Config SHA256</dt>
                    <dd className="mono mt-1 break-all text-atlas-muted">
                      {shortHash(run.config_sha256, 24)}
                    </dd>
                  </div>
                </dl>

                <div className="mt-5 flex items-center justify-between border-t border-atlas-line pt-4">
                  <span className="text-2xs text-atlas-faint">
                    {calibrationSet?.tensor_sha256
                      ? `tensor ${shortHash(calibrationSet.tensor_sha256, 10)}`
                      : "tensor hash unavailable"}
                  </span>
                  <Link
                    to="/compilation"
                    className="inline-flex items-center gap-1.5 text-2xs font-semibold text-atlas-accent hover:text-atlas-fg"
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
