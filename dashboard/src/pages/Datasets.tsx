import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";

import { api } from "../api/client";
import type { DatasetCreate } from "../api/types";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

const initialForm = {
  name: "",
  version: "v1",
  source_uri: "",
  license: "",
  classes: "",
  image_count: "0",
};

export default function Datasets() {
  const queryClient = useQueryClient();
  const datasets = useQuery({ queryKey: ["datasets"], queryFn: api.datasets });
  const [form, setForm] = useState(initialForm);
  const create = useMutation({
    mutationFn: (payload: DatasetCreate) => api.createDataset(payload),
    onSuccess: () => {
      setForm(initialForm);
      queryClient.invalidateQueries({ queryKey: ["datasets"] });
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const classes = form.classes
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
    create.mutate({
      name: form.name,
      version: form.version,
      source_uri: form.source_uri,
      license: form.license || null,
      classes,
      class_count: classes.length,
      image_count: Number.parseInt(form.image_count, 10) || 0,
      manifest: { source: "manual-registration" },
    });
  }

  return (
    <div>
      <PageHeader
        title="Datasets"
        description="Register dataset manifests and class maps. FaultSeg is the first open training dataset; BogieSeg remains restricted."
      />

      <div className="grid gap-6 xl:grid-cols-[1fr_1.35fr]">
        <form onSubmit={submit} className="card p-5">
          <div className="mb-4 flex items-center gap-2 text-[13px] font-semibold text-atlas-fg">
            <Plus size={16} className="text-atlas-accent" />
            Register dataset
          </div>
          <div className="space-y-4">
            <label className="block">
              <span className="mb-1.5 block label text-atlas-faint">
                Name
              </span>
              <input
                required
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
                placeholder="faultseg"
                className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none transition placeholder:text-atlas-faint focus:border-atlas-accent/60"
              />
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="mb-1.5 block label text-atlas-faint">
                  Version
                </span>
                <input
                  value={form.version}
                  onChange={(event) => setForm({ ...form, version: event.target.value })}
                  className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none focus:border-atlas-accent/60"
                />
              </label>
              <label className="block">
                <span className="mb-1.5 block label text-atlas-faint">
                  Images
                </span>
                <input
                  type="number"
                  min={0}
                  value={form.image_count}
                  onChange={(event) => setForm({ ...form, image_count: event.target.value })}
                  className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none focus:border-atlas-accent/60"
                />
              </label>
            </div>
            <label className="block">
              <span className="mb-1.5 block label text-atlas-faint">
                Source URI
              </span>
              <input
                value={form.source_uri}
                onChange={(event) => setForm({ ...form, source_uri: event.target.value })}
                placeholder="https://zenodo.org/records/13162335"
                className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none placeholder:text-atlas-faint focus:border-atlas-accent/60"
              />
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="mb-1.5 block label text-atlas-faint">
                  License
                </span>
                <input
                  value={form.license}
                  onChange={(event) => setForm({ ...form, license: event.target.value })}
                  placeholder="CC BY 4.0"
                  className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none placeholder:text-atlas-faint focus:border-atlas-accent/60"
                />
              </label>
              <label className="block">
                <span className="mb-1.5 block label text-atlas-faint">
                  Classes
                </span>
                <input
                  value={form.classes}
                  onChange={(event) => setForm({ ...form, classes: event.target.value })}
                  placeholder="Wheel, Shelling, ..."
                  className="w-full rounded-card border border-atlas-line bg-atlas-ink px-3.5 py-2.5 text-[13px] text-atlas-fg outline-none placeholder:text-atlas-faint focus:border-atlas-accent/60"
                />
              </label>
            </div>
            {create.isError ? (
              <div className="rounded-md border border-atlas-stop/30 bg-atlas-stop/5 px-3 py-2 text-2xs text-atlas-stop">
                {create.error.message}
              </div>
            ) : null}
            <button
              type="submit"
              disabled={create.isPending}
              className="inline-flex w-full items-center justify-center gap-2 rounded-card bg-atlas-accent px-4 py-2.5 text-[13px] font-semibold text-atlas-ink transition hover:bg-atlas-accent/90 disabled:opacity-60"
            >
              <Database size={16} />
              {create.isPending ? "Registering..." : "Register dataset"}
            </button>
          </div>
        </form>

        <section className="card overflow-hidden">
          <div className="border-b border-atlas-line px-5 py-4">
            <h2 className="text-[13px] font-semibold uppercase tracking-label text-atlas-fg">
              Registered datasets
            </h2>
            <p className="mt-1 text-2xs text-atlas-faint">
              Manifest hashes and splits will be populated by the dataset pipeline.
            </p>
          </div>
          {(datasets.data ?? []).length === 0 ? (
            <div className="p-5">
              <EmptyState
                title="No datasets registered"
                description="Register FaultSeg or another dataset to begin building experiments."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-atlas-line text-2xs uppercase tracking-label text-atlas-faint">
                  <tr>
                    <th className="px-5 py-3 font-medium">Dataset</th>
                    <th className="px-5 py-3 font-medium">Classes</th>
                    <th className="px-5 py-3 font-medium">Images</th>
                    <th className="px-5 py-3 font-medium">License</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-atlas-line/70">
                  {(datasets.data ?? []).map((dataset) => (
                    <tr key={dataset.id} className="hover:bg-atlas-line/20">
                      <td className="px-5 py-4">
                        <div className="font-medium text-atlas-fg">{dataset.name}</div>
                        <div className="mono text-[11px] text-atlas-faint">
                          {dataset.id} · {dataset.version}
                        </div>
                      </td>
                      <td className="px-5 py-4 text-2xs text-atlas-muted">
                        {dataset.class_count} · {dataset.classes.slice(0, 3).join(", ")}
                        {dataset.classes.length > 3 ? "..." : ""}
                      </td>
                      <td className="px-5 py-4 text-2xs text-atlas-muted">{dataset.image_count}</td>
                      <td className="px-5 py-4 text-2xs text-atlas-muted">
                        {dataset.license ?? "Unknown"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
