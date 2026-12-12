export function formatBytes(value: number | null | undefined) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return `${(value / 1024 ** index).toFixed(1)} ${units[index]}`;
}

export function formatDate(value: string) {
  return new Date(value).toLocaleString();
}

export function formatMs(value: number | null | undefined, digits = 2) {
  if (value === null || value === undefined || !Number.isFinite(value)) return "n/a";
  return `${value.toFixed(digits)} ms`;
}

export function formatNumber(value: number | null | undefined, digits = 1) {
  if (value === null || value === undefined) return "n/a";
  return value.toFixed(digits);
}

export function shortHash(value: string | null | undefined, length = 12) {
  if (!value) return "n/a";
  return `${value.slice(0, length)}...${value.slice(-6)}`;
}

export function asString(value: unknown, fallback = "n/a") {
  if (value === null || value === undefined || value === "") return fallback;
  return String(value);
}

export function asRecord(value: unknown): Record<string, unknown> {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  return {};
}

export function asNumber(value: unknown, fallback = 0) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}
