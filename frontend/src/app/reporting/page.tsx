"use client";

import React, { useEffect, useState } from "react";
import { Flag, Search, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type { HealthcareReport } from "@/types/careweave";

const CATEGORIES = [
  { value: "sanitation", label: "Sanitation & Hygiene" },
  { value: "wait_times", label: "Wait Times & Delays" },
  { value: "billing_transparency", label: "Billing Transparency" },
  { value: "equipment_shortage", label: "Equipment Availability" },
  { value: "accessibility", label: "Accessibility" },
  { value: "staff_conduct", label: "Staff Conduct" },
  { value: "medication_availability", label: "Medication Availability" },
  { value: "other", label: "Other" },
];

export default function PublicReportingPage() {
  const [reports, setReports] = useState<HealthcareReport[]>([]);
  const [category, setCategory] = useState("wait_times");
  const [facility, setFacility] = useState("");
  const [description, setDescription] = useState("");
  const [locationConsent, setLocationConsent] = useState(false);
  const [locationText, setLocationText] = useState("");
  const [userConfirmed, setUserConfirmed] = useState(false);
  const [evidence, setEvidence] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [trackInput, setTrackInput] = useState("");
  const [trackedReport, setTrackedReport] = useState<HealthcareReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    async function loadReports() {
      try {
        const data = await apiRequest<HealthcareReport[]>("/reports/my");
        setReports(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load reports.");
      }
    }
    void loadReports();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userConfirmed) {
      setError("Please confirm the human-review acknowledgment checkbox before submitting.");
      return;
    }
    setError(null);
    setSuccessMsg(null);
    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append("category", category);
      formData.append("facility_or_subject", facility);
      formData.append("description", description);
      formData.append("user_confirmed", "true");
      formData.append("location_consent", String(locationConsent));
      if (locationConsent && locationText.trim()) {
        formData.append("location_text", locationText.trim());
      }
      if (evidence) {
        formData.append("evidence", evidence);
      }

      const created = await apiRequest<HealthcareReport>("/reports", {
        method: "POST",
        body: formData,
      });
      setReports((prev) => [created, ...prev]);
      setSuccessMsg(`Report submitted with Tracking ID: ${created.tracking_id}`);
      setFacility("");
      setDescription("");
      setLocationText("");
      setEvidence(null);
      setUserConfirmed(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit report.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTrack = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trackInput.trim()) return;
    setError(null);
    try {
      const res = await apiRequest<HealthcareReport>(`/reports/track/${encodeURIComponent(trackInput.trim())}`);
      setTrackedReport(res);
    } catch (err) {
      setTrackedReport(null);
      setError(err instanceof Error ? err.message : "Tracking ID not found.");
    }
  };

  return (
    <AppShell
      title="Public Healthcare Reporting"
      subtitle="Submit structured healthcare facility reports with tracking IDs and authorized human review"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="reporting"
          message="Human Review Safeguard: Submitted reports do not automatically accuse individuals or organizations. Every report is reviewed by an authorized human administrator before action is taken."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}
        {successMsg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
            {successMsg}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Submit Report Form */}
          <form
            onSubmit={handleSubmit}
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Flag className="h-5 w-5 text-amber-600" />
              Submit Public Healthcare Report
            </h2>

            <div className="mt-4 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c.value} value={c.value}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Facility / Department Subject
                  </label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={facility}
                    onChange={(e) => setFacility(e.target.value)}
                    placeholder="e.g., Sample Metro Outpatient Clinic"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Factual Description
                </label>
                <textarea
                  required
                  minLength={10}
                  rows={4}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe what you observed factually (date, time, issue)..."
                  className="w-full rounded-xl border border-slate-300 p-3 text-sm"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                    <UploadCloud className="h-4 w-4 text-slate-500" /> Optional Evidence (PDF/Image/TXT)
                  </label>
                  <input
                    type="file"
                    accept=".pdf,.txt,.png,.jpg,.jpeg"
                    onChange={(e) => setEvidence(e.target.files?.[0] || null)}
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs"
                  />
                </div>

                <div className="space-y-2">
                  <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                    <input
                      type="checkbox"
                      checked={locationConsent}
                      onChange={(e) => setLocationConsent(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-teal-600"
                    />
                    Include Location (With Consent)
                  </label>
                  {locationConsent && (
                    <input
                      type="text"
                      value={locationText}
                      onChange={(e) => setLocationText(e.target.value)}
                      placeholder="City / District / Address"
                      className="w-full rounded-xl border border-slate-300 px-3 py-1.5 text-xs"
                    />
                  )}
                </div>
              </div>

              <label className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <input
                  type="checkbox"
                  checked={userConfirmed}
                  onChange={(e) => setUserConfirmed(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-amber-400"
                />
                <span>
                  I confirm this report is truthful to the best of my knowledge and understand it will be reviewed by an authorized human administrator before action is taken.
                </span>
              </label>

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-xl bg-teal-600 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
              >
                {submitting ? "Submitting Report..." : "Submit Report for Human Review"}
              </button>
            </div>
          </form>

          {/* Tracking ID Lookup */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Search className="h-4 w-4 text-teal-600" />
              Track Report Status
            </h2>
            <form onSubmit={handleTrack} className="mt-3 flex gap-2">
              <input
                type="text"
                value={trackInput}
                onChange={(e) => setTrackInput(e.target.value)}
                placeholder="e.g., CW-RPT-1001"
                className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs uppercase"
              />
              <button
                type="submit"
                className="rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
              >
                Track
              </button>
            </form>

            {trackedReport && (
              <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-slate-900">{trackedReport.tracking_id}</span>
                  <StatusBadge value={trackedReport.status} />
                </div>
                <p className="mt-2 font-semibold text-slate-800">{trackedReport.facility_or_subject}</p>
                <p className="mt-1 text-slate-600">{trackedReport.description}</p>
                {trackedReport.reviewer_notes && (
                  <p className="mt-2 border-t border-slate-200 pt-2 text-slate-700">
                    <strong>Reviewer Note:</strong> {trackedReport.reviewer_notes}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* My Reports */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-base font-bold text-slate-900">Your Submitted Reports ({reports.length})</h2>
          {reports.length === 0 ? (
            <p className="text-sm text-slate-500">You have not submitted any reports yet.</p>
          ) : (
            <div className="space-y-3">
              {reports.map((rep) => (
                <div key={rep.report_id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-900">{rep.tracking_id}</span>
                      <StatusBadge value={rep.status} />
                      <span className="text-xs capitalize text-slate-500">{rep.category.replace(/_/g, " ")}</span>
                    </div>
                    <span className="text-[11px] text-slate-400">
                      {new Date(rep.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="mt-1.5 text-sm font-semibold text-slate-900">{rep.facility_or_subject}</p>
                  <p className="mt-1 text-xs text-slate-700">{rep.description}</p>
                  {rep.evidence_file_name && (
                    <p className="mt-1.5 text-[11px] font-medium text-teal-700">
                      Attached evidence: {rep.evidence_file_name}
                    </p>
                  )}
                  {rep.reviewer_notes && (
                    <p className="mt-2 rounded-lg bg-white p-2.5 text-xs text-slate-700">
                      <strong>Human Reviewer Note:</strong> {rep.reviewer_notes}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
