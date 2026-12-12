import clsx from "clsx";

import type { Job } from "../api/types";

const statusStyles: Record<string, string> = {
  queued: "border-atlas-line-strong text-atlas-muted",
  running: "border-atlas-info/30 text-atlas-info",
  succeeded: "border-atlas-ok/30 text-atlas-ok",
  failed: "border-atlas-stop/30 text-atlas-stop",
  cancelled: "border-atlas-warn/30 text-atlas-warn",
  interrupted: "border-atlas-mock/30 text-atlas-mock",
};

export function JobStatus({ status }: { status: string }) {
  return (
    <span
      className={clsx(
        "inline-flex shrink-0 items-center rounded border px-1.5 py-0.5 label",
        statusStyles[status] ?? statusStyles.queued,
      )}
    >
      {status}
    </span>
  );
}

export function JobProgress({ job }: { job: Job }) {
  return (
    <div className="min-w-[8rem]">
      <div className="mb-1 flex items-center justify-between gap-3 text-2xs text-atlas-muted">
        <span className="truncate">{job.stage}</span>
        <span className="num">{job.progress}%</span>
      </div>
      <div className="h-1 overflow-hidden rounded-full bg-atlas-line">
        <div
          className={clsx(
            "h-full rounded-full transition-all",
            job.status === "failed"
              ? "bg-atlas-stop"
              : job.status === "succeeded"
                ? "bg-atlas-ok"
                : "bg-atlas-accent",
          )}
          style={{ width: `${Math.max(2, job.progress)}%` }}
        />
      </div>
    </div>
  );
}
