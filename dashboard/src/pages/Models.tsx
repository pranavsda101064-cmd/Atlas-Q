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
        <div className="mt-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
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
                    <p className="mono mt-1 text-[11px] text-atlas-faint">{model.id}</p>
                  </div>
                  <ProvenanceBadge value={asString(metadata.provenance, "unavailable")} />
                </div>

                <dl className="mt-5 grid gap-3 text-2xs sm:grid-cols-2">
                  <div>
                    <dt className="text-atlas-faint">Format</dt>
                    <dd className="mt-1 font-medium uppercase text-atlas-fg">{model.format}</dd>
                  </div>
                  <div>
                    <dt className="text-atlas-faint">Size</dt>
                    <dd className="mt-1 font-medium text-atlas-fg">
                      {formatBytes(model.size_bytes)}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-atlas-faint">SHA256</dt>
                    <dd className="mono mt-1 break-all text-atlas-fg">
                      {model.sha256 ?? "not recorded"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-atlas-faint">Path</dt>
                    <dd className="mono mt-1 break-all text-atlas-muted">{model.path}</dd>
                  </div>
                </dl>

                {model.format === "onnx" ? (
                  <div className="mt-5 grid gap-3 border-t border-atlas-line pt-4 text-2xs sm:grid-cols-3">
                    <div>
                      <div className="text-atlas-faint">Opset</div>
                      <div className="mt-1 text-atlas-fg">{asString(metadata.opset)}</div>
                    </div>
                    <div>
                      <div className="text-atlas-faint">Parity max diff</div>
                      <div className="mt-1 text-atlas-fg">
                        {parity ? asString(parity.max_abs_diff) : "n/a"}
                      </div>
                    </div>
                    <div>
                      <div className="text-atlas-faint">Graph nodes</div>
                      <div className="mt-1 text-atlas-fg">
                        {inspection ? asString(inspection.node_count) : "n/a"}
                      </div>
                    </div>
                    {parity ? (
                      <div className="sm:col-span-3">
                        <div className="text-atlas-faint">Parity result</div>
                        <div
                          className={
                            parity.passed
                              ? "mt-1 text-atlas-ok"
                              : "mt-1 text-atlas-stop"
                          }
                        >
                          {parity.passed ? "Passed" : "Failed"} at tolerance{" "}
                          {asString(parity.atol)}
                        </div>
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <div className="mt-5 grid gap-3 border-t border-atlas-line pt-4 text-2xs sm:grid-cols-3">
                    <div>
                      <div className="text-atlas-faint">Epochs</div>
                      <div className="mt-1 text-atlas-fg">{asString(metadata.epochs)}</div>
                    </div>
                    <div>
                      <div className="text-atlas-faint">Image size</div>
                      <div className="mt-1 text-atlas-fg">{asString(metadata.imgsz)}</div>
                    </div>
                    <div>
                      <div className="text-atlas-faint">Seed</div>
                      <div className="mt-1 text-atlas-fg">{asString(metadata.seed)}</div>
                    </div>
                  </div>
                )}

                <div className="mt-4 flex flex-wrap gap-2">
                  {model.classes.map((name) => (
                    <span
                      key={name}
                      className="rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 text-[11px] text-atlas-muted"
                    >
                      {name}
                    </span>
                  ))}
                </div>
                <div className="mono mt-4 text-[11px] text-atlas-faint">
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
