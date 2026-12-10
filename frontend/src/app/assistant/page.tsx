"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Bot,
  Check,
  MapPin,
  Send,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type {
  ConversationMessage,
  OrchestratorChatResponse,
  PendingConfirmationAction,
} from "@/types/careweave";

interface ChatBubble {
  id: string;
  role: "user" | "assistant";
  content: string;
  routed_domain?: string | null;
  confidence?: number;
  context_used?: string[];
  actions_taken?: string[];
  safety_notices?: string[];
  suggested_route?: string | null;
  pending_action?: PendingConfirmationAction | null;
}

const SAMPLE_PROMPTS = [
  "Explain what HbA1c and LDL mean in plain language",
  "Find a cardiologist and help me book an appointment",
  "Remind me to take Vitamin D every morning",
  "I want to report long clinic wait times",
  "CODE RED I need urgent emergency help",
];

function AssistantInner() {
  const searchParams = useSearchParams();
  const [sessionId, setSessionId] = useState<string>("");
  const [messages, setMessages] = useState<ChatBubble[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [locationConsent, setLocationConsent] = useState(false);
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    const generated = `sess_${Math.random().toString(36).slice(2, 10)}`;
    setSessionId(generated);
    const initialPrompt = searchParams.get("prompt");
    if (initialPrompt) {
      setInput(initialPrompt);
    }

    async function loadRecent() {
      try {
        const history = await apiRequest<ConversationMessage[]>("/orchestrator/history");
        if (history.length > 0) {
          setMessages(
            history.slice(-12).map((m) => ({
              id: m.message_id,
              role: m.role,
              content: m.content,
              routed_domain: m.routed_domain,
            }))
          );
        }
      } catch {
        // Ignore empty history on fresh user
      }
    }
    void loadRecent();
  }, [searchParams]);

  const handleLocationToggle = () => {
    if (!locationConsent) {
      if (typeof navigator !== "undefined" && navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            setCoords({ lat: pos.coords.latitude, lon: pos.coords.longitude });
            setLocationConsent(true);
          },
          () => {
            setCoords({ lat: 37.7795, lon: -122.4193 });
            setLocationConsent(true);
          }
        );
      } else {
        setCoords({ lat: 37.7795, lon: -122.4193 });
        setLocationConsent(true);
      }
    } else {
      setLocationConsent(false);
      setCoords(null);
    }
  };

  const sendMessage = useCallback(
    async (text: string, confirmAction = false, pendingAction?: PendingConfirmationAction | null) => {
      if (!text.trim() && !confirmAction) return;
      setError(null);
      setSending(true);

      if (!confirmAction) {
        setMessages((prev) => [
          ...prev,
          { id: `local_${Date.now()}`, role: "user", content: text },
        ]);
      }

      try {
        const res = await apiRequest<OrchestratorChatResponse>("/orchestrator/chat", {
          method: "POST",
          body: JSON.stringify({
            message: confirmAction ? `Confirm action: ${pendingAction?.title || "confirmed"}` : text,
            session_id: sessionId || undefined,
            confirm_action: confirmAction,
            pending_action: pendingAction || null,
            location_consent: locationConsent,
            latitude: locationConsent ? coords?.lat ?? null : null,
            longitude: locationConsent ? coords?.lon ?? null : null,
          }),
        });

        setSessionId(res.session_id);
        setMessages((prev) => [
          ...prev,
          {
            id: res.message_id,
            role: "assistant",
            content: res.response,
            routed_domain: res.routed_domain,
            confidence: res.confidence,
            context_used: res.context_used,
            actions_taken: res.actions_taken,
            safety_notices: res.safety_notices,
            suggested_route: res.suggested_route,
            pending_action: res.requires_confirmation ? res.pending_action : null,
          },
        ]);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Orchestrator failed to respond.");
      } finally {
        setSending(false);
      }
    },
    [sessionId, locationConsent, coords]
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const current = input;
    setInput("");
    void sendMessage(current);
  };

  const dismissPending = (msgId: string) => {
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, pending_action: null } : m))
    );
  };

  return (
    <AppShell
      title="Central LangGraph AI Orchestrator"
      subtitle="Single intelligent coordinator routing across Personal Health, Doctor Coordination, Emergency SOS, and Public Reporting"
    >
      <div className="space-y-5">
        <SafetyBanner
          variant="medical"
          message="Informational guidance only — CareWeave AI never diagnoses diseases or prescribes medication. Sensitive actions (SOS, bookings, public reports) always require your explicit confirmation."
        />

        {/* Sample Domain Prompts + Location Consent */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex flex-wrap items-center gap-2">
            <span className="flex items-center gap-1 text-xs font-semibold text-slate-500">
              <Sparkles className="h-3.5 w-3.5 text-teal-600" /> Try routing:
            </span>
            {SAMPLE_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void sendMessage(prompt)}
                disabled={sending}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700 transition hover:border-teal-300 hover:bg-teal-50"
              >
                {prompt}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleLocationToggle}
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
              locationConsent
                ? "border-sky-300 bg-sky-50 text-sky-800"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            <MapPin className="h-3.5 w-3.5" />
            {locationConsent ? "Location Consent: ON" : "Location Consent: OFF"}
          </button>
        </div>

        {/* Conversation Feed */}
        <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="h-[460px] space-y-4 overflow-y-auto p-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
                <Bot className="mb-3 h-10 w-10 text-teal-600" />
                <p className="text-sm font-semibold text-slate-800">CareWeave AI Orchestrator Ready</p>
                <p className="mt-1 max-w-md text-xs">
                  Ask a health question, request a specialist consultation, trigger a confirmed SOS, or file a public healthcare report.
                </p>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-2xl rounded-2xl px-4 py-3 text-sm ${
                      msg.role === "user"
                        ? "bg-teal-600 text-white"
                        : "border border-slate-200 bg-slate-50 text-slate-800"
                    }`}
                  >
                    {msg.role === "assistant" && msg.routed_domain && (
                      <div className="mb-2 flex flex-wrap items-center gap-2">
                        <StatusBadge value={msg.routed_domain} />
                        {typeof msg.confidence === "number" && (
                          <span className="text-[11px] text-slate-500">
                            Confidence: {Math.round(msg.confidence * 100)}%
                          </span>
                        )}
                        {msg.context_used && msg.context_used.length > 0 && (
                          <span className="text-[11px] text-slate-500">
                            Context: {msg.context_used.join(", ")}
                          </span>
                        )}
                      </div>
                    )}

                    <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>

                    {msg.actions_taken && msg.actions_taken.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5">
                        {msg.actions_taken.map((a) => (
                          <span
                            key={a}
                            className="rounded-lg bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800"
                          >
                            ✓ {a}
                          </span>
                        ))}
                      </div>
                    )}

                    {msg.pending_action && (
                      <div className="mt-3 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-slate-900">
                        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-amber-900">
                          <ShieldAlert className="h-4 w-4 text-amber-700" />
                          Human Confirmation Required
                        </div>
                        <p className="mt-1 text-sm font-semibold">{msg.pending_action.title}</p>
                        <p className="mt-0.5 text-xs text-slate-700">{msg.pending_action.summary}</p>
                        <div className="mt-3 flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={sending}
                            onClick={() => {
                              const pa = msg.pending_action;
                              dismissPending(msg.id);
                              void sendMessage("", true, pa);
                            }}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
                          >
                            <Check className="h-3.5 w-3.5" /> Confirm & Execute
                          </button>
                          <button
                            type="button"
                            onClick={() => dismissPending(msg.id)}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                          >
                            <X className="h-3.5 w-3.5" /> Cancel
                          </button>
                        </div>
                      </div>
                    )}

                    {msg.safety_notices && msg.safety_notices.length > 0 && (
                      <div className="mt-2.5 border-t border-slate-200 pt-2 text-[11px] text-slate-500">
                        {msg.safety_notices[0]}
                      </div>
                    )}

                    {msg.suggested_route && (
                      <div className="mt-2">
                        <Link
                          href={msg.suggested_route}
                          className="text-xs font-semibold text-teal-700 hover:underline"
                        >
                          Open related module ({msg.suggested_route}) →
                        </Link>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {error && (
            <div className="mx-5 mb-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex gap-2 border-t border-slate-200 p-4">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
              placeholder="Describe what you need — CareWeave AI will route and coordinate..."
              className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" />
              <span>{sending ? "Routing..." : "Send"}</span>
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}

export default function AssistantPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-slate-500">Loading AI Orchestrator...</div>}>
      <AssistantInner />
    </Suspense>
  );
}
