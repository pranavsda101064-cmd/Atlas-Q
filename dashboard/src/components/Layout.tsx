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
    <div className="min-h-screen bg-atlas-ink text-atlas-fg">
      <aside
        className={clsx(
          "fixed inset-y-0 left-0 z-30 hidden flex-col border-r border-atlas-line bg-atlas-ink transition-[width] duration-150 md:flex",
          sidebarCollapsed ? "w-16" : "w-56",
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-atlas-line px-3">
          <div className={clsx("flex items-center gap-2.5", sidebarCollapsed && "justify-center")}>
            <div className="grid h-7 w-7 place-items-center rounded-md border border-atlas-line-strong bg-atlas-raised text-[11px] font-semibold tracking-tight text-atlas-fg">
              AQ
            </div>
            {!sidebarCollapsed ? (
              <div className="leading-tight">
                <div className="text-[13px] font-semibold tracking-tight text-atlas-fg">
                  ATLAS-Q
                </div>
                <div className="text-2xs text-atlas-faint">Edge AI Lab</div>
              </div>
            ) : null}
          </div>
          {!sidebarCollapsed ? (
            <button
              type="button"
              onClick={toggleSidebar}
              className="rounded-md p-1.5 text-atlas-faint transition-colors hover:bg-atlas-raised hover:text-atlas-muted"
              aria-label="Collapse sidebar"
            >
              <PanelLeftClose size={15} />
            </button>
          ) : null}
        </div>

        <nav className="scrollbar-thin flex-1 space-y-px overflow-y-auto p-2">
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
                    "group flex items-center gap-2.5 rounded-md px-2.5 py-1.5 text-[13px] transition-colors",
                    isActive
                      ? "bg-atlas-raised font-medium text-atlas-fg"
                      : "text-atlas-muted hover:bg-atlas-raised/60 hover:text-atlas-fg",
                    sidebarCollapsed && "justify-center px-2",
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon size={15} className={isActive ? "text-atlas-accent" : undefined} />
                    {!sidebarCollapsed ? <span>{item.label}</span> : null}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-atlas-line p-2">
          {sidebarCollapsed ? (
            <button
              type="button"
              onClick={toggleSidebar}
              className="flex w-full justify-center rounded-md p-1.5 text-atlas-faint hover:bg-atlas-raised hover:text-atlas-muted"
              aria-label="Expand sidebar"
            >
              <PanelLeftOpen size={15} />
            </button>
          ) : (
            <div className="px-1.5 py-1.5">
              <div className="flex items-center gap-1.5 text-2xs font-medium text-atlas-muted">
                <Activity size={12} className="text-atlas-ok" />
                Local-first
              </div>
              <p className="mt-1 text-2xs leading-4 text-atlas-faint">
                Desktop numbers are reference only. SiMa results require imported hardware
                evidence.
              </p>
            </div>
          )}
        </div>
      </aside>

      <div
        className={clsx(
          "transition-[padding] duration-150",
          sidebarCollapsed ? "md:pl-16" : "md:pl-56",
        )}
      >
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-atlas-line bg-atlas-ink/95 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleSidebar}
              className="rounded-md p-1.5 text-atlas-faint hover:bg-atlas-raised hover:text-atlas-muted md:hidden"
              aria-label="Toggle sidebar"
            >
              <PanelLeftOpen size={16} />
            </button>
            <div className="text-2xs text-atlas-faint">Quantization and benchmarking laboratory</div>
          </div>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 text-2xs text-atlas-muted">
              <span
                className={clsx("h-1.5 w-1.5 rounded-full", online ? "bg-atlas-ok" : "bg-atlas-stop")}
                aria-hidden
              />
              {online ? "API online" : "API offline"}
            </span>
            <span className="mono text-2xs text-atlas-faint">
              {health.data?.version ?? "0.1.0"}
            </span>
          </div>
        </header>

        <main className="mx-auto min-h-[calc(100vh-3.5rem)] max-w-[1500px] px-4 py-7 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
