import type { ReactNode } from "react";

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="card flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-4 h-9 w-9 rounded-md border border-dashed border-atlas-line-strong" />
      <h3 className="text-[13px] font-medium text-atlas-fg">{title}</h3>
      <p className="mt-1.5 max-w-md text-[13px] leading-5 text-atlas-muted">{description}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}
