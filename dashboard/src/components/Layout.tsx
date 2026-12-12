import { useQuery } from "@tanstack/react-query";
import clsx from "clsx";
import {
  Activity,
  Boxes,
  Cpu,
  Database,
  FileText,
  FlaskConical,
  Gauge,
  GraduationCap,
  HardDrive,
  LayoutDashboard,
  PackageCheck,
  PanelLeftClose,
  PanelLeftOpen,
  Rocket,
  Settings,
  SlidersHorizontal,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { api } from "../api/client";
import { useUIStore } from "../stores/ui";

const navItems = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/models", label: "Models", icon: Boxes },
  { to: "/datasets", label: "Datasets", icon: Database },
  { to: "/training", label: "Training", icon: GraduationCap },
  { to: "/calibration", label: "Calibration", icon: SlidersHorizontal },
  { to: "/quantization", label: "Quantization", icon: Cpu },
  { to: "/compilation", label: "Compilation", icon: PackageCheck },
  { to: "/deployment", label: "Deployment", icon: Rocket },
  { to: "/benchmarks", label: "Benchmarks", icon: Gauge },
  { to: "/experiments", label: "Experiments", icon: FlaskConical },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/hardware", label: "Hardware", icon: HardDrive },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Layout() {
  const { sidebarCollapsed, toggleSidebar } = useUIStore();
  const health = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    refetchInterval: 10_000,
  });
  const online = health.isSuccess;

  return (
    <div className="min-h-screen bg-atlas-ink text-slate-200">
      <aside
        className={clsx(
          "fixed inset-y-0 left-0 z-30 hidden flex-col border-r border-atlas-line bg-atlas-panel/85 backdrop-blur-xl transition-all duration-200 md:flex",
          sidebarCollapsed ? "w-20" : "w-64",
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-atlas-line px-4">
          <div className={clsx("flex items-center gap-3", sidebarCollapsed && "justify-center")}>
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-atlas-accent/15 text-sm font-black text-atlas-accent">
              AQ
            </div>
            {!sidebarCollapsed ? (
              <div>
                <div className="text-sm font-bold tracking-wide text-white">ATLAS-Q</div>
                <div className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
                  Edge AI Lab
                </div>
              </div>
            ) : null}
          </div>
          {!sidebarCollapsed ? (
            <button
              type="button"
              onClick={toggleSidebar}
              className="rounded-lg p-2 text-slate-500 hover:bg-atlas-line/50 hover:text-slate-200"
              aria-label="Collapse sidebar"
            >
              <PanelLeftClose size={17} />
            </button>
          ) : null}
        </div>

        <nav className="scrollbar-thin flex-1 space-y-1 overflow-y-auto p-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                title={item.label}
                className={({ isActive }) =>
                  clsx(
                    "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-atlas-accent/10 text-atlas-accent"
                      : "text-slate-400 hover:bg-atlas-line/50 hover:text-slate-100",
                    sidebarCollapsed && "justify-center px-2",
                  )
                }
              >
                <Icon size={18} />
                {!sidebarCollapsed ? <span>{item.label}</span> : null}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-atlas-line p-3">
          {sidebarCollapsed ? (
            <button
              type="button"
              onClick={toggleSidebar}
              className="flex w-full justify-center rounded-lg p-2 text-slate-500 hover:bg-atlas-line/50 hover:text-slate-200"
              aria-label="Expand sidebar"
            >
              <PanelLeftOpen size={17} />
            </button>
          ) : (
            <div className="rounded-xl border border-atlas-line bg-atlas-ink/60 p-3">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-300">
                <Activity size={14} className="text-atlas-mint" />
                Local-first build
              </div>
              <p className="mt-1 text-[11px] leading-5 text-slate-500">
                Desktop numbers are reference only. SiMa results require imported hardware evidence.
              </p>
            </div>
          )}
        </div>
      </aside>

      <div className={clsx("transition-all duration-200", sidebarCollapsed ? "md:pl-20" : "md:pl-64")}>
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-atlas-line bg-atlas-ink/80 px-4 backdrop-blur-xl sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleSidebar}
              className="rounded-lg p-2 text-slate-500 hover:bg-atlas-line/50 hover:text-slate-200 md:hidden"
              aria-label="Toggle sidebar"
            >
              <PanelLeftOpen size={18} />
            </button>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
              Quantization and benchmarking laboratory
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={clsx(
                "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-[11px] font-semibold",
                online
                  ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-300"
                  : "border-rose-400/30 bg-rose-400/10 text-rose-300",
              )}
            >
              <span
                className={clsx(
                  "h-1.5 w-1.5 rounded-full",
                  online ? "bg-emerald-400" : "bg-rose-400",
                )}
              />
              {online ? "API online" : "API offline"}
            </span>
            <span className="mono hidden text-xs text-slate-500 sm:inline">
              {health.data?.version ?? "0.1.0"}
            </span>
          </div>
        </header>

        <main className="mx-auto min-h-[calc(100vh-4rem)] max-w-[1600px] px-4 py-8 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
