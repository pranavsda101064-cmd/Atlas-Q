import clsx from "clsx";

// Desaturated so provenance reads as a status, not decoration.
const styles: Record<string, string> = {
  measured_hardware: "border-atlas-ok/30 text-atlas-ok",
  measured_desktop: "border-atlas-info/30 text-atlas-info",
  simulated: "border-atlas-mock/30 text-atlas-mock",
  mock: "border-atlas-warn/30 text-atlas-warn",
  unavailable: "border-atlas-line-strong text-atlas-faint",
  unsupported: "border-atlas-stop/30 text-atlas-stop",
};

export function formatProvenance(value: string) {
  return value.replaceAll("_", " ");
}

export function ProvenanceBadge({ value }: { value: string }) {
  return (
    <span
      className={clsx(
        "inline-flex shrink-0 items-center rounded border px-1.5 py-0.5 label",
        styles[value] ?? styles.unavailable,
      )}
    >
      {formatProvenance(value)}
    </span>
  );
}
