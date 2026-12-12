import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Download, FileText, ShieldCheck } from "lucide-react";

import { api } from "../api/client";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { formatDate, shortHash } from "../lib/format";

const formats = [
  { id: "markdown", label: "Markdown", hint: "Review-friendly summary" },
  { id: "json", label: "JSON", hint: "Machine-readable evidence" },
  { id: "csv", label: "CSV", hint: "Spreadsheet of runs" },
  { id: "html", label: "HTML", hint: "Standalone shareable page" },
] as const;

export default function Reports() {
  const summary = useQuery({ queryKey: ["report-summary"], queryFn: api.reportSummary });

  return (
    <div>
      <PageHeader
        title="Reports"
        description="Export benchmark evidence with provenance and limitations attached. Reports always state whether any measured_hardware result exists."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Benchmark runs"
          value={summary.data?.summary.runs ?? "n/a"}
          hint="Included in exports"
          icon={<FileText size={18} />}
        />
        <StatCard
          label="measured_hardware"
          value={summary.data?.summary.measured_hardware ?? "n/a"}
          hint="Attested on-device runs"
          icon={<ShieldCheck size={18} />}
        />
        <StatCard
          label="MPK artifacts"
          value={summary.data?.summary.mpk_artifacts ?? "n/a"}
          hint="Real compiler outputs"
          icon={<Download size={18} />}
        />
        <StatCard
          label="Evidence digest"
          value={
            summary.data ? (
              <span className="mono text-[13px]">{shortHash(summary.data.evidence_digest, 10)}</span>
            ) : (
              "n/a"
            )
          }
          hint={summary.data ? `Generated ${formatDate(summary.data.generated_at)}` : undefined}
          icon={<ShieldCheck size={18} />}
        />
      </div>

      {summary.isError ? (
        <div className="mt-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
          Unable to load the report summary. Is the backend running?
        </div>
      ) : null}

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.2fr_1fr]">
        <section className="card p-5">
          <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
            Export
          </h2>
          <p className="mt-1 text-2xs text-atlas-faint">
            Each export is also written to <span className="mono">artifacts/reports</span> with the
            evidence digest in the response headers.
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {formats.map((item) => (
              <a
                key={item.id}
                href={api.reportExportUrl(item.id)}
                className="group rounded-card border border-atlas-line bg-atlas-raised p-4 transition hover:border-atlas-accent/40"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[13px] font-semibold text-atlas-fg">{item.label}</span>
                  <Download
                    size={16}
                    className="text-atlas-faint group-hover:text-atlas-accent"
                  />
                </div>
                <p className="mt-1 text-[11px] text-atlas-faint">{item.hint}</p>
              </a>
            ))}
          </div>
          <p className="mono mt-5 break-all rounded-md border border-atlas-line bg-atlas-ink p-3 text-[11px] text-atlas-faint">
            python scripts/reports/export_report.py --format markdown --format json
          </p>
        </section>

        <section className="card p-5">
          <div className="flex items-center gap-2">
            <AlertTriangle size={16} className="text-atlas-warn" />
            <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
              Limitations
            </h2>
          </div>
          <p className="mt-2 text-2xs text-atlas-faint">Repeated in every export.</p>
          <ul className="mt-3 space-y-2 text-2xs leading-5 text-atlas-muted">
            {(summary.data?.limitations ?? ["Loading..."]).map((note) => (
              <li key={note} className="rounded-md border border-atlas-line bg-atlas-raised p-3">
                {note}
              </li>
            ))}
            {summary.data && summary.data.limitations.length === 0 ? (
              <li className="text-atlas-ok">No limitations recorded for this selection.</li>
            ) : null}
          </ul>
        </section>
      </div>
    </div>
  );
}
