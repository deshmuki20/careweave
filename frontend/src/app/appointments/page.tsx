"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CalendarClock, Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type { Appointment } from "@/types/careweave";

export default function AppointmentsPage() {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const data = await apiRequest<Appointment[]>("/appointments");
        setAppointments(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load appointments.");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, []);

  const updateStatus = async (id: string, status: Appointment["status"]) => {
    try {
      const updated = await apiRequest<Appointment>(`/appointments/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setAppointments((prev) => prev.map((a) => (a.appointment_id === id ? updated : a)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update appointment.");
    }
  };

  return (
    <AppShell
      title="Appointment Management"
      subtitle="Track appointment requests, statuses, and follow-ups"
    >
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <SafetyBanner
            variant="sample"
            message="Appointments reflect synthetic sample doctors and hospitals in prototype mode."
          />
          <Link
            href="/doctors"
            className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700"
          >
            <Plus className="h-4 w-4" /> Request New Appointment
          </Link>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {loading ? (
          <div className="h-40 animate-pulse rounded-2xl border border-slate-200 bg-white" />
        ) : appointments.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            No appointments scheduled yet. Browse{" "}
            <Link href="/doctors" className="font-semibold text-teal-700 hover:underline">
              Doctor Discovery
            </Link>{" "}
            to request an appointment.
          </div>
        ) : (
          <div className="space-y-4">
            {appointments.map((appt) => (
              <div
                key={appt.appointment_id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <CalendarClock className="h-4 w-4 text-teal-600" />
                    <h2 className="text-base font-bold text-slate-900">{appt.doctor_name}</h2>
                    <StatusBadge value={appt.status} />
                  </div>
                  <p className="text-xs text-slate-600">
                    {appt.specialty} · {appt.hospital_name} ·{" "}
                    <span className="font-semibold">{appt.preferred_slot}</span> (
                    {appt.consultation_type.replace("_", " ")})
                  </p>
                  <p className="text-sm text-slate-700">{appt.reason}</p>
                  <p className="text-[11px] text-slate-400">
                    Health summary shared: {appt.share_health_summary_consent ? "Yes (with consent)" : "No"}
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  {appt.status === "pending" && (
                    <button
                      onClick={() => void updateStatus(appt.appointment_id, "confirmed")}
                      className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                    >
                      Simulate Confirm
                    </button>
                  )}
                  {(appt.status === "pending" || appt.status === "confirmed") && (
                    <>
                      <button
                        onClick={() => void updateStatus(appt.appointment_id, "completed")}
                        className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                      >
                        Mark Completed
                      </button>
                      <button
                        onClick={() => void updateStatus(appt.appointment_id, "cancelled")}
                        className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                      >
                        Cancel
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
