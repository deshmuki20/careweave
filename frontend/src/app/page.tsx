"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Flag,
  HeartPulse,
  Lock,
  ShieldCheck,
  Siren,
  Stethoscope,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const DOMAINS = [
  {
    title: "Personal Healthcare Assistant",
    desc: "Manage your health profile, upload medical reports, get plain-language terminology explanations, and track wellness reminders.",
    icon: HeartPulse,
    color: "bg-teal-50 text-teal-700 border-teal-200",
  },
  {
    title: "Doctor & Hospital Coordination",
    desc: "Discover specialists in our sample directory, review doctor profiles, request appointments, and manage follow-up reminders.",
    icon: Stethoscope,
    color: "bg-sky-50 text-sky-700 border-sky-200",
  },
  {
    title: "Emergency Assistance",
    desc: "One-tap SOS with accidental-trigger confirmation, configurable trigger keyword, consent-gated location, and nearby facility maps.",
    icon: Siren,
    color: "bg-rose-50 text-rose-700 border-rose-200",
  },
  {
    title: "Public Healthcare Reporting",
    desc: "Submit structured facility complaints with evidence upload, tracking IDs, and authorized human admin review workflows.",
    icon: Flag,
    color: "bg-amber-50 text-amber-800 border-amber-200",
  },
];

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-slate-50 to-teal-50/40">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
            <HeartPulse className="h-5 w-5" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-slate-900">CareWeave AI</span>
            <span className="ml-2 rounded-full bg-teal-100 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
              Multi-Domain Ecosystem
            </span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {user ? (
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700"
            >
              Open Dashboard <ArrowRight className="h-4 w-4" />
            </Link>
          ) : (
            <>
              <Link
                href="/login"
                className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
              >
                Sign In
              </Link>
              <Link
                href="/register"
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700"
              >
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-20 pt-10">
        {/* Hero */}
        <section className="mx-auto max-w-3xl text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3.5 py-1 text-xs font-semibold text-teal-800">
            <Bot className="h-3.5 w-3.5" />
            Powered by Central LangGraph AI Orchestration & Groq
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            One Connected Healthcare Coordination System
          </h1>
          <p className="mt-5 text-base leading-relaxed text-slate-600 sm:text-lg">
            CareWeave AI unites personal health guidance, specialist coordination, emergency SOS protection,
            and public healthcare reporting behind a single intelligent orchestrator with strict safety
            and human-confirmation safeguards.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link
              href={user ? "/assistant" : "/register"}
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-md transition hover:bg-teal-700"
            >
              Launch CareWeave AI <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              Explore Demo Workspace
            </Link>
          </div>
        </section>

        {/* 4 Domains */}
        <section className="mt-16 grid gap-6 sm:grid-cols-2">
          {DOMAINS.map((domain) => {
            const Icon = domain.icon;
            return (
              <div
                key={domain.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md"
              >
                <div className={`mb-4 inline-flex rounded-xl border p-3 ${domain.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-lg font-bold text-slate-900">{domain.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{domain.desc}</p>
              </div>
            );
          })}
        </section>

        {/* Architecture & Safety Strip */}
        <section className="mt-14 grid gap-6 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm md:grid-cols-3">
          <div className="flex items-start gap-3">
            <Bot className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">Central LangGraph Router</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Classifies intent, fetches user-authorized context only, routes to domain agents, and requests human confirmation for sensitive actions.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">Safety & Clinical Guardrails</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Never diagnoses or prescribes. Prototype SOS clearly labeled with accidental-trigger protection. Reports require authorized human review.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Lock className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">Supabase & Pluggable Adapters</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Powered by Supabase PostgreSQL, Storage, and Auth behind modular service adapters—with zero-cost local dev mode and extensible future cloud support.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
