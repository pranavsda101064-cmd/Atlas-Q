import { useQuery } from "@tanstack/react-query";
import { Boxes, FileCheck2, HardDrive } from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { StatCard } from "../components/StatCard";
import { asString, formatBytes, shortHash } from "../lib/format";

export default function Models() {
  const models = useQuery({ queryKey: ["models"], queryFn: api.models });

  const onnxCount = models.data?.filter((model) => model.format === "onnx").length ?? 0;
  const totalBytes = models.data?.reduce((total, model) => total + model.size_bytes, 0) ?? 0;

  return (
    <div>
      <PageHeader
        title="Models"
        description="Registered PyTorch checkpoints and ONNX exports. Hashes, parity evidence, and graph inspection are carried with each artifact."
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Registered artifacts"
          value={models.data?.length ?? 0}
          hint="PyTorch and ONNX files"
          icon={<Boxes size={18} />}
        />
        <StatCard
          label="ONNX exports"
          value={onnxCount}
          hint="Handoff-ready graphs"
          icon={<FileCheck2 size={18} />}
        />
        <StatCard
          label="Artifact size"
          value={formatBytes(totalBytes)}
          hint="Tracked model files"
          icon={<HardDrive size={18} />}
        />
      </div>

      {models.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load model artifacts. Is the backend running?
        </div>
      ) : null}

      {(models.data ?? []).length === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No models registered"
            description="Run the model pipeline and sync the workspace. Committed manifests and hashes populate this registry automatically."
          />
        </div>
      ) : (
        <div className="mt-6 grid gap-5 xl:grid-cols-2">
          {(models.data ?? []).map((model) => {
            const metadata = model.metadata_json;
            const parity = metadata.parity as Record<string, unknown> | undefined;
            const inspection = metadata.inspection as Record<string, unknown> | undefined;
            return (
              <section key={model.id} className="card p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h2 className="text-base font-semibold text-white">{model.name}</h2>
                    <p className="mono mt-1 text-[11px] text-slate-500">{model.id}</p>
                  </div>
                  <ProvenanceBadge value={asString(metadata.provenance, "unavailable")} />
                </div>

                <dl className="mt-5 grid gap-3 text-xs sm:grid-cols-2">
                  <div>
                    <dt className="text-slate-500">Format</dt>
                    <dd className="mt-1 font-medium uppercase text-slate-300">{model.format}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Size</dt>
                    <dd className="mt-1 font-medium text-slate-300">
                      {formatBytes(model.size_bytes)}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-slate-500">SHA256</dt>
                    <dd className="mono mt-1 break-all text-slate-300">
                      {model.sha256 ?? "not recorded"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-slate-500">Path</dt>
                    <dd className="mono mt-1 break-all text-slate-400">{model.path}</dd>
                  </div>
                </dl>

                {model.format === "onnx" ? (
                  <div className="mt-5 grid gap-3 border-t border-atlas-line pt-4 text-xs sm:grid-cols-3">
                    <div>
                      <div className="text-slate-500">Opset</div>
                      <div className="mt-1 text-slate-300">{asString(metadata.opset)}</div>
                    </div>
                    <div>
                      <div className="text-slate-500">Parity max diff</div>
                      <div className="mt-1 text-slate-300">
                        {parity ? asString(parity.max_abs_diff) : "n/a"}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Graph nodes</div>
                      <div className="mt-1 text-slate-300">
                        {inspection ? asString(inspection.node_count) : "n/a"}
                      </div>
                    </div>
                    {parity ? (
                      <div className="sm:col-span-3">
                        <div className="text-slate-500">Parity result</div>
                        <div
                          className={
                            parity.passed
                              ? "mt-1 text-emerald-300"
                              : "mt-1 text-rose-300"
                          }
                        >
                          {parity.passed ? "Passed" : "Failed"} at tolerance{" "}
                          {asString(parity.atol)}
                        </div>
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <div className="mt-5 grid gap-3 border-t border-atlas-line pt-4 text-xs sm:grid-cols-3">
                    <div>
                      <div className="text-slate-500">Epochs</div>
                      <div className="mt-1 text-slate-300">{asString(metadata.epochs)}</div>
                    </div>
                    <div>
                      <div className="text-slate-500">Image size</div>
                      <div className="mt-1 text-slate-300">{asString(metadata.imgsz)}</div>
                    </div>
                    <div>
                      <div className="text-slate-500">Seed</div>
                      <div className="mt-1 text-slate-300">{asString(metadata.seed)}</div>
                    </div>
                  </div>
                )}

                <div className="mt-4 flex flex-wrap gap-2">
                  {model.classes.map((name) => (
                    <span
                      key={name}
                      className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2.5 py-1 text-[11px] text-slate-400"
                    >
                      {name}
                    </span>
                  ))}
                </div>
                <div className="mono mt-4 text-[11px] text-slate-600">
                  hash {shortHash(model.sha256)}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
