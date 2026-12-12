import { PageHeader } from "./PageHeader";

export function PlaceholderPage({
  title,
  description,
  items,
}: {
  title: string;
  description: string;
  items: string[];
}) {
  return (
    <div>
      <PageHeader title={title} description={description} />
      <div className="card p-6">
        <div className="mb-4 inline-flex rounded-full border border-atlas-accent/30 bg-atlas-accent/10 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-atlas-accent">
          Planned module
        </div>
        <p className="max-w-3xl text-sm leading-6 text-slate-400">
          This page is part of the platform shell and will be wired to the backend during the next
          milestone. No results are shown until real data exists.
        </p>
        <ul className="mt-6 grid gap-2 sm:grid-cols-2">
          {items.map((item) => (
            <li
              key={item}
              className="rounded-xl border border-atlas-line bg-atlas-panel/70 px-4 py-3 text-sm text-slate-300"
            >
              {item}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
