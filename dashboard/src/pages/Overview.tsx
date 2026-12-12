import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Cpu,
  Database,
  HardDrive,
  Play,
  RefreshCw,
  Server,
} from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { JobProgress, JobStatus } from "../components/JobProgress";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";

function formatBytes(value: number) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return `${(value / 1024 ** index).toFixed(1)} ${units[index]}`;
}

function formatDate(value: string) {
  return new Date(value).toLocaleString();
}

export default function Overview() {
  const queryClient = useQueryClient();
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const system = useQuery({ queryKey: ["system"], queryFn: api.systemInfo });
  const hardware = useQuery({ queryKey: ["hardware"], queryFn: api.hardware });
  const jobs = useQuery({
    queryKey: ["jobs"],
    queryFn: () => api.jobs(20),
    refetchInterval: 2_000,
  });
  const demo = useMutation({
    mutationFn: api.createDemoJob,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["jobs"] }),
  });

  const availableAdapters = hardware.data?.filter((adapter) => adapter.available).length ?? 0;
  const activeJobs =
    jobs.data?.filter((job) => job.status === "queued" || job.status === "running").length ?? 0;
  const recentJobs = jobs.data ?? [];

  return (
    <div>
      <PageHeader
        title="Overview"
        description="A provenance-first view of the ATLAS-Q laboratory. Desktop measurements are reference data; SiMa results appear only after real hardware evidence is imported."
        actions={
          <button
            type="button"
            onClick={() => demo.mutate()}
            disabled={demo.isPending}
            className="inline-flex items-center gap-2 rounded-card bg-atlas-accent px-4 py-2.5 text-[13px] font-semibold text-atlas-ink transition hover:bg-atlas-accent/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Play size={16} />
            {demo.isPending ? "Starting..." : "Run demo job"}
          </button>
        }
      />

      {(health.isError || system.isError || hardware.isError || jobs.isError) && (
        <div className="mb-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
          Backend request failed. Start the API with <span className="mono">make serve</span> or
          <span className="mono"> atlasq serve</span>.
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Backend"
          value={health.data?.status === "ok" ? "Online" : "Checking"}
          hint={health.data ? `${health.data.app} ${health.data.version}` : "Waiting for API"}
          icon={<Activity size={18} />}
        />
        <StatCard
          label="Hardware adapters"
          value={`${availableAdapters}/${hardware.data?.length ?? 0}`}
          hint="Available adapters in this environment"
          icon={<HardDrive size={18} />}
        />
        <StatCard
          label="Active jobs"
          value={activeJobs}
          hint={`${recentJobs.length} recent jobs`}
          icon={<RefreshCw size={18} />}
        />
        <StatCard
          label="Platform"
          value={system.data?.python ?? "--"}
          hint={system.data?.platform ?? "Loading system information"}
          icon={<Cpu size={18} />}
        />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <section className="card overflow-hidden">
          <div className="flex items-center justify-between border-b border-atlas-line px-5 py-4">
            <div>
              <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
                Recent jobs
              </h2>
              <p className="mt-1 text-2xs text-atlas-faint">Persistent jobs stream from SQLite.</p>
            </div>
            <span className="mono text-2xs text-atlas-faint">{recentJobs.length} total</span>
          </div>
          {recentJobs.length === 0 ? (
            <div className="px-5 py-10">
              <EmptyState
                title="No jobs yet"
                description="Run the demo job to exercise the persistent job system, progress tracking, and cancellation paths."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-atlas-line text-2xs uppercase tracking-label text-atlas-faint">
                  <tr>
                    <th className="px-5 py-3 font-medium">Type</th>
                    <th className="px-5 py-3 font-medium">Status</th>
                    <th className="px-5 py-3 font-medium">Progress</th>
                    <th className="px-5 py-3 font-medium">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-atlas-line/70">
                  {recentJobs.map((job) => (
                    <tr key={job.id} className="hover:bg-atlas-line/20">
                      <td className="px-5 py-4">
                        <div className="font-medium text-atlas-fg">{job.type}</div>
                        <div className="mono text-[11px] text-atlas-faint">{job.id}</div>
                      </td>
                      <td className="px-5 py-4">
                        <JobStatus status={job.status} />
                      </td>
                      <td className="px-5 py-4">
                        <JobProgress job={job} />
                      </td>
                      <td className="whitespace-nowrap px-5 py-4 text-2xs text-atlas-faint">
                        {formatDate(job.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card overflow-hidden">
          <div className="border-b border-atlas-line px-5 py-4">
            <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
              Hardware inventory
            </h2>
            <p className="mt-1 text-2xs text-atlas-faint">
              Adapters are isolated. Remote execution is disabled by default.
            </p>
          </div>
          <div className="space-y-3 p-5">
            {(hardware.data ?? []).map((adapter) => (
              <div
                key={adapter.name}
                className="rounded-card border border-atlas-line bg-atlas-raised p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-[13px] font-semibold text-atlas-fg">{adapter.name}</div>
                    <div className="mt-1 text-2xs text-atlas-faint">{adapter.description}</div>
                  </div>
                  <ProvenanceBadge value={adapter.provenance} />
                </div>
                <div className="mt-3 flex items-center justify-between text-2xs">
                  <span className={adapter.available ? "text-atlas-ok" : "text-atlas-faint"}>
                    {adapter.available ? "Available" : "Unavailable"}
                  </span>
                  <span className="uppercase tracking-label text-atlas-faint">{adapter.kind}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="card p-5">
          <Server className="mb-3 text-atlas-accent" size={18} />
          <div className="text-2xs uppercase tracking-label text-atlas-faint">Data root</div>
          <div className="mono mt-2 break-all text-2xs text-atlas-fg">
            {system.data?.paths.data_root ?? "--"}
          </div>
        </div>
        <div className="card p-5">
          <Database className="mb-3 text-atlas-mint" size={18} />
          <div className="text-2xs uppercase tracking-label text-atlas-faint">Database</div>
          <div className="mono mt-2 break-all text-2xs text-atlas-fg">
            {system.data?.paths.database_url ?? "--"}
          </div>
        </div>
        <div className="card p-5">
          <HardDrive className="mb-3 text-atlas-warn" size={18} />
          <div className="text-2xs uppercase tracking-label text-atlas-faint">Memory</div>
          <div className="mt-2 text-[13px] text-atlas-fg">
            {system.data ? formatBytes(system.data.memory_total_bytes) : "--"}
          </div>
        </div>
        <div className="card p-5">
          <Activity className="mb-3 text-atlas-stop" size={18} />
          <div className="text-2xs uppercase tracking-label text-atlas-faint">SiMa remote</div>
          <div className="mt-2 text-[13px] text-atlas-fg">
            {system.data?.sima_remote_enabled ? "Enabled" : "Disabled"}
          </div>
        </div>
      </div>
    </div>
  );
}
