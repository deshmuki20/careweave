"use client";

import React, { useEffect, useRef } from "react";
import type { EmergencyFacility } from "@/types/careweave";

interface EmergencyMapProps {
  facilities: EmergencyFacility[];
  userLocation?: { lat: number; lon: number } | null;
}

export function EmergencyMap({ facilities, userLocation }: EmergencyMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<import("leaflet").Map | null>(null);

  useEffect(() => {
    let mounted = true;

    async function initMap() {
      if (!containerRef.current) return;
      const L = (await import("leaflet")).default;
      if (!mounted || !containerRef.current) return;

      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }

      const centerLat = userLocation?.lat ?? facilities[0]?.latitude ?? 37.7795;
      const centerLon = userLocation?.lon ?? facilities[0]?.longitude ?? -122.4193;

      const map = L.map(containerRef.current).setView([centerLat, centerLon], 13);
      mapRef.current = map;

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(map);

      if (userLocation) {
        L.circleMarker([userLocation.lat, userLocation.lon], {
          radius: 9,
          color: "#0284c7",
          fillColor: "#38bdf8",
          fillOpacity: 0.9,
        })
          .addTo(map)
          .bindPopup("<strong>Your Consented Location</strong>");
      }

      facilities.forEach((fac) => {
        const marker = L.circleMarker([fac.latitude, fac.longitude], {
          radius: 8,
          color: "#be123c",
          fillColor: "#f43f5e",
          fillOpacity: 0.85,
        }).addTo(map);

        marker.bindPopup(
          `<div style="min-width:180px">
            <strong>${fac.name}</strong><br/>
            <span style="font-size:12px;color:#475569">${fac.facility_type.replace(/_/g, " ")}</span><br/>
            <span style="font-size:12px">${fac.address}</span><br/>
            <span style="font-size:12px">Phone: ${fac.phone}</span>
          </div>`
        );
      });
    }

    void initMap();

    return () => {
      mounted = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [facilities, userLocation]);

  return (
    <div
      ref={containerRef}
      className="h-80 w-full rounded-xl border border-slate-200 bg-slate-100"
      aria-label="Nearby sample emergency facilities map"
    />
  );
}
