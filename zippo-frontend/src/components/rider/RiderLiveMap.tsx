"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { enqueueRiderRequest } from "@/lib/storage/riderOfflineQueue";
import { useNotice } from "@/providers/NoticeProvider";
import type { RiderDashboardPayload } from "@/components/rider/RiderPortal";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
} from "@/lib/styles/primitives";
import { DeliveryMap, type GeoMapPin, type GeoMapRoute } from "@/components/ui/DeliveryMap";
import { StatusPill } from "@/components/ui/StatusPill";

const DEFAULT_RIDER_POS = { lat: 14.835, lng: 120.283 };

type RiderLiveMapProps = {
  dashboard: RiderDashboardPayload;
  selectedOrderId?: string | null;
  onRefresh: () => Promise<void>;
};

export function RiderLiveMap({ dashboard, selectedOrderId, onRefresh }: RiderLiveMapProps) {
  const { showNotice } = useNotice();
  const [updatingLoc, setUpdatingLoc] = useState(false);
  const [autoGps, setAutoGps] = useState(true);

  const activeAssignment =
    dashboard.active_assignments.find((a) => a.order_id === selectedOrderId) ??
    dashboard.active_assignments[0] ??
    null;
  const pendingOffer = dashboard.pending_offers[0] ?? null;
  const focusJob = activeAssignment ?? (dashboard.online ? pendingOffer : null);

  const riderPos = dashboard.current_location ?? DEFAULT_RIDER_POS;

  const postLocation = useCallback(
    async (lat: number, lng: number, successMsg?: string) => {
      if (!dashboard.online) {
        if (successMsg) showNotice("Go online first to broadcast your live GPS location.");
        return;
      }
      setUpdatingLoc(true);
      try {
        await apiFetch("/v1/rider/location", {
          method: "POST",
          body: JSON.stringify({ lat, lng }),
        });
        if (successMsg) showNotice(successMsg);
        await onRefresh();
      } catch (err) {
        if (err instanceof TypeError || (typeof navigator !== "undefined" && !navigator.onLine)) {
          enqueueRiderRequest({
            path: "/v1/rider/location",
            method: "POST",
            body: JSON.stringify({ lat, lng }),
          });
          if (successMsg) showNotice("Offline — GPS update queued to sync.");
        } else if (successMsg) {
          showNotice(
            err instanceof ApiClientError ? err.message : "Failed to update GPS location.",
          );
        }
      } finally {
        setUpdatingLoc(false);
      }
    },
    [dashboard.online, onRefresh, showNotice],
  );

  // FR-DEL-02: automatically post device GPS every 8s while online on an active job
  useEffect(() => {
    if (!autoGps || !dashboard.online || dashboard.active_assignments.length === 0) return;
    if (typeof navigator === "undefined" || !navigator.geolocation) return;

    let cancelled = false;
    const pingDeviceGps = () => {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          if (!cancelled) {
            void postLocation(pos.coords.latitude, pos.coords.longitude);
          }
        },
        () => {
          // Ignore silent background geolocation errors (manual pin remains available)
        },
        { enableHighAccuracy: true, timeout: 6000 },
      );
    };
    const timer = window.setInterval(pingDeviceGps, 8000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [autoGps, dashboard.online, dashboard.active_assignments.length, postLocation]);

  const handleUseBrowserGps = () => {
    if (!dashboard.online) {
      showNotice("Go online first to share live GPS.");
      return;
    }
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      showNotice(
        "Browser geolocation unavailable. Click anywhere on the map to set your position.",
      );
      return;
    }
    setUpdatingLoc(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        void postLocation(pos.coords.latitude, pos.coords.longitude, "GPS location updated.");
      },
      () => {
        setUpdatingLoc(false);
        showNotice("Could not read device GPS. Click anywhere on the map to set your pin.");
      },
      { enableHighAccuracy: true, timeout: 8000 },
    );
  };

  const handleAdvanceStep = () => {
    if (!focusJob) return;
    const isPrepayPending =
      activeAssignment?.payer_mode === "buyer_prepay" &&
      !activeAssignment.prepay_collected &&
      activeAssignment.order_status === "rider_assigned" &&
      focusJob.prepay_lat != null &&
      focusJob.prepay_lng != null;
    const isPickedUp = activeAssignment?.order_status === "picked_up";
    const targetLat = isPrepayPending
      ? focusJob.prepay_lat
      : isPickedUp
        ? focusJob.recipient_lat
        : focusJob.vendor_lat;
    const targetLng = isPrepayPending
      ? focusJob.prepay_lng
      : isPickedUp
        ? focusJob.recipient_lng
        : focusJob.vendor_lng;
    if (targetLat == null || targetLng == null) return;
    const nextLat = riderPos.lat + (targetLat - riderPos.lat) * 0.45;
    const nextLng = riderPos.lng + (targetLng - riderPos.lng) * 0.45;
    void postLocation(
      nextLat,
      nextLng,
      isPrepayPending
        ? "Moved closer to buyer pre-pay cash stop."
        : isPickedUp
          ? "Moved closer to drop-off."
          : "Moved closer to vendor pickup.",
    );
  };

  const pins: GeoMapPin[] = [
    {
      label: "YOU",
      title: `${dashboard.full_name} (${dashboard.online ? "Online" : "Offline"})`,
      subtitle: dashboard.current_location
        ? "Your latest GPS ping (drag or click map to move)"
        : "Default Olongapo center (go online & click map to ping)",
      lat: riderPos.lat,
      lng: riderPos.lng,
      tone: "forest",
      pulse: dashboard.online,
      draggable: dashboard.online,
      onDragEnd: (lat, lng) => {
        void postLocation(lat, lng, "Driver pin moved.");
      },
    },
  ];

  const routes: GeoMapRoute[] = [];

  if (focusJob) {
    const needsPrepayStop =
      focusJob.payer_mode === "buyer_prepay" &&
      !focusJob.prepay_collected &&
      focusJob.prepay_lat != null &&
      focusJob.prepay_lng != null;
    if (needsPrepayStop) {
      pins.push({
        label: "P",
        title: "Pre-pay cash pickup",
        subtitle: focusJob.prepay_address || "Collect COD from buyer first",
        lat: focusJob.prepay_lat!,
        lng: focusJob.prepay_lng!,
        tone: "ink",
      });
    }
    if (focusJob.vendor_lat != null && focusJob.vendor_lng != null) {
      pins.push({
        label: "V",
        title: `Pickup: ${focusJob.vendor_name}`,
        subtitle: focusJob.vendor_address || focusJob.vendor_area,
        lat: focusJob.vendor_lat,
        lng: focusJob.vendor_lng,
        tone: "ochre",
      });
    }
    if (focusJob.recipient_lat != null && focusJob.recipient_lng != null) {
      pins.push({
        label: "D",
        title: `Drop-off: ${focusJob.recipient_name}`,
        subtitle: focusJob.recipient_address,
        lat: focusJob.recipient_lat,
        lng: focusJob.recipient_lng,
        tone: "burgundy",
      });
    }

    const hasVendor = focusJob.vendor_lat != null && focusJob.vendor_lng != null;
    const hasDropoff = focusJob.recipient_lat != null && focusJob.recipient_lng != null;
    const pickedUp = activeAssignment?.order_status === "picked_up";

    if (pickedUp && hasDropoff) {
      routes.push({
        points: [
          [riderPos.lat, riderPos.lng],
          [focusJob.recipient_lat!, focusJob.recipient_lng!],
        ],
        tone: "forest",
        label: "En route to recipient",
      });
    } else if (needsPrepayStop && hasVendor && hasDropoff) {
      routes.push({
        points: [
          [riderPos.lat, riderPos.lng],
          [focusJob.prepay_lat!, focusJob.prepay_lng!],
        ],
        tone: "forest",
        label: "To buyer pre-pay cash stop",
      });
      routes.push({
        points: [
          [focusJob.prepay_lat!, focusJob.prepay_lng!],
          [focusJob.vendor_lat!, focusJob.vendor_lng!],
        ],
        tone: "ochre",
        label: "Pre-pay stop to vendor",
      });
      routes.push({
        points: [
          [focusJob.vendor_lat!, focusJob.vendor_lng!],
          [focusJob.recipient_lat!, focusJob.recipient_lng!],
        ],
        tone: "burgundy",
        label: "Pickup to drop-off",
      });
    } else if (hasVendor && hasDropoff) {
      routes.push({
        points: [
          [riderPos.lat, riderPos.lng],
          [focusJob.vendor_lat!, focusJob.vendor_lng!],
        ],
        tone: "forest",
        label: "To vendor pickup",
      });
      routes.push({
        points: [
          [focusJob.vendor_lat!, focusJob.vendor_lng!],
          [focusJob.recipient_lat!, focusJob.recipient_lng!],
        ],
        tone: "burgundy",
        label: "Pickup to drop-off",
      });
    }
  } else {
    dashboard.available_orders.slice(0, 6).forEach((order, idx) => {
      if (order.vendor_lat != null && order.vendor_lng != null) {
        pins.push({
          label: `V${idx + 1}`,
          title: `${order.order_code} · ${order.vendor_name}`,
          subtitle: `Pickup in ${order.vendor_area} → ${order.recipient_address}`,
          lat: order.vendor_lat,
          lng: order.vendor_lng,
          tone: "ochre",
        });
      }
      if (order.recipient_lat != null && order.recipient_lng != null) {
        pins.push({
          label: `D${idx + 1}`,
          title: `${order.order_code} · Drop-off`,
          subtitle: order.recipient_address,
          lat: order.recipient_lat,
          lng: order.recipient_lng,
          tone: "burgundy",
        });
      }
    });
  }

  return (
    <section className={`${dataCardClass} my-5`}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Live driver map</span>
          <h2 className="m-0 text-[21px]">
            {activeAssignment
              ? `Route for ${activeAssignment.order_code}`
              : pendingOffer
                ? `Offer route · ${pendingOffer.order_code}`
                : "Your position & nearby pickups"}
          </h2>
        </div>
        <StatusPill>
          {dashboard.current_location
            ? `${riderPos.lat.toFixed(4)}, ${riderPos.lng.toFixed(4)}`
            : "No GPS ping yet"}
        </StatusPill>
      </div>
      <DeliveryMap
        variant="rider"
        pins={pins}
        routes={routes}
        onMapClick={
          dashboard.online
            ? (lat, lng) => {
                void postLocation(lat, lng, "Driver location updated from map.");
              }
            : undefined
        }
        badge={
          dashboard.online ? "Click map or drag YOU pin to update GPS" : "Go online to share GPS"
        }
      />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <span className="text-[10px] text-muted">
          {dashboard.online
            ? "Buyers (after pickup), vendors, and dispatch see your live pin."
            : "Switch to Online to enable live GPS pings."}
        </span>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={buttonClass({ variant: "secondary", size: "xs" })}
            onClick={() => setAutoGps((prev) => !prev)}
          >
            Auto GPS: {autoGps ? "ON" : "Paused"}
          </button>
          <button
            type="button"
            className={buttonClass({ variant: "secondary", size: "xs" })}
            disabled={updatingLoc || !dashboard.online}
            onClick={handleUseBrowserGps}
          >
            {updatingLoc ? "Updating…" : "Use device GPS"}
          </button>
          {focusJob && (
            <button
              type="button"
              className={buttonClass({ size: "xs" })}
              disabled={updatingLoc || !dashboard.online}
              onClick={handleAdvanceStep}
            >
              Move toward{" "}
              {activeAssignment?.payer_mode === "buyer_prepay" &&
              !activeAssignment.prepay_collected &&
              activeAssignment.order_status === "rider_assigned"
                ? "pre-pay stop"
                : activeAssignment?.order_status === "picked_up"
                  ? "drop-off"
                  : "pickup"}
            </button>
          )}
        </div>
      </div>
    </section>
  );
}
