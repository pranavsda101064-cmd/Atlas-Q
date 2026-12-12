import type { ReactNode } from "react";

export function StatCard({
  label,
  value,
  hint,
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  icon?: ReactNode;
}) {
  return (
    <div className="card px-4 py-3.5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="label">{label}</p>
          <div className="num mt-2 truncate text-xl font-medium tracking-tight text-atlas-fg">
            {value}
          </div>
          {hint ? <p className="mt-1.5 text-2xs leading-4 text-atlas-faint">{hint}</p> : null}
        </div>
        {icon ? <div className="shrink-0 text-atlas-faint">{icon}</div> : null}
      </div>
    </div>
  );
}
