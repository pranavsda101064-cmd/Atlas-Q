import { useQuery } from "@tanstack/react-query";
import { FileBox, PackageCheck, ScanSearch, ShieldAlert } from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asNumber, asString, formatDate, shortHash } from "../lib/format";

export default function Compilation() {
  const runs = useQuery({ queryKey: ["compilation"], queryFn: api.compilationRuns });
  const inspection = useQuery({
    queryKey: ["compilation-inspection"],
    queryFn: api.compilationInspection,
  });

  const data = runs.data ?? [];
  const realMpks = data.filter((run) => run.mpk_path).length;
  const inspections = inspection.data;
  const watched = inspections?.watched_ops ?? {};

  return (
    <div>
      <PageHeader
        title="Compilation"
        description="Graph inspection and SiMa compile attempts. Mock manifests are labeled mock; only a real compiler run that produces an MPK can claim compilation success."
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Compile records"
          value={data.length}
          hint="Requests and mock manifests"
          icon={<PackageCheck size={18} />}
        />
        <StatCard
          label="MPK artifacts"
          value={realMpks}
          hint="Real compiler outputs"
          icon={<FileBox size={18} />}
        />
        <StatCard
          label="Graph nodes"
          value={inspections?.node_count ?? "n/a"}
          hint={
            inspections?.status === "available"
              ? `Opset ${inspections.opsets?.[0]?.version ?? "n/a"}`
              : "Inspection artifact unavailable"
          }
          icon={<ScanSearch size={18} />}
        />
      </div>

      {realMpks === 0 ? (
        <div className="mt-6 flex gap-3 rounded-card border border-atlas-warn/30 bg-atlas-warn/5 px-4 py-3 text-[13px] text-atlas-warn">
          <ShieldAlert size={18} className="mt-0.5 shrink-0" />
          <p>
            No MPK has been produced. The records below are dry-run requests or mock manifests and
            must not be read as compiler success or hardware evidence.
          </p>
        </div>
      ) : null}

      <div className="mt-6 grid gap-6 xl:grid-cols-[1fr_1.4fr]">
        <section className="card p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
                ONNX inspection
              </h2>
              <p className="mt-1 text-2xs text-atlas-faint">
                Baseline graph evidence for the SiMa handoff.
              </p>
            </div>
            <ProvenanceBadge
              value={inspections?.status === "available" ? "measured_desktop" : "unavailable"}
            />
          </div>

          {inspections?.status !== "available" ? (
            <p className="mt-5 text-[13px] text-atlas-muted">
              {inspections?.reason ?? "Inspection artifact not available."}
            </p>
          ) : (
            <div className="mt-5 space-y-4 text-2xs">
              <dl className="grid gap-3 sm:grid-cols-2">
                <div>
                  <dt className="text-atlas-faint">Opset / IR</dt>
                  <dd className="mt-1 text-atlas-fg">
                    {asString(inspections.opsets?.[0]?.version)} / {asString(inspections.ir_version)}
                  </dd>
                </div>
                <div>
                  <dt className="text-atlas-faint">Initializers</dt>
                  <dd className="mt-1 text-atlas-fg">{asString(inspections.initializer_count)}</dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-atlas-faint">Input</dt>
                  <dd className="mono mt-1 break-all text-atlas-fg">
                    {inspections.inputs?.map((input) => `${input.name} ${input.shape.join("x")} ${input.dtype}`).join(", ")}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-atlas-faint">Output</dt>
                  <dd className="mono mt-1 break-all text-atlas-fg">
                    {inspections.outputs?.map((output) => `${output.name} ${output.shape.join("x")} ${output.dtype}`).join(", ")}
                  </dd>
                </div>
              </dl>

              <div className="border-t border-atlas-line pt-4">
                <div className="text-atlas-faint">Watched operators</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {Object.entries(watched).map(([name, count]) => (
                    <span
                      key={name}
                      className={
                        asNumber(count) > 0
                          ? "rounded border border-atlas-accent/40 bg-atlas-accent/10 px-2.5 py-1 text-atlas-accent"
                          : "rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 text-atlas-faint"
                      }
                    >
                      {name}: {count}
                    </span>
                  ))}
                </div>
              </div>

              <p className="border-t border-atlas-line pt-4 text-atlas-faint">
                NMS is not in the graph; the output is a raw detection tensor. A graph cut remains
                deferred until the installed compiler rejects an operator.
              </p>
            </div>
          )}
        </section>

        <section className="card overflow-hidden">
          <div className="border-b border-atlas-line px-5 py-4">
            <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
              Compile records
            </h2>
            <p className="mt-1 text-2xs text-atlas-faint">
              Request JSON, mock manifests, and any real MPK output.
            </p>
          </div>

          {runs.isError ? (
            <div className="px-5 py-6 text-[13px] text-atlas-stop">Unable to load compile records.</div>
          ) : data.length === 0 ? (
            <div className="p-5">
              <EmptyState
                title="No compile records"
                description="Run the compile dry-run or mock handoff command, then sync the workspace."
              />
            </div>
          ) : (
            <div className="divide-y divide-atlas-line/70">
              {data.map((run) => (
                <article key={run.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="text-[13px] font-semibold text-atlas-fg">{run.name}</h3>
                      <p className="mt-1 text-[11px] text-atlas-faint">
                        {formatDate(run.created_at)}
                      </p>
                    </div>
                    <ProvenanceBadge value={run.provenance} />
                  </div>
                  <div className="mt-3 grid gap-2 text-2xs sm:grid-cols-2">
                    <div>
                      <span className="text-atlas-faint">Status: </span>
                      <span className="text-atlas-fg">{run.status}</span>
                    </div>
                    <div>
                      <span className="text-atlas-faint">Target: </span>
                      <span className="text-atlas-fg">{run.target}</span>
                    </div>
                    <div className="sm:col-span-2">
                      <span className="text-atlas-faint">Config: </span>
                      <span className="mono break-all text-atlas-muted">{run.config_path || "n/a"}</span>
                    </div>
                    <div className="sm:col-span-2">
                      <span className="text-atlas-faint">MPK: </span>
                      <span className="mono break-all text-atlas-muted">
                        {run.mpk_path ?? "none produced"}
                        {run.mpk_sha256 ? ` · ${shortHash(run.mpk_sha256, 16)}` : ""}
                      </span>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
