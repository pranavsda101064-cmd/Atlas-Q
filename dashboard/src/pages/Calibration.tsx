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
        <div className="mt-6 rounded-card border border-atlas-stop/30 bg-atlas-stop/5 px-4 py-3 text-[13px] text-atlas-stop">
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
                    : "card w-full p-5 text-left transition hover:border-atlas-accent/40"
                }
              >
                <div className="flex items-center justify-between gap-3">
                  <h2 className="text-base font-semibold text-white">{item.name}</h2>
                  <span className="rounded border border-atlas-line bg-atlas-raised px-2.5 py-1 text-[11px] uppercase tracking-label text-atlas-muted">
                    {item.layout} {item.tensor_dtype}
                  </span>
                </div>
                <p className="mt-2 text-2xs leading-5 text-atlas-muted">{item.method}</p>
                <div className="mt-4 grid grid-cols-3 gap-2 text-2xs">
                  <div>
                    <div className="text-atlas-faint">Images</div>
                    <div className="mt-1 text-atlas-fg">{item.image_count}</div>
                  </div>
                  <div>
                    <div className="text-atlas-faint">Defects</div>
                    <div className="mt-1 text-atlas-fg">{item.defect_boxes}</div>
                  </div>
                  <div>
                    <div className="text-atlas-faint">With defects</div>
                    <div className="mt-1 text-atlas-fg">{item.images_with_defects}</div>
                  </div>
                </div>
              </button>
            ))}
          </div>

          {active ? (
            <section className="card p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-white">{active.name}</h2>
                  <p className="mt-1 text-2xs text-atlas-faint">
                    Seed {active.seed} · {active.image_count} images · {active.layout}{" "}
                    {active.tensor_shape.join(" x ")}
                  </p>
                </div>
                <span className="inline-flex items-center gap-2 rounded border border-atlas-line px-3 py-1 text-[11px] text-atlas-muted">
                  <Hash size={12} /> manifest-backed
                </span>
              </div>

              <dl className="mt-5 grid gap-4 text-2xs sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <dt className="text-atlas-faint">Sampling method</dt>
                  <dd className="mt-1 text-atlas-fg">{active.method}</dd>
                </div>
                <div>
                  <dt className="text-atlas-faint">Selection SHA256</dt>
                  <dd className="mono mt-1 break-all text-atlas-muted" title={active.selection_sha256 ?? ""}>
                    {shortHash(active.selection_sha256, 20)}
                  </dd>
                </div>
                <div>
                  <dt className="text-atlas-faint">Tensor SHA256</dt>
                  <dd className="mono mt-1 break-all text-atlas-muted" title={active.tensor_sha256 ?? ""}>
                    {shortHash(active.tensor_sha256, 20)}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-atlas-faint">Manifest</dt>
                  <dd className="mono mt-1 break-all text-atlas-muted">{active.manifest_path}</dd>
                </div>
              </dl>

              <div className="mt-6 border-t border-atlas-line pt-5">
                <h3 className="label text-atlas-muted">
                  Class totals
                </h3>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {Object.entries(classTotals).map(([name, value]) => (
                    <div
                      key={name}
                      className="rounded-card border border-atlas-line bg-atlas-raised p-3"
                    >
                      <div className="text-[11px] text-atlas-faint">{name}</div>
                      <div className="mt-1 text-base font-semibold text-atlas-fg">
                        {asNumber(value)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-5 grid gap-3 text-2xs sm:grid-cols-2">
                <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
                  <div className="text-atlas-faint">Brightness mean / std</div>
                  <div className="mt-1 text-atlas-fg">
                    {asString(statistics.brightness_mean)} / {asString(statistics.brightness_std)}
                  </div>
                </div>
                <div className="rounded-card border border-atlas-line bg-atlas-raised p-4">
                  <div className="text-atlas-faint">Contrast mean</div>
                  <div className="mt-1 text-atlas-fg">{asString(statistics.contrast_mean)}</div>
                </div>
              </div>

              <p className="mt-5 text-2xs leading-5 text-atlas-faint">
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
