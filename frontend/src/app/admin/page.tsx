"use client";

import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";
import type { AuditLogItem, HealthcareReport } from "@/types/careweave";

interface AdminStats {
  total_users: number;
  total_reports: number;
  reports_pending_review: number;
  active_emergencies: number;
  total_appointments: number;
}

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const [reports, setReports] = useState<HealthcareReport[]>([]);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [selectedReport, setSelectedReport] = useState<HealthcareReport | null>(null);
  const [newStatus, setNewStatus] = useState<HealthcareReport["status"]>("under_review");
  const [reviewerNotes, setReviewerNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const loadAdminData = async () => {
    try {
      const [reps, st, logs] = await Promise.all([
        apiRequest<HealthcareReport[]>("/reports/admin/all"),
        apiRequest<AdminStats>("/reports/admin/stats"),
        apiRequest<AuditLogItem[]>("/reports/admin/audit-logs"),
      ]);
      setReports(reps);
      setStats(st);
      setAuditLogs(logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console.");
    }
  };

  useEffect(() => {
    if (user?.role === "admin") {
      void loadAdminData();
    }
  }, [user]);

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReport) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiRequest<HealthcareReport>(`/reports/admin/${selectedReport.report_id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: newStatus,
          reviewer_notes: reviewerNotes,
        }),
      });
      setReports((prev) => prev.map((r) => (r.report_id === updated.report_id ? updated : r)));
      setSelectedReport(null);
      setReviewerNotes("");
      await loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update report review.");
    } finally {
      setSaving(false);
    }
  };

  if (user?.role !== "admin") {
    return (
      <AppShell title="Admin Review Dashboard" subtitle="Authorized Human Review">
        <SafetyBanner
          variant="emergency"
          message="Access Denied: Administrator role is required to review public healthcare reports and audit logs. Sign in with an admin account (e.g. demo admin@careweave.ai) to test this console."
        />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Admin Review Dashboard"
      subtitle="Human-in-the-loop review of public healthcare reports and security audit logs"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="reporting"
          message="Authorized Human Review Console: Review evidence and update report status responsibly. No automated enforcement or accusations occur without human sign-off."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {stats && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold text-slate-500">Total Users</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{stats.total_users}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold text-slate-500">Total Reports</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{stats.total_reports}</p>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 shadow-sm">
              <p className="text-xs font-semibold text-amber-800">Pending Review</p>
              <p className="mt-1 text-2xl font-bold text-amber-900">{stats.reports_pending_review}</p>
            </div>
            <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 shadow-sm">
              <p className="text-xs font-semibold text-rose-800">Active SOS</p>
              <p className="mt-1 text-2xl font-bold text-rose-900">{stats.active_emergencies}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold text-slate-500">Appointments</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{stats.total_appointments}</p>
            </div>
          </div>
        )}

        {/* Reports Table / List */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 text-base font-bold text-slate-900">
            <ShieldCheck className="h-5 w-5 text-indigo-600" />
            Submitted Healthcare Reports ({reports.length})
          </h2>
          <div className="space-y-3">
            {reports.map((rep) => (
              <div
                key={rep.report_id}
                className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-900">{rep.tracking_id}</span>
                    <StatusBadge value={rep.status} />
                    <span className="text-xs capitalize text-slate-500">{rep.category.replace(/_/g, " ")}</span>
                  </div>
                  <p className="mt-1 text-sm font-semibold text-slate-900">{rep.facility_or_subject}</p>
                  <p className="mt-0.5 text-xs text-slate-700">{rep.description}</p>
                  {rep.reviewer_notes && (
                    <p className="mt-1 text-xs text-indigo-800">
                      <strong>Current Note:</strong> {rep.reviewer_notes}
                    </p>
                  )}
                </div>
                <button
                  onClick={() => {
                    setSelectedReport(rep);
                    setNewStatus(rep.status);
                    setReviewerNotes(rep.reviewer_notes || "");
                  }}
                  className="shrink-0 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  Review & Update
                </button>
              </div>
            ))}
          </div>
        </section>

        {/* Review Modal */}
        {selectedReport && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
            <form
              onSubmit={handleReviewSubmit}
              className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl"
            >
              <h3 className="text-lg font-bold text-slate-900">
                Review Report {selectedReport.tracking_id}
              </h3>
              <p className="mt-1 text-xs text-slate-600">{selectedReport.facility_or_subject}</p>

              <div className="mt-4 space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">New Status</label>
                  <select
                    value={newStatus}
                    onChange={(e) => setNewStatus(e.target.value as HealthcareReport["status"])}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="submitted">Submitted</option>
                    <option value="under_review">Under Review</option>
                    <option value="investigation_scheduled">Investigation Scheduled</option>
                    <option value="resolved">Resolved</option>
                    <option value="dismissed">Dismissed</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Authorized Human Reviewer Notes
                  </label>
                  <textarea
                    required
                    minLength={3}
                    rows={3}
                    value={reviewerNotes}
                    onChange={(e) => setReviewerNotes(e.target.value)}
                    placeholder="Document review findings and next steps..."
                    className="w-full rounded-xl border border-slate-300 p-3 text-sm"
                  />
                </div>
              </div>

              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedReport(null)}
                  className="rounded-xl border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  {saving ? "Saving..." : "Save Review Decision"}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Security Audit Trail */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-base font-bold text-slate-900">
            Security Audit Log (PHI-Redacted)
          </h2>
          <div className="max-h-72 space-y-2 overflow-y-auto">
            {auditLogs.map((log) => (
              <div
                key={log.audit_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
              >
                <div>
                  <span className="font-mono font-bold text-slate-800">{log.action}</span> ·{" "}
                  <span className="text-slate-600">{log.resource_type}</span> ({log.actor_role})
                </div>
                <span className="text-slate-400">{new Date(log.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
