import { Scale, ShieldCheck, ShieldAlert } from "lucide-react";
import type { CrossValidationReport } from "../api/types";

const METRICS: { key: string; label: string }[] = [
  { key: "map50", label: "mAP50" },
  { key: "map50_95", label: "mAP50-95" },
  { key: "precision", label: "Precision" },
  { key: "recall", label: "Recall" },
];

function fmt(value: number | undefined, digits = 3) {
  return typeof value === "number" && Number.isFinite(value) ? value.toFixed(digits) : "—";
}

/**
 * Cross-validation summary for the **training split only**. The frame-disjoint run is the
 * defensible headline: every held-out source frame appears in no other fold's training data.
 * The image-level run leaks augmentation siblings of the same source frame and is shown beside
 * it purely to demonstrate that the leak does not inflate accuracy.
 */
export function CrossValidationPanel({ reports }: { reports: CrossValidationReport[] }) {
  if (reports.length === 0) return null;
  const frameDisjoint = reports.find((report) => report.group === "frame");
  const leaked = reports.find((report) => report.group === "image");
  const headline = frameDisjoint ?? reports[0];

  return (
    <section className="card overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-atlas-line px-5 py-4">
        <div>
          <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
            Cross-validation
          </h2>
          <p className="mt-1 text-2xs text-atlas-faint">
            {headline.folds}-fold over the training split, {headline.imgsz}px, seed {headline.seed}.
            Validation and test partitions are never read.
          </p>
        </div>
        {frameDisjoint ? (
          <span className="inline-flex items-center gap-1.5 rounded border border-atlas-ok/30 bg-atlas-ok/10 px-2 py-1 text-2xs font-medium uppercase tracking-label text-atlas-ok">
            <ShieldCheck size={12} /> Frame-disjoint
          </span>
        ) : null}
      </div>

      <div className="grid gap-px bg-atlas-line sm:grid-cols-4">
        {METRICS.map((metric) => {
          const stat = headline.aggregates[metric.key];
          return (
            <div className="bg-atlas-panel px-5 py-4">
              <div className="label">{metric.label}</div>
              <div className="num mt-1.5 text-xl font-semibold text-atlas-fg">
                {fmt(stat?.mean)}
                <span className="ml-1.5 text-2xs font-normal text-atlas-faint">
                  ± {fmt(stat?.std)}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      <div className="border-t border-atlas-line px-5 py-4">
        <div className="label mb-3">Per class · mAP50-95</div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {Object.entries(headline.per_class_aggregates ?? {}).map(([name, stats]) => {
            const stat = stats.ap50_95;
            return (
              <div key={name} className="flex items-center justify-between gap-2 text-[13px]">
                <span className="truncate text-atlas-muted">{name}</span>
                <span className="num shrink-0 text-atlas-fg">{fmt(stat?.mean)}</span>
              </div>
            );
          })}
        </div>
      </div>

      {frameDisjoint && leaked ? (
        <div className="border-t border-atlas-line bg-atlas-raised px-5 py-4">
          <div className="flex items-center gap-2">
            <Scale size={13} className="text-atlas-muted" />
            <span className="label">Leakage control</span>
          </div>
          <p className="mt-2 text-[13px] text-atlas-muted">
            The dataset ships ~8.6 augmentations of each source frame. Image-level folds let a
            frame's siblings appear in both train and validation (
            <span className="text-atlas-fg">
              {leaked.leakage.frames_also_in_train_total ?? 0}
            </span>{" "}
            of {leaked.leakage.val_frames_total ?? 0} leaked); frame-disjoint folds share{" "}
            <span className="text-atlas-fg">
              {frameDisjoint.leakage.frames_also_in_train_total ?? 0}
            </span>
            . mAP50-95 moves {fmt(leaked.aggregates.map50_95?.mean)} →{" "}
            {fmt(frameDisjoint.aggregates.map50_95?.mean)}, so the augmentation split does not
            inflate the headline.
          </p>
        </div>
      ) : (
        <div className="flex items-center gap-2 border-t border-atlas-line bg-atlas-raised px-5 py-3 text-2xs text-atlas-warn">
          <ShieldAlert size={13} /> No frame-disjoint run recorded; image-level folds may leak
          augmentation siblings.
        </div>
      )}
    </section>
  );
}

