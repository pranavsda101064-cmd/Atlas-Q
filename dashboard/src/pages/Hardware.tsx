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
        <div className="rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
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
                    <div className="rounded-xl bg-atlas-line/60 p-2.5 text-atlas-accent">
                      <HardDrive size={18} />
                    </div>
                    <div>
                      <h2 className="text-base font-semibold text-white">{adapter.name}</h2>
                      <p className="mt-1 text-sm text-slate-400">{adapter.description}</p>
                    </div>
                  </div>
                  <ProvenanceBadge value={adapter.provenance} />
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
                  <span
                    className={
                      adapter.available
                        ? "rounded-full border border-emerald-400/30 bg-emerald-400/10 px-2.5 py-1 text-emerald-300"
                        : "rounded-full border border-slate-500/40 bg-slate-500/10 px-2.5 py-1 text-slate-400"
                    }
                  >
                    {adapter.available ? "Available" : "Unavailable"}
                  </span>
                  <span className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2.5 py-1 uppercase tracking-wide text-slate-500">
                    {adapter.kind}
                  </span>
                </div>

                <div className="mt-5 border-t border-atlas-line pt-4">
                  <button
                    type="button"
                    onClick={() => audit.mutate(adapter.name)}
                    disabled={audit.isPending && audit.variables === adapter.name}
                    className="inline-flex items-center gap-2 rounded-lg border border-atlas-line bg-atlas-panel px-3 py-2 text-xs font-semibold text-slate-300 transition hover:border-atlas-accent/40 hover:text-atlas-accent disabled:opacity-60"
                  >
                    <Play size={14} />
                    {audit.isPending && audit.variables === adapter.name
                      ? "Auditing..."
                      : "Run audit"}
                  </button>

                  {result ? (
                    <div className="mt-4 space-y-3">
                      <div className="flex items-center gap-2 text-xs text-slate-400">
                        <ShieldCheck size={14} className="text-atlas-mint" />
                        Audit returned <ProvenanceBadge value={result.provenance} />
                      </div>
                      <pre className="mono max-h-72 overflow-auto rounded-xl border border-atlas-line bg-atlas-ink/70 p-4 text-[11px] leading-5 text-slate-300">
                        {JSON.stringify(result.checks, null, 2)}
                      </pre>
                      {result.notes.length > 0 ? (
                        <ul className="space-y-1 text-xs text-slate-500">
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
