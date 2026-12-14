"use client";

import React from "react";

const STATUS_MAP: Record<string, string> = {
  pending: "bg-amber-100 text-amber-800 border-amber-200",
  confirmed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  completed: "bg-slate-100 text-slate-700 border-slate-200",
  cancelled: "bg-rose-100 text-rose-800 border-rose-200",
  active: "bg-rose-100 text-rose-800 border-rose-200",
  acknowledged: "bg-sky-100 text-sky-800 border-sky-200",
  resolved: "bg-emerald-100 text-emerald-800 border-emerald-200",
  awaiting_confirmation: "bg-amber-100 text-amber-800 border-amber-200",
  submitted: "bg-sky-100 text-sky-800 border-sky-200",
  under_review: "bg-amber-100 text-amber-800 border-amber-200",
  investigation_scheduled: "bg-indigo-100 text-indigo-800 border-indigo-200",
  dismissed: "bg-slate-100 text-slate-700 border-slate-200",
  personal_healthcare: "bg-teal-100 text-teal-800 border-teal-200",
  doctor_coordination: "bg-sky-100 text-sky-800 border-sky-200",
  emergency: "bg-rose-100 text-rose-800 border-rose-200",
  public_reporting: "bg-amber-100 text-amber-800 border-amber-200",
  general: "bg-slate-100 text-slate-800 border-slate-200",
};

export function StatusBadge({ value }: { value: string }) {
  const cls = STATUS_MAP[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}
    >
      {value.replace(/_/g, " ")}
    </span>
  );
}
