import clsx from "clsx";

import type { Job } from "../api/types";

const statusStyles: Record<string, string> = {
  queued: "border-slate-500/40 bg-slate-500/10 text-slate-300",
  running: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  succeeded: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
  failed: "border-rose-400/30 bg-rose-400/10 text-rose-300",
  cancelled: "border-amber-400/30 bg-amber-400/10 text-amber-300",
  interrupted: "border-violet-400/30 bg-violet-400/10 text-violet-300",
};

export function JobStatus({ status }: { status: string }) {
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide",
        statusStyles[status] ?? statusStyles.queued,
      )}
    >
      {status}
    </span>
  );
}

export function JobProgress({ job }: { job: Job }) {
  return (
    <div className="min-w-[9rem]">
      <div className="mb-1 flex items-center justify-between gap-3 text-xs text-slate-400">
        <span className="truncate">{job.stage}</span>
        <span className="mono">{job.progress}%</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-atlas-line">
        <div
          className={clsx(
            "h-full rounded-full transition-all",
            job.status === "failed"
              ? "bg-rose-400"
              : job.status === "succeeded"
                ? "bg-emerald-400"
                : "bg-atlas-accent",
          )}
          style={{ width: `${Math.max(2, job.progress)}%` }}
        />
      </div>
    </div>
  );
}
