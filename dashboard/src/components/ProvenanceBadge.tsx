import clsx from "clsx";

const styles: Record<string, string> = {
  measured_hardware: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
  measured_desktop: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  simulated: "border-violet-400/30 bg-violet-400/10 text-violet-300",
  mock: "border-amber-400/30 bg-amber-400/10 text-amber-300",
  unavailable: "border-slate-500/40 bg-slate-500/10 text-slate-400",
  unsupported: "border-rose-400/30 bg-rose-400/10 text-rose-300",
};

export function formatProvenance(value: string) {
  return value.replaceAll("_", " ");
}

export function ProvenanceBadge({ value }: { value: string }) {
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide",
        styles[value] ?? styles.unavailable,
      )}
    >
      {formatProvenance(value)}
    </span>
  );
}
