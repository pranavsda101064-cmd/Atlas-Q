import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, HardDriveDownload, Rocket, ShieldQuestion } from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { formatDate } from "../lib/format";

const STATUS_STYLES: Record<string, string> = {
  done: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
  done_read_only: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  prepared: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  requested_no_mpk: "border-amber-400/30 bg-amber-400/10 text-amber-300",
  produced: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
  measured_on_hardware: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
  not_performed: "border-slate-500/40 bg-slate-500/10 text-slate-400",
  no_hardware_evidence: "border-slate-500/40 bg-slate-500/10 text-slate-400",
  missing: "border-rose-400/30 bg-rose-400/10 text-rose-300",
};

function statusLabel(status: string) {
  return status.replaceAll("_", " ");
}

export default function Deployment() {
  const readiness = useQuery({ queryKey: ["deployment"], queryFn: api.deployment });
  const data = readiness.data;
  const audit = data?.audit;
  const deployable = data?.status === "ready_to_deploy";

  return (
    <div>
      <PageHeader
        title="Deployment"
        description="Read-only deployment readiness. Every status below is derived from artifacts already on this machine; this page never contacts a DevKit or transfers a file."
      />

      {readiness.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load deployment readiness. Is the backend running?
        </div>
      ) : null}

      {data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Deploy status"
              value={deployable ? "Ready" : "Blocked"}
              hint={deployable ? "MPK available" : "No verified MPK"}
              icon={<Rocket size={18} />}
            />
            <StatCard
              label="MPK artifacts"
              value={data.mpk_artifacts}
              hint="Compiled model packages"
              icon={<HardDriveDownload size={18} />}
            />
            <StatCard
              label="Compile records"
              value={data.compile_records}
              hint="Requests, not artifacts"
              icon={<ShieldQuestion size={18} />}
            />
            <StatCard
              label="Hardware runs"
              value={data.measured_hardware_benchmarks}
              hint="measured_hardware only"
              icon={<Rocket size={18} />}
            />
          </div>

          <section className="card mt-6 overflow-hidden">
            <div className="border-b border-atlas-line px-5 py-4">
              <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Handoff checklist
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Steps are marked done only when matching evidence exists in the workspace.
              </p>
            </div>
            <ul className="divide-y divide-atlas-line/70">
              {data.checklist.map((step) => (
                <li
                  key={step.step}
                  className="flex flex-wrap items-center justify-between gap-3 px-5 py-3"
                >
                  <div>
                    <div className="text-sm text-slate-200">{step.step}</div>
                    {step.evidence ? (
                      <div className="mono mt-0.5 text-[11px] text-slate-500">{step.evidence}</div>
                    ) : null}
                  </div>
                  <span
                    className={`inline-flex rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide ${
                      STATUS_STYLES[step.status] ?? STATUS_STYLES.missing
                    }`}
                  >
                    {statusLabel(step.status)}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          {data.warnings.length > 0 ? (
            <section className="mt-6 rounded-xl border border-amber-400/30 bg-amber-400/10 px-5 py-4">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-200">
                <AlertTriangle size={16} /> Limitations
              </div>
              <ul className="mt-2 space-y-1 text-xs leading-5 text-amber-100/80">
                {data.warnings.map((warning) => (
                  <li key={warning}>- {warning}</li>
                ))}
              </ul>
            </section>
          ) : null}

          {audit ? (
            <section className="card mt-6 p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-white">DevKit audit</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    {audit.hostname ?? "unknown host"} ·{" "}
                    {audit.created_at ? formatDate(audit.created_at) : "unknown time"} ·{" "}
                    {audit.read_only ? "read-only" : "unclassified"}
                  </p>
                </div>
                <span className="inline-flex rounded-full border border-atlas-line px-3 py-1 text-[11px] text-slate-400">
                  {audit.found.length} found / {audit.missing.length} missing
                </span>
              </div>

              <div className="mt-5 grid gap-5 lg:grid-cols-2">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
                    Probes present
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {audit.found.map((name) => (
                      <span
                        key={name}
                        className="rounded-full border border-emerald-400/30 bg-emerald-400/10 px-2.5 py-1 text-[11px] text-emerald-300"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                  <h3 className="mt-5 text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
                    Probes missing on this host
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {audit.missing.map((name) => (
                      <span
                        key={name}
                        className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2.5 py-1 text-[11px] text-slate-400"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
                    Toolchain packages
                  </h3>
                  <table className="mt-2 w-full text-left text-xs">
                    <tbody className="divide-y divide-atlas-line/70">
                      {Object.entries(audit.python_packages).map(([name, version]) => (
                        <tr key={name}>
                          <td className="py-1.5 text-slate-400">{name}</td>
                          <td className="py-1.5 text-right">
                            <span
                              className={
                                version === "missing" ? "text-slate-600" : "text-slate-200"
                              }
                            >
                              {version}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="mt-3 text-[11px] leading-5 text-slate-500">
                    The audit above ran on this Windows host, not on a DevKit. Run
                    scripts/sima/00_audit_devkit.py on the SiMa build host to replace it.
                  </p>
                </div>
              </div>
            </section>
          ) : (
            <div className="mt-6">
              <EmptyState
                title="No DevKit audit found"
                description="Run scripts/sima/00_audit_devkit.py on the SiMa build host, then copy the audit JSON into artifacts/sima/audit."
              />
            </div>
          )}

          <ul className="mt-6 space-y-1 text-xs text-slate-500">
            {data.notes.map((note) => (
              <li key={note}>- {note}</li>
            ))}
          </ul>
        </>
      ) : null}
    </div>
  );
}
