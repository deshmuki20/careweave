"use client";

import React from "react";
import { AlertTriangle, Info, ShieldAlert } from "lucide-react";

interface SafetyBannerProps {
  variant?: "medical" | "emergency" | "reporting" | "sample";
  message: string;
}

export function SafetyBanner({ variant = "medical", message }: SafetyBannerProps) {
  const styles = {
    medical: "bg-teal-50 border-teal-200 text-teal-900",
    emergency: "bg-rose-50 border-rose-200 text-rose-900",
    reporting: "bg-amber-50 border-amber-200 text-amber-900",
    sample: "bg-sky-50 border-sky-200 text-sky-900",
  }[variant];

  const Icon =
    variant === "emergency" ? ShieldAlert : variant === "reporting" ? AlertTriangle : Info;

  return (
    <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles}`}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <p className="leading-relaxed">{message}</p>
    </div>
  );
}
