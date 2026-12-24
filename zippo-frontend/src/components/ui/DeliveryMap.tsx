"use client";

import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";
import type * as LeafletNS from "leaflet";

export type GeoMapPin = {
  label: string;
  title?: string;
  subtitle?: string;
  lat: number;
  lng: number;
  tone?: "burgundy" | "forest" | "ochre" | "ink";
  pulse?: boolean;
  draggable?: boolean;
  onDragEnd?: (lat: number, lng: number) => void;
};

export type GeoMapZone = {
  name: string;
  polygon: Array<[number, number]>;
  active?: boolean;
};

export type GeoMapRoute = {
  points: Array<[number, number]>;
  tone?: "burgundy" | "forest" | "ochre";
  dashed?: boolean;
  label?: string;
};

type DeliveryMapProps = {
  variant?: "buyer" | "admin" | "dispatch" | "rider" | "vendor" | "picker";
  pins: GeoMapPin[];
  zones?: GeoMapZone[];
  routes?: GeoMapRoute[];
  badge?: string;
  center?: [number, number];
  zoom?: number;
  onMapClick?: (lat: number, lng: number) => void;
  bottomOverlay?: boolean;
  children?: React.ReactNode;
};

const VARIANT_CLASSES = {
  buyer: "h-[320px] min-h-[300px]",
  admin: "h-[290px] min-h-[270px] rounded-[9px]",
  dispatch:
    "h-[570px] min-h-[570px] rounded-[9px] max-tablet:h-[400px] max-tablet:min-h-[400px] max-mobile:h-[320px] max-mobile:min-h-[320px]",
  rider: "h-[320px] min-h-[300px] rounded-[12px]",
  vendor: "h-[340px] min-h-[320px] rounded-[12px]",
  picker: "h-[240px] min-h-[220px] rounded-[10px]",
} as const;

const TONE_HEX = {
  burgundy: "#8b1520",
  forest: "#21744b",
  ochre: "#a96810",
  ink: "#1a1a1a",
} as const;

const DEFAULT_CENTER: [number, number] = [14.838, 120.283];
const DEFAULT_ZOOM = 14;

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function createPinIcon(L: typeof LeafletNS, pin: GeoMapPin): LeafletNS.DivIcon {
  const color = TONE_HEX[pin.tone ?? "burgundy"];
  const label = escapeHtml(pin.label);
  const pulseRing = pin.pulse
    ? `<span style="position:absolute;inset:-6px;border-radius:9999px;background:${color};opacity:0.28;animation:ping 1.6s cubic-bezier(0,0,0.2,1) infinite;"></span>`
    : "";

  return L.divIcon({
    className: "zippo-leaflet-pin",
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
    html: `<div style="position:relative;width:32px;height:32px;display:grid;place-items:center;">
      ${pulseRing}
      <span style="position:relative;display:grid;place-items:center;width:30px;height:30px;border-radius:50% 50% 50% 4px;transform:rotate(-45deg);background:${color};border:3px solid #ffffff;box-shadow:0 3px 10px rgba(30,15,15,0.32);color:#ffffff;font-family:Inter,sans-serif;font-size:9px;font-weight:800;line-height:1;">
        <span style="transform:rotate(45deg);">${label}</span>
      </span>
    </div>`,
  });
}

/** Interactive Leaflet map for Olongapo delivery tracking, rider GPS, vendor pins, and zone coverage. */
export function DeliveryMap({
  variant = "buyer",
  pins,
  zones,
  routes,
  badge,
  center = DEFAULT_CENTER,
  zoom = DEFAULT_ZOOM,
  onMapClick,
  bottomOverlay = false,
  children,
}: DeliveryMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<LeafletNS.Map | null>(null);
  const leafletRef = useRef<typeof LeafletNS | null>(null);
  const layerGroupRef = useRef<LeafletNS.LayerGroup | null>(null);
  const onMapClickRef = useRef(onMapClick);
  const lastFitKeyRef = useRef<string>("");
  const [mapReady, setMapReady] = useState(false);

  onMapClickRef.current = onMapClick;

  useEffect(() => {
    let cancelled = false;
    let resizeObserver: ResizeObserver | null = null;

    async function initMap() {
      const container = containerRef.current;
      if (!container || mapRef.current) return;

      const L = await import("leaflet");
      if (cancelled || !containerRef.current) return;

      leafletRef.current = L;
      const map = L.map(containerRef.current, {
        center,
        zoom,
        zoomControl: true,
        attributionControl: true,
      });

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
      }).addTo(map);

      const group = L.layerGroup().addTo(map);
      map.on("click", (ev: LeafletNS.LeafletMouseEvent) => {
        onMapClickRef.current?.(ev.latlng.lat, ev.latlng.lng);
      });

      mapRef.current = map;
      layerGroupRef.current = group;
      setMapReady(true);

      resizeObserver = new ResizeObserver(() => {
        if (!cancelled && mapRef.current) {
          mapRef.current.invalidateSize({ animate: false });
        }
      });
      resizeObserver.observe(containerRef.current);
    }

    void initMap();

    return () => {
      cancelled = true;
      resizeObserver?.disconnect();
      if (mapRef.current) {
        mapRef.current.stop();
        mapRef.current.remove();
        mapRef.current = null;
        layerGroupRef.current = null;
      }
      setMapReady(false);
    };
    // Initialize map instance once per mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const L = leafletRef.current;
    const group = layerGroupRef.current;
    if (!mapReady || !map || !L || !group) return;

    group.clearLayers();

    const boundsPoints: Array<[number, number]> = [];

    for (const zone of zones ?? []) {
      const validPts = zone.polygon.filter(
        ([lat, lng]) => Number.isFinite(lat) && Number.isFinite(lng),
      );
      if (validPts.length < 3) continue;
      for (const pt of validPts) boundsPoints.push(pt);
      const poly = L.polygon(validPts, {
        color: "#8b1520",
        weight: zone.active ? 2.5 : 1.5,
        dashArray: zone.active ? undefined : "5 4",
        fillColor: "#8b1520",
        fillOpacity: zone.active ? 0.16 : 0.06,
      });
      poly.bindPopup(
        `<div style="font-family:Inter,sans-serif;font-size:11px;"><strong>${escapeHtml(zone.name)}</strong><br/><span style="color:#68707d;">Serviceable zone</span></div>`,
      );
      poly.addTo(group);
    }

    for (const route of routes ?? []) {
      const validPts = route.points.filter(
        ([lat, lng]) => Number.isFinite(lat) && Number.isFinite(lng),
      );
      if (validPts.length < 2) continue;
      for (const pt of validPts) boundsPoints.push(pt);
      const line = L.polyline(validPts, {
        color: TONE_HEX[route.tone ?? "burgundy"],
        weight: 3,
        opacity: 0.8,
        dashArray: route.dashed === false ? undefined : "6 6",
      });
      if (route.label) {
        line.bindTooltip(escapeHtml(route.label), { sticky: true });
      }
      line.addTo(group);
    }

    for (const pin of pins) {
      if (!Number.isFinite(pin.lat) || !Number.isFinite(pin.lng)) continue;
      boundsPoints.push([pin.lat, pin.lng]);
      const marker = L.marker([pin.lat, pin.lng], {
        icon: createPinIcon(L, pin),
        draggable: Boolean(pin.draggable),
      });
      const titleText = escapeHtml(pin.title ?? pin.label);
      const subText = pin.subtitle
        ? `<div style="margin-top:2px;color:#68707d;">${escapeHtml(pin.subtitle)}</div>`
        : "";
      const coordText = `<div style="margin-top:4px;font-size:9px;color:#68707d;">${pin.lat.toFixed(5)}, ${pin.lng.toFixed(5)}</div>`;
      marker.bindPopup(
        `<div style="font-family:Inter,sans-serif;font-size:11px;line-height:1.4;"><strong>${titleText}</strong>${subText}${coordText}</div>`,
      );
      if (pin.draggable && pin.onDragEnd) {
        const dragHandler = pin.onDragEnd;
        marker.on("dragend", () => {
          const pos = marker.getLatLng();
          dragHandler(pos.lat, pos.lng);
        });
      }
      marker.addTo(group);
    }

    const fitKey = JSON.stringify({
      p: pins.map((p) => [p.label, Number(p.lat.toFixed(4)), Number(p.lng.toFixed(4))]),
      z: (zones ?? []).map((z) => [z.name, z.active ?? false]),
      r: (routes ?? []).map((r) => r.points.length),
    });

    if (fitKey !== lastFitKeyRef.current) {
      lastFitKeyRef.current = fitKey;
      const uniquePts = Array.from(
        new Map(boundsPoints.map(([lat, lng]) => [`${lat.toFixed(5)},${lng.toFixed(5)}`, [lat, lng] as [number, number]])).values(),
      );
      if (uniquePts.length === 1) {
        map.setView(uniquePts[0], Math.max(zoom, 15), { animate: false });
      } else if (uniquePts.length > 1) {
        map.fitBounds(L.latLngBounds(uniquePts), {
          paddingTopLeft: [36, 36],
          paddingBottomRight: [36, bottomOverlay ? 88 : 36],
          maxZoom: 16,
          animate: false,
        });
      } else {
        map.setView(center, zoom, { animate: false });
      }
    }
  }, [mapReady, pins, zones, routes, center, zoom, bottomOverlay]);

  return (
    <div
      className={`relative overflow-hidden border border-line bg-[#efeae4] ${VARIANT_CLASSES[variant]}`}
    >
      <div
        ref={containerRef}
        className={`h-full w-full ${onMapClick ? "cursor-crosshair" : ""}`}
      />
      {badge && (
        <div className="pointer-events-none absolute right-2.5 top-2.5 z-[680] rounded-[7px] border border-line bg-white/95 px-[9px] py-[6px] text-[9px] font-medium text-muted shadow-sm">
          {badge}
        </div>
      )}
      {children}
    </div>
  );
}
