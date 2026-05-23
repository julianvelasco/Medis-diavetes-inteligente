"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { useNotificationStore, useGlucoseStore } from "@/store";
import { Activity, Droplets, Pill, Brain, Bell, LogOut, Menu, X, Home, Shield, User } from "lucide-react";
import { useState, useEffect } from "react";
import { clsx } from "clsx";

const navItems = [
  { href: "/dashboard", label: "Inicio", icon: Home },
  { href: "/dashboard/glucose", label: "Glucosa", icon: Droplets },
  { href: "/dashboard/medications", label: "Medicación", icon: Pill },
  { href: "/dashboard/ai-insights", label: "Insights IA", icon: Brain },
  { href: "/dashboard/notifications", label: "Notificaciones", icon: Bell },
  { href: "/dashboard/consent", label: "Privacidad", icon: Shield },
];

export function MainLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const { unreadCount } = useNotificationStore();
  const { isLive } = useGlucoseStore();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);

  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);

  if (!mounted) return null;

  return (
    <div className="flex min-h-screen bg-[var(--color-bg)]">
      {/* Sidebar */}
      <aside 
        className={clsx(
          "fixed inset-y-0 left-0 z-50 flex flex-col transition-all duration-300 ease-in-out border-r border-[var(--color-border)] bg-white",
          isSidebarOpen ? "w-64" : "w-20"
        )}
      >
        <div className="flex items-center gap-3 px-6 h-20 border-b border-[var(--color-border)]">
          <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-teal-600 text-white shrink-0">
            <Activity size={24} />
          </div>
          {isSidebarOpen && (
            <div className="overflow-hidden">
              <h1 className="text-lg font-bold text-teal-900 leading-tight truncate">Medi</h1>
              <p className="text-[10px] font-medium text-teal-600 uppercase tracking-wider">Empoderamiento</p>
            </div>
          )}
        </div>

        <nav className="flex-1 px-3 py-6 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={clsx(
                  "flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 group",
                  isActive 
                    ? "bg-teal-50 text-teal-700 font-semibold shadow-sm" 
                    : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"
                )}
              >
                <Icon size={20} className={clsx(isActive ? "text-teal-600" : "text-slate-400 group-hover:text-slate-600")} />
                {isSidebarOpen && <span className="text-sm">{item.label}</span>}
                {item.href === "/dashboard/notifications" && unreadCount > 0 && (
                  <span className={clsx(
                    "flex items-center justify-center bg-red-500 text-white rounded-full text-[10px] font-bold",
                    isSidebarOpen ? "w-5 h-5 ml-auto" : "absolute top-2 right-2 w-4 h-4"
                  )}>
                    {unreadCount}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 mt-auto border-t border-[var(--color-border)]">
          <div className={clsx("flex items-center gap-3 p-2 mb-4", isSidebarOpen ? "" : "justify-center")}>
            <div className="flex items-center justify-center w-10 h-10 rounded-full bg-slate-100 text-slate-600">
              <User size={20} />
            </div>
            {isSidebarOpen && (
              <div className="overflow-hidden">
                <p className="text-sm font-semibold text-slate-900 truncate">{user?.full_name || "Usuario"}</p>
                <p className="text-xs text-slate-500 truncate">{user?.email}</p>
              </div>
            )}
          </div>
          <button
            onClick={logout}
            className={clsx(
              "flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 w-full text-slate-500 hover:bg-red-50 hover:text-red-600",
              isSidebarOpen ? "" : "justify-center"
            )}
          >
            <LogOut size={20} />
            {isSidebarOpen && <span className="text-sm font-medium">Cerrar sesión</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className={clsx(
        "flex-1 transition-all duration-300 ease-in-out",
        isSidebarOpen ? "ml-64" : "ml-20"
      )}>
        <header className="sticky top-0 z-40 bg-white/80 backdrop-blur-md border-b border-[var(--color-border)] h-20 flex items-center justify-between px-8">
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setIsSidebarOpen(!isSidebarOpen)}
              className="p-2 rounded-lg hover:bg-slate-100 text-slate-500"
            >
              <Menu size={20} />
            </button>
            <h2 className="text-xl font-semibold text-slate-900">
              {navItems.find((n) => pathname.startsWith(n.href))?.label || "Dashboard"}
            </h2>
          </div>
          <div className="flex items-center gap-6">
            <div className="hidden md:flex flex-col items-end">
              <div className="flex items-center gap-2">
                {isLive && (
                  <div className="flex items-center gap-1.5 px-2 py-0.5 bg-rose-50 text-rose-600 rounded-md border border-rose-100 animate-pulse">
                    <div className="w-1.5 h-1.5 rounded-full bg-rose-600" />
                    <span className="text-[10px] font-bold uppercase tracking-widest">Live</span>
                  </div>
                )}
                <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Hoy</span>
              </div>
              <span className="text-sm font-semibold text-slate-900">
                {new Date().toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long" })}
              </span>
            </div>

            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-teal-500 to-emerald-400 p-[2px]">
              <div className="w-full h-full rounded-full bg-white flex items-center justify-center overflow-hidden">
                <User size={20} className="text-teal-600" />
              </div>
            </div>
          </div>
        </header>

        <main className="p-8 animate-fade-in">
          {children}
        </main>
      </div>
    </div>
  );
}