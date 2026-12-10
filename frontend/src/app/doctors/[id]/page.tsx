"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, CalendarCheck, MapPin, Star, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { apiRequest } from "@/lib/api";
import type { Doctor } from "@/types/careweave";

export default function DoctorProfilePage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [doctor, setDoctor] = useState<Doctor | null>(null);
  const [slot, setSlot] = useState("");
  const [reason, setReason] = useState("");
  const [consultationType, setConsultationType] = useState<"in_person" | "telehealth">("in_person");
  const [shareConsent, setShareConsent] = useState(false);
  const [createReminder, setCreateReminder] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const doc = await apiRequest<Doctor>(`/doctors/${params.id}`);
        setDoctor(doc);
        if (doc.available_slots.length > 0) setSlot(doc.available_slots[0]);
        if (doc.consultation_mode === "telehealth") setConsultationType("telehealth");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Doctor profile not found.");
      }
    }
    void load();
  }, [params.id]);

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!doctor) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest("/appointments", {
        method: "POST",
        body: JSON.stringify({
          doctor_id: doctor.doctor_id,
          preferred_slot: slot,
          reason,
          consultation_type: consultationType,
          share_health_summary_consent: shareConsent,
          create_followup_reminder: createReminder,
        }),
      });
      router.push("/appointments");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit appointment request.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell title="Doctor Profile & Booking" subtitle="Sample physician details and appointment request">
      <div className="space-y-6">
        <Link href="/doctors" className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Doctor Discovery
        </Link>

        <SafetyBanner
          variant="sample"
          message="Sample Data Notice: Appointment requests submitted here demonstrate CareWeave AI coordination workflows and do not schedule real clinical visits."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {doctor && (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-1">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
                  <Stethoscope className="h-6 w-6" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-slate-900">{doctor.full_name}</h2>
                  <p className="text-xs font-semibold text-teal-700">{doctor.specialty}</p>
                </div>
              </div>
              <div className="mt-4 space-y-2 text-xs text-slate-600">
                <p className="flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-slate-400" />
                  {doctor.hospital_name}, {doctor.city}
                </p>
                <p className="flex items-center gap-1.5">
                  <Star className="h-4 w-4 text-amber-500" />
                  Rating {doctor.rating.toFixed(1)} · {doctor.years_experience} years experience (sample)
                </p>
                <p>Languages: {doctor.languages.join(", ")}</p>
              </div>
              <p className="mt-4 border-t border-slate-100 pt-4 text-sm leading-relaxed text-slate-700">
                {doctor.bio}
              </p>
            </div>

            <form
              onSubmit={handleBook}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2"
            >
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <CalendarCheck className="h-5 w-5 text-teal-600" />
                Request Sample Appointment
              </h3>

              <div className="mt-4 space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">Preferred Sample Slot</label>
                  <div className="flex flex-wrap gap-2">
                    {doctor.available_slots.map((s) => (
                      <button
                        key={s}
                        type="button"
                        onClick={() => setSlot(s)}
                        className={`rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
                          slot === s
                            ? "border-teal-600 bg-teal-600 text-white"
                            : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">Consultation Type</label>
                  <select
                    value={consultationType}
                    onChange={(e) => setConsultationType(e.target.value as "in_person" | "telehealth")}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                  >
                    <option value="in_person">In-Person Visit</option>
                    <option value="telehealth">Telehealth Video Consultation</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">Reason for Visit</label>
                  <textarea
                    required
                    minLength={5}
                    rows={3}
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="Briefly describe your wellness goals, follow-up questions, or records to discuss..."
                    className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:border-teal-600 focus:outline-none"
                  />
                </div>

                <div className="space-y-2 rounded-xl bg-slate-50 p-4 text-xs text-slate-700">
                  <label className="flex items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={shareConsent}
                      onChange={(e) => setShareConsent(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-teal-600"
                    />
                    <span>I consent to attach my Personal Health Profile summary to this appointment request.</span>
                  </label>
                  <label className="flex items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={createReminder}
                      onChange={(e) => setCreateReminder(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-teal-600"
                    />
                    <span>Automatically create a follow-up wellness reminder for this visit.</span>
                  </label>
                </div>

                <button
                  type="submit"
                  disabled={submitting || !slot}
                  className="w-full rounded-xl bg-teal-600 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
                >
                  {submitting ? "Submitting Request..." : "Submit Appointment Request"}
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </AppShell>
  );
}
