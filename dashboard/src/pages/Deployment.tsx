import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, HardDriveDownload, Rocket, ShieldQuestion } from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { formatDate } from "../lib/format";

const STATUS_STYLES: Record<string, string> = {
  done: "border-atlas-ok/30 bg-atlas-ok/5 text-atlas-ok",
  done_read_only: "border-atlas-info/30 bg-atlas-info/5 text-atlas-info",
  prepared: "border-atlas-info/30 bg-atlas-info/5 text-atlas-info",
  requested_no_mpk: "border-atlas-warn/30 bg-atlas-warn/5 text-atlas-warn",
  produced: "border-atlas-ok/30 bg-atlas-ok/5 text-atlas-ok",
  measured_on_hardware: "border-atlas-ok/30 bg-atlas-ok/5 text-atlas-ok",
  not_performed: "border-atlas-line-strong bg-atlas-raised text-atlas-muted",
  no_hardware_evidence: "border-atlas-line-strong bg-atlas-raised text-atlas-muted",
  missing: "border-atlas-stop/30 bg-atlas-stop/5 text-atlas-stop",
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
        <div className="mt-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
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
              <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
                Handoff checklist
              </h2>
              <p className="mt-1 text-2xs text-atlas-faint">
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
                    <div className="text-[13px] text-atlas-fg">{step.step}</div>
                    {step.evidence ? (
                      <div className="mono mt-0.5 text-[11px] text-atlas-faint">{step.evidence}</div>
                    ) : null}
                  </div>
                  <span
                    className={`inline-flex rounded border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-label ${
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
            <section className="mt-6 rounded-card border border-atlas-warn/30 bg-atlas-warn/5 px-5 py-4">
              <div className="flex items-center gap-2 text-[13px] font-semibold text-atlas-warn">
                <AlertTriangle size={16} /> Limitations
              </div>
              <ul className="mt-2 space-y-1 text-2xs leading-5 text-atlas-warn/80">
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
                  <h2 className="text-base font-semibold text-white">DevKit audit</h2>
                  <p className="mt-1 text-2xs text-atlas-faint">
                    {audit.hostname ?? "unknown host"} ·{" "}
                    {audit.created_at ? formatDate(audit.created_at) : "unknown time"} ·{" "}
                    {audit.read_only ? "read-only" : "unclassified"}
                  </p>
                </div>
                <span className="inline-flex rounded border border-atlas-line px-3 py-1 text-[11px] text-atlas-muted">
                  {audit.found.length} found / {audit.missing.length} missing
                </span>
              </div>

              <div className="mt-5 grid gap-5 lg:grid-cols-2">
                <div>
                  <h3 className="label text-atlas-faint">
                    Probes present
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {audit.found.map((name) => (
                      <span
                        key={name}
                        className="rounded border border-atlas-ok/30 bg-atlas-ok/5 px-2.5 py-1 text-[11px] text-atlas-ok"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                  <h3 className="mt-5 label text-atlas-faint">
                    Probes missing on this host
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {audit.missing.map((name) => (
                      <span
                        key={name}
                        className="rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 text-[11px] text-atlas-muted"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="label text-atlas-faint">
                    Toolchain packages
                  </h3>
                  <table className="mt-2 w-full text-left text-2xs">
                    <tbody className="divide-y divide-atlas-line/70">
                      {Object.entries(audit.python_packages).map(([name, version]) => (
                        <tr key={name}>
                          <td className="py-1.5 text-atlas-muted">{name}</td>
                          <td className="py-1.5 text-right">
                            <span
                              className={
                                version === "missing" ? "text-atlas-faint" : "text-atlas-fg"
                              }
                            >
                              {version}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="mt-3 text-[11px] leading-5 text-atlas-faint">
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

          <ul className="mt-6 space-y-1 text-2xs text-atlas-faint">
            {data.notes.map((note) => (
              <li key={note}>- {note}</li>
            ))}
          </ul>
        </>
      ) : null}
    </div>
  );
}
