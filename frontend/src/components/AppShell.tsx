"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  CalendarClock,
  FileText,
  Flag,
  HeartPulse,
  LayoutDashboard,
  LogOut,"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  CalendarClock,
  FileText,
  Flag,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  Siren,
  Stethoscope,
  UserCircle2,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/assistant", label: "AI Orchestrator", icon: Bot },
  { href: "/records", label: "Medical Records", icon: FileText },
  { href: "/doctors", label: "Doctor Discovery", icon: Stethoscope },
  { href: "/appointments", label: "Appointments", icon: CalendarClock },
  { href: "/emergency", label: "Emergency SOS", icon: Siren, danger: true },
  { href: "/reporting", label: "Public Reporting", icon: Flag },
  { href: "/profile", label: "Health Profile", icon: UserCircle2 },
];

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex items-center gap-3 text-slate-600">
          <Activity className="h-5 w-5 animate-spin text-teal-600" />
          <span className="text-sm font-medium">Loading CareWeave AI workspace...</span>
        </div>
      </div>
    );
  }

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link href="/dashboard" className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
            <HeartPulse className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-slate-900">CareWeave AI</p>
            <p className="text-[11px] font-medium text-teal-700">Connected Care</p>
          </div>
        </Link>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? item.danger
                      ? "bg-rose-600 text-white shadow-sm"
                      : "bg-teal-600 text-white shadow-sm"
                    : item.danger
                    ? "text-rose-700 hover:bg-rose-50"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}

          {user.role === "admin" && (
            <Link
              href="/admin"
              onClick={() => setMobileOpen(false)}
              className={`mt-3 flex items-center gap-3 rounded-xl border border-indigo-200 px-3 py-2.5 text-sm font-semibold transition ${
                pathname === "/admin"
                  ? "bg-indigo-600 text-white"
                  : "bg-indigo-50 text-indigo-800 hover:bg-indigo-100"
              }`}
            >
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>Admin Review</span>
            </Link>
          )}
        </nav>
      </div>

      <div className="mt-6 border-t border-slate-200 pt-4">
        {user.role === "guest" ? (
          <div className="mb-3 rounded-xl bg-teal-50 px-3 py-2.5">
            <p className="text-xs font-semibold text-teal-800">Guest Demo Mode</p>
            <p className="mt-0.5 text-[11px] text-teal-700">Exploring CareWeave AI</p>
          </div>
        ) : (
          <div className="mb-3 rounded-xl bg-slate-100 px-3 py-2.5">
            <p className="truncate text-xs font-semibold text-slate-900">{user.full_name}</p>
            <p className="truncate text-[11px] text-slate-500">{user.email}</p>
            <span className="mt-1 inline-block rounded bg-white px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-teal-700">
              {user.role}
            </span>
          </div>
        )}

        <button
          onClick={() => {
            logout();
            router.push("/");
          }}
          className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
        >
          <LogOut className="h-4 w-4" />
          <span>{user.role === "guest" ? "Exit Demo" : "Sign Out"}</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 lg:flex">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white lg:block">
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-64 bg-white shadow-xl">
            <button
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
              className="absolute right-3 top-3 rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-3.5 backdrop-blur sm:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-lg font-bold text-slate-900 sm:text-xl">{title}</h1>
              {subtitle && <p className="text-xs text-slate-500 sm:text-sm">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              href="/assistant"
              className="hidden items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 transition hover:bg-teal-100 sm:inline-flex"
            >
              <Bot className="h-4 w-4" />
              <span>Ask AI</span>
            </Link>
            <Link
              href="/emergency"
              className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-rose-700"
            >
              <Siren className="h-4 w-4" />
              <span>SOS</span>
            </Link>
          </div>
        </header>

        <main className="mx-auto max-w-6xl p-4 sm:p-8">{children}</main>
      </div>
    </div>
  );
}
  Menu,
  ShieldCheck,
  Siren,
  Stethoscope,
  UserCircle2,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/assistant", label: "AI Orchestrator", icon: Bot },
  { href: "/records", label: "Medical Records", icon: FileText },
  { href: "/doctors", label: "Doctor Discovery", icon: Stethoscope },
  { href: "/appointments", label: "Appointments", icon: CalendarClock },
  { href: "/emergency", label: "Emergency SOS", icon: Siren, danger: true },
  { href: "/reporting", label: "Public Reporting", icon: Flag },
  { href: "/profile", label: "Health Profile", icon: UserCircle2 },
];

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex items-center gap-3 text-slate-600">
          <Activity className="h-5 w-5 animate-spin text-teal-600" />
          <span className="text-sm font-medium">Loading CareWeave AI workspace...</span>
        </div>
      </div>
    );
  }

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link href="/dashboard" className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
            <HeartPulse className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-slate-900">CareWeave AI</p>
            <p className="text-[11px] font-medium text-teal-700">Connected Care</p>
          </div>
        </Link>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? item.danger
                      ? "bg-rose-600 text-white shadow-sm"
                      : "bg-teal-600 text-white shadow-sm"
                    : item.danger
                    ? "text-rose-700 hover:bg-rose-50"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}

          {user.role === "admin" && (
            <Link
              href="/admin"
              onClick={() => setMobileOpen(false)}
              className={`mt-3 flex items-center gap-3 rounded-xl border border-indigo-200 px-3 py-2.5 text-sm font-semibold transition ${
                pathname === "/admin"
                  ? "bg-indigo-600 text-white"
                  : "bg-indigo-50 text-indigo-800 hover:bg-indigo-100"
              }`}
            >
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>Admin Review</span>
            </Link>
          )}
        </nav>
      </div>

      <div className="mt-6 border-t border-slate-200 pt-4">
        <div className="mb-3 rounded-xl bg-slate-100 px-3 py-2.5">
          <p className="truncate text-xs font-semibold text-slate-900">{user.full_name}</p>
          <p className="truncate text-[11px] text-slate-500">{user.email}</p>
          <span className="mt-1 inline-block rounded bg-white px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-teal-700">
            {user.role}
          </span>
        </div>
        <button
          onClick={() => {
            logout();
            router.push("/");
          }}
          className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 lg:flex">
      {/* Desktop Sidebar */}
      <div className="mt-6 border-t border-slate-200 pt-4">
        <div className="rounded-xl bg-teal-50 px-3 py-3">
          <p className="text-sm font-semibold text-teal-800">
            Guest Demo Mode
          </p>
          <p className="mt-1 text-xs text-teal-700">
            Exploring CareWeave AI
          </p>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-64 bg-white shadow-xl">
            <button
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
              className="absolute right-3 top-3 rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-3.5 backdrop-blur sm:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-lg font-bold text-slate-900 sm:text-xl">{title}</h1>
              {subtitle && <p className="text-xs text-slate-500 sm:text-sm">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              href="/assistant"
              className="hidden items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 transition hover:bg-teal-100 sm:inline-flex"
            >
              <Bot className="h-4 w-4" />
              <span>Ask AI</span>
            </Link>
            <Link
              href="/emergency"
              className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-rose-700"
            >
              <Siren className="h-4 w-4" />
              <span>SOS</span>
            </Link>
          </div>
        </header>

        <main className="mx-auto max-w-6xl p-4 sm:p-8">{children}</main>
      </div>
    </div>
  );
}
