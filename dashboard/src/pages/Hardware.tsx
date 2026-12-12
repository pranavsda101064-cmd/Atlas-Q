import { useMutation, useQuery } from "@tanstack/react-query";
import { HardDrive, Play, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { api } from "../api/client";
import type { HardwareAudit } from "../api/types";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";

export default function Hardware() {
  const hardware = useQuery({ queryKey: ["hardware"], queryFn: api.hardware });
  const [audits, setAudits] = useState<Record<string, HardwareAudit>>({});
  const audit = useMutation({
    mutationFn: (name: string) => api.auditHardware(name),
    onSuccess: (result) => setAudits((current) => ({ ...current, [result.adapter]: result })),
  });

  return (
    <div>
      <PageHeader
        title="Hardware"
        description="Inspect local reference adapters and the safe SiMa handoff surfaces. Remote execution is disabled by default and no SSH connection is attempted."
      />

      {hardware.isError ? (
        <div className="rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
          Unable to load hardware adapters. Is the backend running?
        </div>
      ) : null}

      {hardware.data?.length === 0 ? (
        <EmptyState
          title="No adapters"
          description="The backend did not report any hardware adapters."
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {(hardware.data ?? []).map((adapter) => {
            const result = audits[adapter.name];
            return (
              <div key={adapter.name} className="card p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <div className="rounded-card bg-atlas-raised p-2.5 text-atlas-accent">
                      <HardDrive size={18} />
                    </div>
                    <div>
                      <h2 className="text-base font-semibold text-white">{adapter.name}</h2>
                      <p className="mt-1 text-[13px] text-atlas-muted">{adapter.description}</p>
                    </div>
                  </div>
                  <ProvenanceBadge value={adapter.provenance} />
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-3 text-2xs">
                  <span
                    className={
                      adapter.available
                        ? "rounded border border-atlas-ok/30 bg-atlas-ok/5 px-2.5 py-1 text-atlas-ok"
                        : "rounded border border-atlas-line-strong bg-atlas-raised px-2.5 py-1 text-atlas-muted"
                    }
                  >
                    {adapter.available ? "Available" : "Unavailable"}
                  </span>
                  <span className="rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 uppercase tracking-label text-atlas-faint">
                    {adapter.kind}
                  </span>
                </div>

                <div className="mt-5 border-t border-atlas-line pt-4">
                  <button
                    type="button"
                    onClick={() => audit.mutate(adapter.name)}
                    disabled={audit.isPending && audit.variables === adapter.name}
                    className="inline-flex items-center gap-2 rounded-md border border-atlas-line bg-atlas-raised px-3 py-2 text-2xs font-semibold text-atlas-fg transition hover:border-atlas-accent/40 hover:text-atlas-accent disabled:opacity-60"
                  >
                    <Play size={14} />
                    {audit.isPending && audit.variables === adapter.name
                      ? "Auditing..."
                      : "Run audit"}
                  </button>

                  {result ? (
                    <div className="mt-4 space-y-3">
                      <div className="flex items-center gap-2 text-2xs text-atlas-muted">
                        <ShieldCheck size={14} className="text-atlas-mint" />
                        Audit returned <ProvenanceBadge value={result.provenance} />
                      </div>
                      <pre className="mono max-h-72 overflow-auto rounded-card border border-atlas-line bg-atlas-ink p-4 text-[11px] leading-5 text-atlas-fg">
                        {JSON.stringify(result.checks, null, 2)}
                      </pre>
                      {result.notes.length > 0 ? (
                        <ul className="space-y-1 text-2xs text-atlas-faint">
                          {result.notes.map((note) => (
                            <li key={note}>- {note}</li>
                          ))}
                        </ul>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
