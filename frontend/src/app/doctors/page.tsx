"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { MapPin, Search, Star, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { apiRequest } from "@/lib/api";
import type { Doctor } from "@/types/careweave";

const SPECIALTIES = [
  "All",
  "Internal Medicine",
  "Cardiology",
  "Pediatrics",
  "Endocrinology",
  "Pulmonology",
  "Dermatology",
];

export default function DoctorsPage() {
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [search, setSearch] = useState("");
  const [specialty, setSpecialty] = useState("All");
  const [mode, setMode] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadDoctors() {
      setLoading(true);
      try {
        const params = new URLSearchParams();
        if (search.trim()) params.set("search", search.trim());
        if (specialty !== "All") params.set("specialty", specialty);
        if (mode !== "all") params.set("consultation_mode", mode);
        const query = params.toString() ? `?${params.toString()}` : "";
        const data = await apiRequest<Doctor[]>(`/doctors${query}`);
        setDoctors(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load sample doctors.");
      } finally {
        setLoading(false);
      }
    }
    void loadDoctors();
  }, [search, specialty, mode]);

  return (
    <AppShell
      title="Doctor & Hospital Coordination"
      subtitle="Search specialists, inspect sample profiles, and submit appointment requests"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="sample"
          message="Sample Data Notice: Listed doctors, hospitals, and appointment slots are synthetic prototype data. Real hospital integrations are not connected."
        />

        {/* Filters */}
        <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
          <div className="relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, hospital, city..."
              className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>

          <select
            value={specialty}
            onChange={(e) => setSpecialty(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
          >
            {SPECIALTIES.map((sp) => (
              <option key={sp} value={sp}>
                Specialty: {sp}
              </option>
            ))}
          </select>

          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
          >
            <option value="all">Mode: All</option>
            <option value="in_person">In Person</option>
            <option value="telehealth">Telehealth</option>
            <option value="hybrid">Hybrid</option>
          </select>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-44 animate-pulse rounded-2xl border border-slate-200 bg-white" />
            ))}
          </div>
        ) : doctors.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            No sample specialists matched your filter criteria.
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {doctors.map((doc) => (
              <div
                key={doc.doctor_id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-teal-300"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
                        <Stethoscope className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="text-base font-bold text-slate-900">{doc.full_name}</h2>
                        <p className="text-xs font-semibold text-teal-700">{doc.specialty}</p>
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                      <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-500" />
                      {doc.rating.toFixed(1)}
                    </span>
                  </div>

                  <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-600">
                    <MapPin className="h-3.5 w-3.5 text-slate-400" />
                    {doc.hospital_name} · {doc.city}
                  </p>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{doc.bio}</p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-4">
                  <div className="flex flex-wrap gap-1.5">
                    <span className="rounded-lg bg-slate-100 px-2 py-0.5 text-[11px] font-medium capitalize text-slate-700">
                      {doc.consultation_mode.replace("_", " ")}
                    </span>
                    <span className="rounded-lg bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800">
                      {doc.available_slots.length} sample slots
                    </span>
                  </div>
                  <Link
                    href={`/doctors/${doc.doctor_id}`}
                    className="rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-teal-700"
                  >
                    View & Request
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
