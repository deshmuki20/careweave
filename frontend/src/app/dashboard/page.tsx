"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Bell,
  Bot,
  CalendarClock,
  CheckCircle2,
  Circle,
  FileText,
  Flag,
  HeartPulse,
  Siren,
  Stethoscope,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type {
  Appointment,
  EmergencyRequest,
  HealthProfile,
  MedicalRecord,
  NotificationItem,
  WellnessReminder,
} from "@/types/careweave";

export default function DashboardPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<HealthProfile | null>(null);
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [reminders, setReminders] = useState<WellnessReminder[]>([]);
  const [emergencies, setEmergencies] = useState<EmergencyRequest[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [quickPrompt, setQuickPrompt] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadDashboard() {
      try {
        const [prof, recs, appts, rems, ems, notifs] = await Promise.all([
          apiRequest<HealthProfile>("/healthcare/profile"),
          apiRequest<MedicalRecord[]>("/records"),
          apiRequest<Appointment[]>("/appointments"),
          apiRequest<WellnessReminder[]>("/healthcare/reminders"),
          apiRequest<EmergencyRequest[]>("/emergency/requests"),
          apiRequest<NotificationItem[]>("/notifications"),
        ]);
        setProfile(prof);
        setRecords(recs);
        setAppointments(appts);
        setReminders(rems);
        setEmergencies(ems);
        setNotifications(notifs);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load dashboard.");
      } finally {
        setLoading(false);
      }
    }
    void loadDashboard();
  }, []);

  const toggleReminder = async (reminderId: string) => {
    try {
      const updated = await apiRequest<WellnessReminder>(`/healthcare/reminders/${reminderId}/toggle`, {
        method: "PATCH",
      });
      setReminders((prev) => prev.map((r) => (r.reminder_id === reminderId ? updated : r)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not toggle reminder.");
    }
  };

  const handleQuickAsk = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickPrompt.trim()) return;
    router.push(`/assistant?prompt=${encodeURIComponent(quickPrompt.trim())}`);
  };

  return (
    <AppShell
      title="CareWeave Dashboard"
      subtitle="Unified overview of your personal health, appointments, emergency readiness, and alerts"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="medical"
          message="CareWeave AI coordinates health records, sample doctor discovery, prototype SOS safety, and public reporting. Medical content is informational only and does not replace professional clinical care."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {/* Quick AI Orchestrator Bar + Emergency Access */}
        <div className="grid gap-4 lg:grid-cols-3">
          <form
            onSubmit={handleQuickAsk}
            className="flex flex-col justify-between rounded-2xl border border-teal-200 bg-white p-5 shadow-sm lg:col-span-2"
          >
            <div>
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Bot className="h-4 w-4 text-teal-600" />
                <span>Ask the Central LangGraph Orchestrator</span>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Route naturally across personal health, doctor coordination, emergency help, or public reporting.
              </p>
            </div>
            <div className="mt-4 flex gap-2">
              <input
                type="text"
                value={quickPrompt}
                onChange={(e) => setQuickPrompt(e.target.value)}
                placeholder="e.g. Explain HbA1c, find a cardiologist, or report clinic wait times..."
                className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700"
              >
                Ask <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </form>

          <div className="flex flex-col justify-between rounded-2xl border border-rose-200 bg-rose-50/70 p-5 shadow-sm">
            <div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-sm font-bold text-rose-900">
                  <Siren className="h-4 w-4 text-rose-600" />
                  Emergency Readiness
                </span>
                <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-rose-700">
                  Keyword: {profile?.emergency_trigger_keyword || "CODE RED"}
                </span>
              </div>
              <p className="mt-1.5 text-xs text-rose-800">
                {emergencies.some((e) => e.status === "active")
                  ? "You currently have an active prototype SOS request."
                  : "One-tap confirmed SOS & nearby sample emergency facility map."}
              </p>
            </div>
            <Link
              href="/emergency"
              className="mt-4 inline-flex items-center justify-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-700"
            >
              <Siren className="h-4 w-4" />
              Open Emergency Console
            </Link>
          </div>
        </div>

        {/* Summary Metrics */}
        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-24 animate-pulse rounded-2xl border border-slate-200 bg-white" />
            ))}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Link href="/profile" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:border-teal-300">
              <div className="flex items-center justify-between text-slate-500">
                <span className="text-xs font-semibold uppercase">Health Profile</span>
                <HeartPulse className="h-4 w-4 text-teal-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {profile?.blood_type || "Not set"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {profile?.allergies?.length || 0} allergies · {profile?.chronic_conditions?.length || 0} conditions
              </p>
            </Link>

            <Link href="/records" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:border-teal-300">
              <div className="flex items-center justify-between text-slate-500">
                <span className="text-xs font-semibold uppercase">Medical Records</span>
                <FileText className="h-4 w-4 text-sky-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{records.length}</p>
              <p className="mt-1 text-xs text-slate-500">Parsed & plain-language summarized</p>
            </Link>

            <Link href="/appointments" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:border-teal-300">
              <div className="flex items-center justify-between text-slate-500">
                <span className="text-xs font-semibold uppercase">Appointments</span>
                <CalendarClock className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{appointments.length}</p>
              <p className="mt-1 text-xs text-slate-500">
                {appointments.filter((a) => a.status !== "cancelled").length} active / scheduled
              </p>
            </Link>

            <Link href="/reporting" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:border-teal-300">
              <div className="flex items-center justify-between text-slate-500">
                <span className="text-xs font-semibold uppercase">Notifications</span>
                <Bell className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{notifications.length}</p>
              <p className="mt-1 text-xs text-slate-500">
                {notifications.filter((n) => !n.is_read).length} unread system alerts
              </p>
            </Link>
          </div>
        )}

        {/* Main Two-Column Activity */}
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Appointments */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Stethoscope className="h-4 w-4 text-sky-600" />
                Upcoming & Recent Appointments
              </h2>
              <Link href="/doctors" className="text-xs font-semibold text-teal-700 hover:underline">
                Find a Doctor
              </Link>
            </div>
            {appointments.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                No appointments yet. Browse our{" "}
                <Link href="/doctors" className="font-semibold text-teal-700 hover:underline">
                  sample doctor directory
                </Link>{" "}
                to request one.
              </div>
            ) : (
              <div className="space-y-3">
                {appointments.slice(0, 4).map((appt) => (
                  <div
                    key={appt.appointment_id}
                    className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 p-3.5"
                  >
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{appt.doctor_name}</p>
                      <p className="text-xs text-slate-500">
                        {appt.specialty} · {appt.preferred_slot}
                      </p>
                    </div>
                    <StatusBadge value={appt.status} />
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Wellness Reminders */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <CalendarClock className="h-4 w-4 text-teal-600" />
                Health & Wellness Reminders
              </h2>
              <Link href="/profile" className="text-xs font-semibold text-teal-700 hover:underline">
                Manage All
              </Link>
            </div>
            {reminders.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                No wellness reminders yet. Create reminders on your{" "}
                <Link href="/profile" className="font-semibold text-teal-700 hover:underline">
                  Health Profile
                </Link>{" "}
                or via the AI Assistant.
              </div>
            ) : (
              <div className="space-y-2.5">
                {reminders.slice(0, 5).map((rem) => (
                  <button
                    key={rem.reminder_id}
                    onClick={() => void toggleReminder(rem.reminder_id)}
                    className="flex w-full items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2.5 text-left transition hover:bg-slate-100"
                  >
                    <div className="flex items-center gap-3">
                      {rem.completed ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                      ) : (
                        <Circle className="h-4 w-4 shrink-0 text-slate-400" />
                      )}
                      <div>
                        <p
                          className={`text-sm font-medium ${
                            rem.completed ? "text-slate-400 line-through" : "text-slate-900"
                          }`}
                        >
                          {rem.title}
                        </p>
                        <p className="text-xs text-slate-500">{rem.schedule_time}</p>
                      </div>
                    </div>
                    <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-medium capitalize text-slate-600">
                      {rem.category}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* Notifications & Recent Activity */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Flag className="h-4 w-4 text-amber-600" />
              Recent Coordination Activity & Alerts
            </h2>
          </div>
          {notifications.length === 0 ? (
            <p className="text-sm text-slate-500">No notifications recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {notifications.slice(0, 5).map((n) => (
                <div
                  key={n.notification_id}
                  className="flex flex-col justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3.5 sm:flex-row sm:items-center"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-slate-900">{n.title}</p>
                      <StatusBadge value={n.domain} />
                    </div>
                    <p className="mt-0.5 text-xs text-slate-600">{n.message}</p>
                  </div>
                  <span className="text-[11px] text-slate-400">
                    {new Date(n.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
