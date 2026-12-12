import { useQuery } from "@tanstack/react-query";
import { Activity, GraduationCap, Layers, Timer } from "lucide-react";
import { useState } from "react";

import { api } from "../api/client";
import type { TrainingEvaluation, TrainingRun } from "../api/types";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asString, formatDate, formatMs, formatNumber, shortHash } from "../lib/format";

const METRIC_KEYS: { key: string; label: string }[] = [
  { key: "metrics/precision(B)", label: "Precision" },
  { key: "metrics/recall(B)", label: "Recall" },
  { key: "metrics/mAP50(B)", label: "mAP50" },
  { key: "metrics/mAP50-95(B)", label: "mAP50-95" },
];

function evaluationLabel(path: string) {
  const name = path.split(/[\\/]/).pop() ?? path;
  if (name.includes("onnx")) return "ONNX Runtime CPU";
  return "PyTorch";
}

function duration(seconds: number | null | undefined) {
  if (!seconds || !Number.isFinite(seconds)) return "n/a";
  const minutes = Math.floor(seconds / 60);
  return `${minutes}m ${Math.round(seconds % 60)}s`;
}

export default function Training() {
  const training = useQuery({ queryKey: ["training"], queryFn: api.training });
  const [selected, setSelected] = useState<string | null>(null);

  const data = training.data;
  const runs = data?.runs ?? [];
  const evaluations = data?.evaluations ?? [];
  const run = runs.find((item) => item.name === selected) ?? runs[0];

  return (
    <div>
      <PageHeader
        title="Training"
        description="Read-only index of the YOLOv8n runs and evaluation metrics that exist on this workstation. Nothing here is trained, retried, or filled in after the fact."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Training runs"
          value={runs.length}
          hint="Local runs/detect directories"
          icon={<GraduationCap size={18} />}
        />
        <StatCard
          label="Epochs completed"
          value={runs.reduce((total, item) => total + item.epochs_completed, 0)}
          hint="Sum across runs"
          icon={<Layers size={18} />}
        />
        <StatCard
          label="Train time"
          value={duration(run?.train_seconds)}
          hint="Latest run wall clock"
          icon={<Timer size={18} />}
        />
        <StatCard
          label="Evaluations"
          value={evaluations.length}
          hint="PyTorch and ONNX test splits"
          icon={<Activity size={18} />}
        />
      </div>

      {training.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load training evidence. Is the backend running?
        </div>
      ) : null}

      {runs.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No training runs found"
            description={`Looked in ${data?.run_root ?? "runs/detect"}. Train with scripts/training/train_faultseg.py and the run appears here automatically.`}
          />
        </div>
      ) : (
        <>
          <div className="mt-6 grid gap-6 xl:grid-cols-[1fr_1.5fr]">
            <div className="space-y-3">
              {runs.map((item) => (
                <button
                  key={item.path}
                  type="button"
                  onClick={() => setSelected(item.name)}
                  className={
                    item.name === run?.name
                      ? "card w-full border-atlas-accent/50 p-5 text-left ring-1 ring-atlas-accent/30"
                      : "card w-full p-5 text-left transition hover:border-atlas-accent/30"
                  }
                >
                  <div className="flex items-center justify-between gap-3">
                    <h2 className="text-base font-semibold text-white">{item.name}</h2>
                    <ProvenanceBadge value={item.provenance} />
                  </div>
                  <p className="mt-2 text-xs leading-5 text-slate-400">
                    {item.epochs_completed} epochs · {duration(item.train_seconds)} ·{" "}
                    {formatDate(item.created_at)}
                  </p>
                  <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <div className="text-slate-600">Best mAP50-95</div>
                      <div className="mt-1 text-slate-300">
                        {formatNumber(item.best_epoch?.map50_95, 4)}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-600">Best epoch</div>
                      <div className="mt-1 text-slate-300">
                        {item.best_epoch?.epoch !== undefined
                          ? `${item.best_epoch.epoch} / ${item.epochs_completed}`
                          : "n/a"}
                      </div>
                    </div>
                  </div>
                </button>
              ))}
            </div>

            {run ? <RunDetail run={run} /> : null}
          </div>

          <section className="card mt-6 overflow-hidden">
            <div className="border-b border-atlas-line px-5 py-4">
              <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
                Test split evaluation
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Same checkpoint measured twice: once in PyTorch, once after ONNX export. The gap
                between them is the export cost, not model error.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-atlas-line text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-3 font-medium">Runtime</th>
                    {METRIC_KEYS.map((metric) => (
                      <th key={metric.key} className="px-5 py-3 font-medium">
                        {metric.label}
                      </th>
                    ))}
                    <th className="px-5 py-3 font-medium">Inference</th>
                    <th className="px-5 py-3 font-medium">Reported</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-atlas-line/70">
                  {evaluations.length === 0 ? (
                    <tr>
                      <td className="px-5 py-4 text-xs text-slate-500" colSpan={7}>
                        No evaluation metrics found.
                      </td>
                    </tr>
                  ) : (
                    evaluations.map((evaluation) => (
                      <tr key={evaluation.path} className="hover:bg-atlas-line/20">
                        <td className="px-5 py-3 text-xs font-medium text-slate-200">
                          {evaluationLabel(evaluation.path)}
                        </td>
                        {METRIC_KEYS.map((metric) => (
                          <td key={metric.key} className="px-5 py-3 text-xs text-slate-300">
                            {formatNumber(evaluation.results[metric.key], 4)}
                          </td>
                        ))}
                        <td className="px-5 py-3 text-xs text-slate-300">
                          {formatMs(evaluation.speed_ms.inference)}
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-500">
                          {evaluation.created_at ? formatDate(evaluation.created_at) : "n/a"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
            {evaluations[0]?.absent_classes.length ? (
              <p className="border-t border-atlas-line px-5 py-3 text-xs text-slate-500">
                Not scored (no instances in the test split):{" "}
                {evaluations[0].absent_classes.join(", ")}. Those AP values are not zero, they are
                undefined.
              </p>
            ) : null}
          </section>

          {evaluations.length > 0 ? (
            <div className="mt-6 grid gap-6 xl:grid-cols-2">
              {evaluations.map((evaluation) => (
                <ConfusionMatrix key={evaluation.path} evaluation={evaluation} />
              ))}
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}

function RunDetail({ run }: { run: TrainingRun }) {
  const hyperparams = [
    { label: "Base model", value: run.base_model },
    { label: "Dataset", value: run.dataset?.split(/[\\/]/).pop() },
    { label: "Image size", value: run.imgsz ? `${run.imgsz}` : null },
    { label: "Batch", value: run.batch ? `${run.batch}` : null },
    { label: "Seed", value: run.seed !== null ? `${run.seed}` : null },
    { label: "Device", value: run.device },
    { label: "Optimizer", value: run.optimizer },
  ];

  return (
    <section className="card p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-white">{run.name}</h2>
          <p className="mt-1 text-xs text-slate-500">{run.path}</p>
        </div>
        <ProvenanceBadge value={run.provenance} />
      </div>

      <dl className="mt-5 grid gap-3 text-xs sm:grid-cols-2">
        {hyperparams.map((item) => (
          <div key={item.label}>
            <dt className="text-slate-500">{item.label}</dt>
            <dd className="mt-1 text-slate-300">{asString(item.value)}</dd>
          </div>
        ))}
        <div className="sm:col-span-2">
          <dt className="text-slate-500">Checkpoint SHA256</dt>
          <dd className="mono mt-1 break-all text-slate-300">
            {run.weights?.sha256 ?? "not found"}
          </dd>
        </div>
      </dl>

      <p className="mt-4 rounded-xl border border-atlas-line bg-atlas-ink/40 px-4 py-3 text-xs leading-5 text-slate-400">
        {run.note}
      </p>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        {run.plots.map((plot) => (
          <figure key={plot.name} className="overflow-hidden rounded-xl border border-atlas-line">
            <img
              src={api.trainingPlotUrl(1, Math.max(run.epochs_completed, 1))}
              alt={plot.name}
              className="w-full bg-white"
              loading="lazy"
            />
            <figcaption className="border-t border-atlas-line px-3 py-2 text-[11px] text-slate-500">
              {plot.name}
            </figcaption>
          </figure>
        ))}
      </div>
    </section>
  );
}

function ConfusionMatrix({ evaluation }: { evaluation: TrainingEvaluation }) {
  const matrix = evaluation.confusion_matrix ?? [];
  const labels = [...evaluation.present_classes, "background"];
  const max = Math.max(1, ...matrix.flat());

  return (
    <section className="card p-5">
      <h3 className="text-sm font-semibold uppercase tracking-[0.16em] text-slate-300">
        {evaluationLabel(evaluation.path)} confusion matrix
      </h3>
      <p className="mt-1 text-xs text-slate-500">
        Rows are ground truth, columns are predictions, at the validation confidence threshold.
      </p>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-[11px]">
          <thead>
            <tr>
              <th className="px-2 py-1 font-medium text-slate-600">true \ pred</th>
              {labels.map((label) => (
                <th key={label} className="px-2 py-1 font-medium text-slate-500">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, rowIndex) => (
              <tr key={labels[rowIndex] ?? rowIndex}>
                <td className="px-2 py-1 font-medium text-slate-500">
                  {labels[rowIndex] ?? rowIndex}
                </td>
                {row.map((value, columnIndex) => (
                  <td
                    key={columnIndex}
                    className="px-2 py-1 text-center text-slate-200"
                    style={{
                      backgroundColor: `rgba(56, 189, 248, ${(value / max) * 0.45})`,
                    }}
                  >
                    {value === 0 ? "·" : value}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-slate-500">
        {Object.entries(evaluation.per_class).map(([name, score]) => (
          <span key={name} className="rounded-full border border-atlas-line px-2.5 py-1">
            {name}: mAP50-95 {formatNumber(score.ap50_95, 3)}
          </span>
        ))}
        <span className="rounded-full border border-atlas-line px-2.5 py-1">
          weights {shortHash(evaluation.weights_sha256)}
        </span>
      </div>
    </section>
  );
}
