import { useQuery } from "@tanstack/react-query";
import { Cpu, Database, FolderTree, Package, ShieldOff, ShieldCheck } from "lucide-react";

import { api } from "../api/client";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asString, formatBytes } from "../lib/format";

export default function Settings() {
  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const versions = useQuery({ queryKey: ["versions"], queryFn: api.versions });

  const data = settings.data;
  const remoteEnabled = data?.remote_execution.sima_remote_enabled ?? false;
  const packages = versions.data?.packages ?? {};

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Runtime paths, safety switches, and the version inventory of the optional toolchain. Read-only: these values come from the backend configuration, not from the browser."
      />

      {settings.isError || versions.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load settings. Is the backend running?
        </div>
      ) : null}

      {data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Environment"
              value={data.environment}
              hint={`ATLAS-Q ${data.version}`}
              icon={<Cpu size={18} />}
            />
            <StatCard
              label="Database"
              value={data.database_kind}
              hint={data.paths.database_url}
              icon={<Database size={18} />}
            />
            <StatCard
              label="Memory"
              value={formatBytes(data.memory_total_bytes)}
              hint={`${data.cpu_count} logical CPUs`}
              icon={<FolderTree size={18} />}
            />
            <StatCard
              label="Remote execution"
              value={remoteEnabled ? "Enabled" : "Disabled"}
              hint="SiMa SSH adapter"
              icon={remoteEnabled ? <ShieldOff size={18} /> : <ShieldCheck size={18} />}
            />
          </div>

          <div className="mt-6 grid gap-6 xl:grid-cols-2">
            <section className="card p-6">
              <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Paths
              </h2>
              <dl className="mt-4 space-y-3 text-xs">
                {[
                  { label: "Data root", value: data.paths.data_root },
                  { label: "Artifact root", value: data.paths.artifact_root },
                  { label: "Database URL", value: data.paths.database_url },
                ].map((item) => (
                  <div key={item.label}>
                    <dt className="text-slate-500">{item.label}</dt>
                    <dd className="mono mt-1 break-all text-slate-300">{item.value}</dd>
                  </div>
                ))}
              </dl>

              <h2 className="mt-6 text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Defaults
              </h2>
              <dl className="mt-4 grid gap-3 text-xs sm:grid-cols-2">
                <div>
                  <dt className="text-slate-500">Page size</dt>
                  <dd className="mt-1 text-slate-300">{data.defaults.default_page_size}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Sync on startup</dt>
                  <dd className="mt-1 text-slate-300">
                    {data.defaults.sync_on_startup ? "enabled" : "disabled"}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-slate-500">CORS origins</dt>
                  <dd className="mt-1 text-slate-300">{data.defaults.cors_origins}</dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-slate-500">DevKit host</dt>
                  <dd className="mt-1 text-slate-300">
                    {asString(data.remote_execution.sima_devkit_host, "not configured")}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-slate-500">SSH key</dt>
                  <dd className="mt-1 text-slate-300">
                    {asString(data.remote_execution.sima_ssh_key, "not set")}
                  </dd>
                </div>
              </dl>
              <p className="mt-4 text-[11px] leading-5 text-slate-500">
                Secrets are never sent to the browser. A configured key is reported as set, never
                echoed back.
              </p>
            </section>

            <div className="space-y-6">
              <section className="card p-6">
                <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                  Hardware adapters
                </h2>
                <ul className="mt-4 divide-y divide-atlas-line/70 text-xs">
                  {data.hardware.map((adapter) => (
                    <li
                      key={adapter.name}
                      className="flex items-center justify-between gap-3 py-2.5"
                    >
                      <div>
                        <div className="mono text-slate-200">{adapter.name}</div>
                        <div className="mt-0.5 text-[11px] text-slate-500">
                          {adapter.available ? "available" : "unavailable"}
                        </div>
                      </div>
                      <ProvenanceBadge value={adapter.provenance} />
                    </li>
                  ))}
                </ul>
              </section>

              <section className="card p-6">
                <div className="flex items-center justify-between gap-3">
                  <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                    Toolchain versions
                  </h2>
                  <Package size={16} className="text-slate-600" />
                </div>
                <ul className="mt-4 divide-y divide-atlas-line/70 text-xs">
                  {Object.entries(packages).map(([name, version]) => (
                    <li key={name} className="flex items-center justify-between gap-3 py-2">
                      <span className="mono text-slate-300">{name}</span>
                      <span className={version ? "text-slate-200" : "text-slate-600"}>
                        {version ?? "not installed"}
                      </span>
                    </li>
                  ))}
                </ul>
                {versions.data?.missing.length ? (
                  <p className="mt-4 text-[11px] leading-5 text-slate-500">
                    Missing SiMa packages ({versions.data.missing.join(", ")}) are expected off the
                    DevKit. They are reported, not faked.
                  </p>
                ) : null}
              </section>
            </div>
          </div>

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
