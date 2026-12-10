"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, Download, FileText, Trash2, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { apiRequest, getApiBaseUrl, getStoredToken } from "@/lib/api";
import type { MedicalRecord, MedicalTermExplanation } from "@/types/careweave";

export default function MedicalRecordsPage() {
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [title, setTitle] = useState("");
  const [recordType, setRecordType] = useState("lab_report");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const [termInput, setTermInput] = useState("");
  const [termResult, setTermResult] = useState<{
    plain_language_summary: string;
    explanations: MedicalTermExplanation[];
    disclaimer: string;
  } | null>(null);
  const [explaining, setExplaining] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadRecords = async () => {
    try {
      const data = await apiRequest<MedicalRecord[]>("/records");
      setRecords(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load medical records.");
    }
  };

  useEffect(() => {
    void loadRecords();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF, TXT, PNG, or JPG file.");
      return;
    }
    setError(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("title", title);
      formData.append("record_type", recordType);
      formData.append("file", file);

      const created = await apiRequest<MedicalRecord>("/records/upload", {
        method: "POST",
        body: formData,
      });
      setRecords((prev) => [created, ...prev]);
      setTitle("");
      setFile(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleExplainTerm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!termInput.trim()) return;
    setExplaining(true);
    setError(null);
    try {
      const res = await apiRequest<{
        plain_language_summary: string;
        explanations: MedicalTermExplanation[];
        disclaimer: string;
      }>("/healthcare/explain-term", {
        method: "POST",
        body: JSON.stringify({ term_or_text: termInput }),
      });
      setTermResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to explain terminology.");
    } finally {
      setExplaining(false);
    }
  };

  const handleDownload = async (record: MedicalRecord) => {
    const token = getStoredToken();
    const res = await fetch(`${getApiBaseUrl()}/records/${record.record_id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = record.file_name;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async (recordId: string) => {
    await apiRequest(`/records/${recordId}`, { method: "DELETE" });
    setRecords((prev) => prev.filter((r) => r.record_id !== recordId));
  };

  return (
    <AppShell
      title="Medical Records & Report Explainer"
      subtitle="Securely upload medical reports for extraction, plain-language summaries, and terminology clarity"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="medical"
          message="Your medical records are strictly private to your account. Automated summaries are informational only and do not constitute a diagnosis."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Upload Form */}
          <form onSubmit={handleUpload} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <UploadCloud className="h-5 w-5 text-teal-600" />
              Upload Medical Document
            </h2>
            <p className="mt-1 text-xs text-slate-500">Accepted formats: PDF, TXT, PNG, JPG (max 10 MB).</p>

            <div className="mt-4 space-y-3.5">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Document Title</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Annual Blood Panel 2026"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Record Category</label>
                <select
                  value={recordType}
                  onChange={(e) => setRecordType(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                >
                  <option value="lab_report">Lab Report</option>
                  <option value="imaging">Imaging / Scan</option>
                  <option value="discharge_summary">Discharge Summary</option>
                  <option value="prescription_note">Prescription Note</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">File</label>
                <input
                  type="file"
                  accept=".pdf,.txt,.png,.jpg,.jpeg"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-700"
                />
              </div>

              <button
                type="submit"
                disabled={uploading}
                className="w-full rounded-xl bg-teal-600 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
              >
                {uploading ? "Uploading & Extracting..." : "Upload & Summarize"}
              </button>
            </div>
          </form>

          {/* Plain-Language Terminology Explainer */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <BookOpen className="h-5 w-5 text-sky-600" />
              Medical Terminology Explainer
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Paste a term or snippet (e.g., HbA1c, eGFR, hypertension, tachycardia) for plain-English clarity.
            </p>

            <form onSubmit={handleExplainTerm} className="mt-4 flex gap-2">
              <input
                type="text"
                value={termInput}
                onChange={(e) => setTermInput(e.target.value)}
                placeholder="Enter medical term or lab line..."
                className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
              />
              <button
                type="submit"
                disabled={explaining}
                className="rounded-xl bg-sky-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-700"
              >
                {explaining ? "..." : "Explain"}
              </button>
            </form>

            {termResult && (
              <div className="mt-4 space-y-2 rounded-xl border border-sky-200 bg-sky-50/70 p-4 text-sm">
                <p className="text-slate-800">{termResult.plain_language_summary}</p>
                {termResult.explanations.map((ex) => (
                  <p key={ex.term} className="text-xs text-slate-700">
                    <strong>{ex.term}:</strong> {ex.plain_explanation}
                  </p>
                ))}
                <p className="text-[11px] text-slate-500">{termResult.disclaimer}</p>
              </div>
            )}
          </div>
        </div>

        {/* Uploaded Records List */}
        <section className="space-y-4">
          <h2 className="text-base font-bold text-slate-900">Your Uploaded Medical Records ({records.length})</h2>
          {records.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
              No medical records uploaded yet. Upload a sample `.txt` or `.pdf` lab report above to see automated extraction and terminology explanations.
            </div>
          ) : (
            records.map((rec) => (
              <div key={rec.record_id} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="rounded-xl bg-teal-50 p-2.5 text-teal-700">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-slate-900">{rec.title}</h3>
                      <p className="text-xs text-slate-500">
                        {rec.file_name} · {(rec.file_size_bytes / 1024).toFixed(1)} KB ·{" "}
                        {rec.record_type.replace(/_/g, " ")} · {new Date(rec.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => void handleDownload(rec)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <Download className="h-3.5 w-3.5" /> Download
                    </button>
                    <button
                      onClick={() => void handleDelete(rec.record_id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  </div>
                </div>

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">AI Summary</p>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-800">{rec.ai_summary}</p>
                    {rec.terminology_explanations.length > 0 && (
                      <div className="mt-3 space-y-1 border-t border-slate-200 pt-2">
                        <p className="text-xs font-semibold text-teal-800">Detected Terms Explained:</p>
                        {rec.terminology_explanations.map((t) => (
                          <p key={t.term} className="text-xs text-slate-700">
                            <strong>{t.term}:</strong> {t.plain_explanation}
                          </p>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Extracted Text</p>
                    <pre className="mt-1.5 max-h-40 overflow-y-auto whitespace-pre-wrap font-sans text-xs text-slate-700">
                      {rec.extracted_text}
                    </pre>
                  </div>
                </div>
              </div>
            ))
          )}
        </section>
      </div>
    </AppShell>
  );
}
