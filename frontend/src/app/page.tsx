"use client";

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
  type LucideIcon,
} from "lucide-react";

interface DomainItem {
  title: string;
  desc: string;
  icon: LucideIcon;
  color: string;
}

const DOMAINS: DomainItem[] = [
  {
    title: "Personal Healthcare Assistant",
    desc: "Manage your health profile, upload medical reports, understand medical terminology, and track wellness reminders.",
    icon: HeartPulse,
    color: "bg-teal-50 text-teal-700 border-teal-200",
  },
  {
    title: "Doctor & Hospital Coordination",
    desc: "Discover specialists, explore doctor profiles, request appointments, and manage follow-up reminders.",
    icon: Stethoscope,
    color: "bg-sky-50 text-sky-700 border-sky-200",
  },
  {
    title: "Emergency Assistance",
    desc: "Access one-tap SOS, accidental-trigger confirmation, consent-based location sharing, and nearby facility maps.",
    icon: Siren,
    color: "bg-rose-50 text-rose-700 border-rose-200",
  },
  {
    title: "Public Healthcare Reporting",
    desc: "Submit structured healthcare facility complaints with evidence uploads, tracking IDs, and human review.",
    icon: Flag,
    color: "bg-amber-50 text-amber-800 border-amber-200",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-slate-50 to-teal-50/40">
      {/* Header */}
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
            <HeartPulse className="h-5 w-5" />
          </div>

          <div>
            <span className="text-lg font-bold tracking-tight text-slate-900">
              CareWeave AI
            </span>

            <span className="ml-2 rounded-full bg-teal-100 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
              Multi-Domain Ecosystem
            </span>
          </div>
        </div>

        <Link
          href="/dashboard"
          className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700"
        >
          Open Workspace
          <ArrowRight className="h-4 w-4" />
        </Link>
      </header>

      {/* Main */}
      <main className="mx-auto max-w-6xl px-6 pb-20 pt-10">
        {/* Hero */}
        <section className="mx-auto max-w-3xl text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3.5 py-1 text-xs font-semibold text-teal-800">
            <Bot className="h-3.5 w-3.5" />
            Powered by LangGraph AI Orchestration &amp; Groq
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            One Connected Healthcare Coordination System
          </h1>

          <p className="mt-5 text-base leading-relaxed text-slate-600 sm:text-lg">
            CareWeave AI brings personal healthcare assistance, doctor
            coordination, emergency support, and public healthcare reporting
            together through one intelligent coordination platform.
          </p>

          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-md transition hover:bg-teal-700"
            >
              Launch CareWeave AI
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </section>

        {/* Healthcare Domains */}
        <section className="mt-16 grid gap-6 sm:grid-cols-2">
          {DOMAINS.map((domain) => {
            const Icon = domain.icon;

            return (
              <div
                key={domain.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md"
              >
                <div
                  className={`mb-4 inline-flex rounded-xl border p-3 ${domain.color}`}
                >
                  <Icon className="h-5 w-5" />
                </div>

                <h2 className="text-lg font-bold text-slate-900">
                  {domain.title}
                </h2>

                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  {domain.desc}
                </p>
              </div>
            );
          })}
        </section>

        {/* Architecture & Safety */}
        <section className="mt-14 grid gap-6 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm md:grid-cols-3">
          <div className="flex items-start gap-3">
            <Bot className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />

            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Central LangGraph Router
              </h3>

              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Classifies user intent and routes requests to the appropriate
                domain agents.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />

            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Safety &amp; Clinical Guardrails
              </h3>

              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Includes safety boundaries, emergency confirmation, and human
                review for sensitive actions.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Lock className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" />

            <div>
              <h3 className="text-sm font-bold text-slate-900">
                AWS-Ready Architecture
              </h3>

              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Designed for modular integration with AWS services including S3,
                DynamoDB, SNS, and CloudWatch.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
