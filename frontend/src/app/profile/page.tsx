"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Circle, HeartPulse, Plus, Save, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";
import type { HealthProfile, WellnessReminder } from "@/types/careweave";

export default function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");

  const [age, setAge] = useState("");
  const [bloodType, setBloodType] = useState("");
  const [allergies, setAllergies] = useState("");
  const [conditions, setConditions] = useState("");
  const [medications, setMedications] = useState("");
  const [historyNotes, setHistoryNotes] = useState("");
  const [triggerKeyword, setTriggerKeyword] = useState("CODE RED");

  const [reminders, setReminders] = useState<WellnessReminder[]>([]);
  const [remTitle, setRemTitle] = useState("");
  const [remCat, setRemCat] = useState("wellness");
  const [remTime, setRemTime] = useState("");

  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhone(user.phone || "");
    }
    async function load() {
      try {
        const [prof, rems] = await Promise.all([
          apiRequest<HealthProfile>("/healthcare/profile"),
          apiRequest<WellnessReminder[]>("/healthcare/reminders"),
        ]);
        setAge(prof.age !== null ? String(prof.age) : "");
        setBloodType(prof.blood_type || "");
        setAllergies(prof.allergies.join(", "));
        setConditions(prof.chronic_conditions.join(", "));
        setMedications(prof.current_medications.join(", "));
        setHistoryNotes(prof.medical_history_notes || "");
        setTriggerKeyword(prof.emergency_trigger_keyword || "CODE RED");
        setReminders(rems);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load profile.");
      }
    }
    void load();
  }, [user]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      await Promise.all([
        apiRequest("/users/me", {
          method: "PUT",
          body: JSON.stringify({ full_name: fullName, phone: phone || null }),
        }),
        apiRequest("/healthcare/profile", {
          method: "PUT",
          body: JSON.stringify({
            age: age ? Number(age) : null,
            blood_type: bloodType || null,
            allergies: allergies.split(",").map((s) => s.trim()).filter(Boolean),
            chronic_conditions: conditions.split(",").map((s) => s.trim()).filter(Boolean),
            current_medications: medications.split(",").map((s) => s.trim()).filter(Boolean),
            medical_history_notes: historyNotes,
            emergency_trigger_keyword: triggerKeyword || "CODE RED",
          }),
        }),
      ]);
      await refreshUser();
      setSavedMsg("Profile and health settings saved securely.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleAddReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiRequest<WellnessReminder>("/healthcare/reminders", {
        method: "POST",
        body: JSON.stringify({
          title: remTitle,
          category: remCat,
          schedule_time: remTime,
          notes: "",
        }),
      });
      setReminders((prev) => [created, ...prev]);
      setRemTitle("");
      setRemTime("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add reminder.");
    }
  };

  const toggleReminder = async (id: string) => {
    const updated = await apiRequest<WellnessReminder>(`/healthcare/reminders/${id}/toggle`, {
      method: "PATCH",
    });
    setReminders((prev) => prev.map((r) => (r.reminder_id === id ? updated : r)));
  };

  const deleteReminder = async (id: string) => {
    await apiRequest(`/healthcare/reminders/${id}`, { method: "DELETE" });
    setReminders((prev) => prev.filter((r) => r.reminder_id !== id));
  };

  return (
    <AppShell
      title="User & Health Profile"
      subtitle="Manage private medical context, emergency trigger keyword, and wellness reminders"
    >
      <div className="space-y-6">
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}
        {savedMsg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
            {savedMsg}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-3">
          <form
            onSubmit={handleSaveProfile}
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <HeartPulse className="h-5 w-5 text-teal-600" />
              Personal & Health Profile
            </h2>

            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Full Name</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Phone</label>
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Age</label>
                <input
                  type="number"
                  min={0}
                  max={130}
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Blood Type</label>
                <input
                  type="text"
                  value={bloodType}
                  onChange={(e) => setBloodType(e.target.value)}
                  placeholder="e.g., O+, A-"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="mt-4 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Allergies (comma-separated)
                </label>
                <input
                  type="text"
                  value={allergies}
                  onChange={(e) => setAllergies(e.target.value)}
                  placeholder="e.g., Penicillin, Peanuts"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Chronic Conditions (comma-separated)
                </label>
                <input
                  type="text"
                  value={conditions}
                  onChange={(e) => setConditions(e.target.value)}
                  placeholder="e.g., Mild asthma"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Current Medications / Supplements (comma-separated)
                </label>
                <input
                  type="text"
                  value={medications}
                  onChange={(e) => setMedications(e.target.value)}
                  placeholder="e.g., Vitamin D3"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Configurable Emergency Trigger Keyword (Used by LangGraph Orchestrator)
                </label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={triggerKeyword}
                  onChange={(e) => setTriggerKeyword(e.target.value)}
                  className="w-full rounded-xl border border-rose-300 bg-rose-50/40 px-3 py-2 text-sm font-semibold text-rose-900"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Medical History Notes
                </label>
                <textarea
                  rows={3}
                  value={historyNotes}
                  onChange={(e) => setHistoryNotes(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 p-3 text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={saving}
              className="mt-5 inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save Profile"}
            </button>
          </form>

          {/* Wellness Reminders */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-bold text-slate-900">Wellness Reminders</h2>
            <form onSubmit={handleAddReminder} className="mt-3 space-y-2">
              <input
                type="text"
                required
                value={remTitle}
                onChange={(e) => setRemTitle(e.target.value)}
                placeholder="Reminder title..."
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={remCat}
                  onChange={(e) => setRemCat(e.target.value)}
                  className="rounded-xl border border-slate-300 px-2 py-2 text-xs"
                >
                  <option value="wellness">Wellness</option>
                  <option value="medication">Medication</option>
                  <option value="hydration">Hydration</option>
                  <option value="checkup">Checkup</option>
                  <option value="followup">Follow-up</option>
                </select>
                <input
                  type="text"
                  required
                  value={remTime}
                  onChange={(e) => setRemTime(e.target.value)}
                  placeholder="Daily 8:00 AM"
                  className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
              <button
                type="submit"
                className="inline-flex w-full items-center justify-center gap-1 rounded-xl bg-slate-900 py-2 text-xs font-semibold text-white hover:bg-slate-800"
              >
                <Plus className="h-3.5 w-3.5" /> Add Reminder
              </button>
            </form>

            <div className="mt-4 space-y-2">
              {reminders.map((r) => (
                <div
                  key={r.reminder_id}
                  className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2"
                >
                  <button
                    onClick={() => void toggleReminder(r.reminder_id)}
                    className="flex flex-1 items-center gap-2 text-left"
                  >
                    {r.completed ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                    ) : (
                      <Circle className="h-4 w-4 shrink-0 text-slate-400" />
                    )}
                    <div>
                      <p className={`text-xs font-semibold ${r.completed ? "text-slate-400 line-through" : "text-slate-900"}`}>
                        {r.title}
                      </p>
                      <p className="text-[11px] text-slate-500">{r.schedule_time}</p>
                    </div>
                  </button>
                  <button
                    onClick={() => void deleteReminder(r.reminder_id)}
                    className="rounded p-1 text-slate-400 hover:text-rose-600"
                    aria-label="Delete reminder"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
