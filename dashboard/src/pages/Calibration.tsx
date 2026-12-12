import { useQuery } from "@tanstack/react-query";
import { Hash, Images, Layers, SlidersHorizontal } from "lucide-react";
import { useState } from "react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { asNumber, asRecord, asString, shortHash } from "../lib/format";

export default function Calibration() {
  const sets = useQuery({ queryKey: ["calibration"], queryFn: api.calibrationSets });
  const [selected, setSelected] = useState<string | null>(null);

  const data = sets.data ?? [];
  const active = data.find((item) => item.id === selected) ?? data[0];
  const totalImages = data.reduce((total, item) => total + item.image_count, 0);
  const totalDefects = data.reduce((total, item) => total + item.defect_boxes, 0);
  const classTotals = asRecord(active?.manifest_json.class_totals);
  const statistics = asRecord(active?.manifest_json.statistics);

  return (
    <div>
      <PageHeader
        title="Calibration"
        description="Deterministic calibration sets exported as NHWC uint8 tensors for the SiMa toolchain. Images and tensors stay local; manifests and hashes are committed."
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Calibration sets"
          value={data.length}
          hint="Seed 42, 100 images each"
          icon={<SlidersHorizontal size={18} />}
        />
        <StatCard
          label="Calibration images"
          value={totalImages}
          hint="Total sampled training images"
          icon={<Images size={18} />}
        />
        <StatCard
          label="Defect boxes"
          value={totalDefects}
          hint="Across all sets"
          icon={<Layers size={18} />}
        />
      </div>

      {sets.isError ? (
        <div className="mt-6 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
          Unable to load calibration sets. Is the backend running?
        </div>
      ) : null}

      {data.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            title="No calibration sets"
            description="Run make calibration to generate sets A/B/C and their NHWC tensors, then sync the workspace."
          />
        </div>
      ) : (
        <div className="mt-6 grid gap-6 xl:grid-cols-[1.05fr_1.4fr]">
          <div className="space-y-3">
            {data.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelected(item.id)}
                className={
                  item.id === active?.id
                    ? "card w-full border-atlas-accent/50 p-5 text-left ring-1 ring-atlas-accent/30"
                    : "card w-full p-5 text-left transition hover:border-atlas-accent/30"
                }
              >
                <div className="flex items-center justify-between gap-3">
                  <h2 className="text-base font-semibold text-white">{item.name}</h2>
                  <span className="rounded-full border border-atlas-line bg-atlas-ink/50 px-2.5 py-1 text-[11px] uppercase tracking-wide text-slate-400">
                    {item.layout} {item.tensor_dtype}
                  </span>
                </div>
                <p className="mt-2 text-xs leading-5 text-slate-400">{item.method}</p>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                  <div>
                    <div className="text-slate-600">Images</div>
                    <div className="mt-1 text-slate-300">{item.image_count}</div>
                  </div>
                  <div>
                    <div className="text-slate-600">Defects</div>
                    <div className="mt-1 text-slate-300">{item.defect_boxes}</div>
                  </div>
                  <div>
                    <div className="text-slate-600">With defects</div>
                    <div className="mt-1 text-slate-300">{item.images_with_defects}</div>
                  </div>
                </div>
              </button>
            ))}
          </div>

          {active ? (
            <section className="card p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-white">{active.name}</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Seed {active.seed} · {active.image_count} images · {active.layout}{" "}
                    {active.tensor_shape.join(" x ")}
                  </p>
                </div>
                <span className="inline-flex items-center gap-2 rounded-full border border-atlas-line px-3 py-1 text-[11px] text-slate-400">
                  <Hash size={12} /> manifest-backed
                </span>
              </div>

              <dl className="mt-5 grid gap-4 text-xs sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <dt className="text-slate-500">Sampling method</dt>
                  <dd className="mt-1 text-slate-300">{active.method}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Selection SHA256</dt>
                  <dd className="mono mt-1 break-all text-slate-400" title={active.selection_sha256 ?? ""}>
                    {shortHash(active.selection_sha256, 20)}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Tensor SHA256</dt>
                  <dd className="mono mt-1 break-all text-slate-400" title={active.tensor_sha256 ?? ""}>
                    {shortHash(active.tensor_sha256, 20)}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-slate-500">Manifest</dt>
                  <dd className="mono mt-1 break-all text-slate-400">{active.manifest_path}</dd>
                </div>
              </dl>

              <div className="mt-6 border-t border-atlas-line pt-5">
                <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400">
                  Class totals
                </h3>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {Object.entries(classTotals).map(([name, value]) => (
                    <div
                      key={name}
                      className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-3"
                    >
                      <div className="text-[11px] text-slate-500">{name}</div>
                      <div className="mt-1 text-lg font-semibold text-slate-200">
                        {asNumber(value)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-5 grid gap-3 text-xs sm:grid-cols-2">
                <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
                  <div className="text-slate-500">Brightness mean / std</div>
                  <div className="mt-1 text-slate-300">
                    {asString(statistics.brightness_mean)} / {asString(statistics.brightness_std)}
                  </div>
                </div>
                <div className="rounded-xl border border-atlas-line bg-atlas-ink/40 p-4">
                  <div className="text-slate-500">Contrast mean</div>
                  <div className="mt-1 text-slate-300">{asString(statistics.contrast_mean)}</div>
                </div>
              </div>

              <p className="mt-5 text-xs leading-5 text-slate-500">
                Calibration tensors are generated artifacts and are not committed. Regenerate them
                on the SiMa host with the calibration command before compiling.
              </p>
            </section>
          ) : null}
        </div>
      )}
    </div>
  );
}
