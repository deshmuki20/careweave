"use client";

import React, { useEffect, useState } from "react";
import { MapPin, Phone, Plus, ShieldAlert, Siren, Trash2, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { EmergencyMap } from "@/components/EmergencyMap";
import { SafetyBanner } from "@/components/SafetyBanner";
import { StatusBadge } from "@/components/StatusBadge";
import { apiRequest } from "@/lib/api";
import type {
  EmergencyContact,
  EmergencyFacility,
  EmergencyRequest,
  HealthProfile,
} from "@/types/careweave";

export default function EmergencyPage() {
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [requests, setRequests] = useState<EmergencyRequest[]>([]);
  const [facilities, setFacilities] = useState<EmergencyFacility[]>([]);
  const [triggerKeyword, setTriggerKeyword] = useState("CODE RED");

  const [locationConsent, setLocationConsent] = useState(false);
  const [userLocation, setUserLocation] = useState<{ lat: number; lon: number } | null>(null);

  // Accidental-trigger confirmation modal state
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [sosSeverity, setSosSeverity] = useState<"high" | "critical" | "urgent">("high");
  const [sosDescription, setSosDescription] = useState("Urgent medical coordination assistance requested");
  const [triggering, setTriggering] = useState(false);

  // Add contact state
  const [cName, setCName] = useState("");
  const [cRel, setCRel] = useState("");
  const [cPhone, setCPhone] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadAll = async (coords?: { lat: number; lon: number } | null) => {
    try {
      const q = coords ? `?lat=${coords.lat}&lon=${coords.lon}` : "";
      const [c, r, f, p] = await Promise.all([
        apiRequest<EmergencyContact[]>("/emergency/contacts"),
        apiRequest<EmergencyRequest[]>("/emergency/requests"),
        apiRequest<EmergencyFacility[]>(`/emergency/facilities${q}`),
        apiRequest<HealthProfile>("/healthcare/profile"),
      ]);
      setContacts(c);
      setRequests(r);
      setFacilities(f);
      setTriggerKeyword(p.emergency_trigger_keyword || "CODE RED");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load emergency workspace.");
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleToggleConsentLocation = () => {
    if (!locationConsent) {
      if (typeof navigator !== "undefined" && navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            const loc = { lat: pos.coords.latitude, lon: pos.coords.longitude };
            setUserLocation(loc);
            setLocationConsent(true);
            void loadAll(loc);
          },
          () => {
            const fallbackLoc = { lat: 37.7795, lon: -122.4193 };
            setUserLocation(fallbackLoc);
            setLocationConsent(true);
            void loadAll(fallbackLoc);
          }
        );
      } else {
        const fallbackLoc = { lat: 37.7795, lon: -122.4193 };
        setUserLocation(fallbackLoc);
        setLocationConsent(true);
        void loadAll(fallbackLoc);
      }
    } else {
      setLocationConsent(false);
      setUserLocation(null);
      void loadAll(null);
    }
  };

  const handleConfirmedSos = async () => {
    setTriggering(true);
    setError(null);
    try {
      const created = await apiRequest<EmergencyRequest>("/emergency/sos", {
        method: "POST",
        body: JSON.stringify({
          trigger_type: "one_tap_sos",
          severity: sosSeverity,
          description: sosDescription,
          user_confirmed: true,
          location_consent: locationConsent,
          latitude: locationConsent ? userLocation?.lat ?? null : null,
          longitude: locationConsent ? userLocation?.lon ?? null : null,
          location_label: locationConsent ? "Consented GPS Coordinates" : null,
        }),
      });
      setRequests((prev) => [created, ...prev]);
      setConfirmOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to trigger SOS.");
    } finally {
      setTriggering(false);
    }
  };

  const handleUpdateSosStatus = async (requestId: string, status: "resolved" | "cancelled") => {
    const updated = await apiRequest<EmergencyRequest>(`/emergency/requests/${requestId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setRequests((prev) => prev.map((r) => (r.request_id === requestId ? updated : r)));
  };

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiRequest<EmergencyContact>("/emergency/contacts", {
        method: "POST",
        body: JSON.stringify({
          name: cName,
          relationship: cRel,
          phone: cPhone,
          notify_on_sos: true,
        }),
      });
      setContacts((prev) => [...prev, created]);
      setCName("");
      setCRel("");
      setCPhone("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add contact.");
    }
  };

  const handleDeleteContact = async (contactId: string) => {
    await apiRequest(`/emergency/contacts/${contactId}`, { method: "DELETE" });
    setContacts((prev) => prev.filter((c) => c.contact_id !== contactId));
  };

  return (
    <AppShell
      title="Emergency Assistance & SOS Safety"
      subtitle="Confirmed SOS protection, emergency contacts, consent-gated location, and nearby facility map"
    >
      <div className="space-y-6">
        <SafetyBanner
          variant="emergency"
          message="Prototype Safety Notice: CareWeave AI does NOT dispatch ambulances or contact 911/112. If you are experiencing a life-threatening emergency, call your local emergency services immediately."
        />

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {/* SOS Trigger & Location Consent */}
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="flex flex-col justify-between rounded-2xl border border-rose-200 bg-white p-6 shadow-sm lg:col-span-2">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-lg font-bold text-rose-900">
                  <Siren className="h-5 w-5 text-rose-600" />
                  One-Tap SOS (With Accidental-Trigger Protection)
                </h2>
                <span className="rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-800">
                  Trigger Keyword: {triggerKeyword}
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">
                Pressing SOS opens a mandatory confirmation step so accidental taps never send false alerts. You can also configure your trigger keyword in{" "}
                <a href="/profile" className="font-semibold text-teal-700 underline">
                  Health Profile
                </a>
                .
              </p>

              <div className="mt-4 flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={handleToggleConsentLocation}
                  className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-semibold transition ${
                    locationConsent
                      ? "border-sky-300 bg-sky-50 text-sky-900"
                      : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <MapPin className="h-4 w-4" />
                  {locationConsent
                    ? `Location Consent Granted (${userLocation?.lat.toFixed(4)}, ${userLocation?.lon.toFixed(4)})`
                    : "Grant Location Consent (Optional)"}
                </button>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setConfirmOpen(true)}
              className="mt-6 flex w-full items-center justify-center gap-2 rounded-2xl bg-rose-600 py-4 text-base font-bold text-white shadow-md transition hover:bg-rose-700"
            >
              <Siren className="h-5 w-5" />
              ACTIVATE PROTOTYPE SOS
            </button>
          </div>

          {/* Emergency Contacts */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Users className="h-4 w-4 text-rose-600" />
              Emergency Contacts ({contacts.length})
            </h2>

            <div className="mt-3 space-y-2">
              {contacts.length === 0 ? (
                <p className="text-xs text-slate-500">No emergency contacts added yet.</p>
              ) : (
                contacts.map((c) => (
                  <div
                    key={c.contact_id}
                    className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2"
                  >
                    <div>
                      <p className="text-xs font-bold text-slate-900">{c.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {c.relationship} · {c.phone}
                      </p>
                    </div>
                    <button
                      onClick={() => void handleDeleteContact(c.contact_id)}
                      className="rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      aria-label="Delete contact"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={handleAddContact} className="mt-4 space-y-2 border-t border-slate-100 pt-3">
              <p className="text-xs font-semibold text-slate-700">Add Emergency Contact</p>
              <input
                type="text"
                required
                value={cName}
                onChange={(e) => setCName(e.target.value)}
                placeholder="Contact Name"
                className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  required
                  value={cRel}
                  onChange={(e) => setCRel(e.target.value)}
                  placeholder="Relationship"
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <input
                  type="text"
                  required
                  value={cPhone}
                  onChange={(e) => setCPhone(e.target.value)}
                  placeholder="Phone"
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
              </div>
              <button
                type="submit"
                className="inline-flex w-full items-center justify-center gap-1 rounded-lg bg-slate-900 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
              >
                <Plus className="h-3.5 w-3.5" /> Add Contact
              </button>
            </form>
          </div>
        </div>

        {/* Leaflet Map + Nearby Facilities */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Nearby Sample Emergency Facilities (OpenStreetMap + Leaflet)
              </h2>
              <p className="text-xs text-slate-500">
                Sample hospital/urgent-care locations for prototype demonstration.
              </p>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <EmergencyMap facilities={facilities} userLocation={userLocation} />
            </div>
            <div className="space-y-3">
              {facilities.map((fac) => (
                <div key={fac.facility_id} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-bold text-slate-900">{fac.name}</p>
                    {fac.distance_km !== null && fac.distance_km !== undefined && (
                      <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-semibold text-sky-800">
                        {fac.distance_km} km
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-[11px] text-slate-600">{fac.address}</p>
                  <p className="mt-1 flex items-center gap-1 text-[11px] font-medium text-slate-700">
                    <Phone className="h-3 w-3" /> {fac.phone}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SOS Request History */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-base font-bold text-slate-900">Emergency Request Status Tracking</h2>
          {requests.length === 0 ? (
            <p className="text-sm text-slate-500">No emergency requests recorded.</p>
          ) : (
            <div className="space-y-3">
              {requests.map((req) => (
                <div
                  key={req.request_id}
                  className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-900">{req.request_id}</span>
                      <StatusBadge value={req.status} />
                      <span className="text-xs capitalize text-slate-500">
                        {req.trigger_type.replace(/_/g, " ")} · {req.severity}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-slate-700">{req.description}</p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Contacts notified (prototype): {req.contacts_notified_count} · Location shared:{" "}
                      {req.location_consent ? "Yes (consented)" : "No"}
                    </p>
                  </div>
                  {req.status === "active" && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => void handleUpdateSosStatus(req.request_id, "resolved")}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Mark Resolved
                      </button>
                      <button
                        onClick={() => void handleUpdateSosStatus(req.request_id, "cancelled")}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Accidental-Trigger Confirmation Modal */}
        {confirmOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
            <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
              <div className="flex items-center gap-2 text-rose-700">
                <ShieldAlert className="h-6 w-6" />
                <h3 className="text-lg font-bold">Confirm Prototype SOS Activation</h3>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                This confirmation prevents accidental triggers. Confirming will log an active prototype SOS request and notify your{" "}
                <strong>{contacts.filter((c) => c.notify_on_sos).length}</strong> emergency contact(s). It does NOT contact 911/ambulances.
              </p>

              <div className="mt-4 space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Severity</label>
                  <select
                    value={sosSeverity}
                    onChange={(e) => setSosSeverity(e.target.value as "high" | "critical" | "urgent")}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="high">High</option>
                    <option value="urgent">Urgent</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Situation Summary</label>
                  <textarea
                    rows={2}
                    value={sosDescription}
                    onChange={(e) => setSosDescription(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
                  />
                </div>
              </div>

              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setConfirmOpen(false)}
                  className="rounded-xl border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                >
                  Cancel (Accidental Tap)
                </button>
                <button
                  type="button"
                  disabled={triggering}
                  onClick={() => void handleConfirmedSos()}
                  className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
                >
                  {triggering ? "Activating..." : "Confirm & Activate SOS"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
