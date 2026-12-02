"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminOverviewPayload } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
} from "@/lib/styles/primitives";
import { DeliveryMap, type GeoMapPin, type GeoMapRoute } from "@/components/ui/DeliveryMap";
import { StatusPill } from "@/components/ui/StatusPill";

export function DispatchBoardTab({
  overview,
  onRefresh,
}: {
  overview: AdminOverviewPayload;
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const { orders, riders, vendors, zones, metrics } = overview;
  const [selectedRiderByOrder, setSelectedRiderByOrder] = useState<Record<string, string>>({});
  const [busyOrderId, setBusyOrderId] = useState<string | null>(null);

  const verifiedRiders = riders.filter((r) => r.verification_status === "verified");
  const dispatchQueue = orders.filter((o) =>
    ["ready", "needs_dispatch", "rider_assigned", "picked_up", "awaiting_vendor", "preparing"].includes(
      o.status,
    ),
  );

  const pins: GeoMapPin[] = [
    ...riders.map((r, i) => ({
      label: `R${i + 1}`,
      title: `${r.full_name} (${r.online ? "Online" : "Offline"})`,
      lat: r.lat,
      lng: r.lng,
      tone: "forest" as const,
    })),
    ...vendors.slice(0, 8).map((v) => ({
      label: "V",
      title: v.shop_name,
      lat: v.lat,
      lng: v.lng,
      tone: "ochre" as const,
    })),
    ...dispatchQueue.slice(0, 6).map((o) => ({
      label: "D",
      title: `${o.order_code} → ${o.recipient_address}`,
      lat: o.recipient_lat,
      lng: o.recipient_lng,
      tone: "burgundy" as const,
    })),
  ];

  const routes: GeoMapRoute[] = dispatchQueue
    .slice(0, 6)
    .filter((o) => o.vendor_lat != null && o.vendor_lng != null)
    .map((o) => ({
      points: [
        [o.vendor_lat!, o.vendor_lng!],
        [o.recipient_lat, o.recipient_lng],
      ],
      tone: "burgundy" as const,
      label: `${o.order_code} route`,
    }));

  const handleAssign = async (orderId: string) => {
    const riderId = selectedRiderByOrder[orderId] ?? verifiedRiders[0]?.id;
    if (!riderId) {
      showNotice("No verified rider available to assign.");
      return;
    }
    setBusyOrderId(orderId);
    try {
      await apiFetch(`/v1/admin/orders/${orderId}/reassign`, {
        method: "POST",
        body: JSON.stringify({ rider_id: riderId }),
      });
      showNotice("Rider assignment updated.");
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to assign rider.");
    } finally {
      setBusyOrderId(null);
    }
  };

  return (
    <div className="grid grid-cols-[1.55fr_0.75fr] gap-[18px] max-tablet:grid-cols-1">
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Olongapo service zones</span>
            <h2 className="m-0 text-[23px]">Dispatch map</h2>
          </div>
          <StatusPill>{metrics.online_riders_count} rider(s) online</StatusPill>
        </div>
        <DeliveryMap
          variant="dispatch"
          zones={zones.map((z) => ({ name: z.name, polygon: z.polygon }))}
          pins={pins}
          routes={routes}
          badge="Live coordinates · Latest rider pings & shop locations"
        />
      </section>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Assignment queue</span>
        <h2 className="mb-[7px] text-[23px]">Active & unassigned</h2>
        {dispatchQueue.length === 0 ? (
          <p className="border-t border-line py-4 text-[10px] text-muted">
            No orders currently require dispatch.
          </p>
        ) : (
          dispatchQueue.slice(0, 5).map((order) => {
            const canAssign = ["ready", "needs_dispatch", "rider_assigned", "failed_delivery"].includes(
              order.status,
            );
            return (
              <div className="border-t border-line py-4" key={order.id}>
                <StatusPill urgent={order.status === "needs_dispatch"}>
                  {order.status.replaceAll("_", " ")}
                </StatusPill>
                {order.late_risk && (
                  <span className="ml-2 inline-flex rounded-full bg-[#fde8e8] px-2 py-1 text-[8px] font-bold text-crimson">
                    Late risk
                  </span>
                )}
                <strong className="mt-2 block">{order.order_code}</strong>
                <p className="mb-2 text-[9px] text-muted">
                  {order.vendor_name} →{" "}
                  {new Date(order.window_start).toLocaleTimeString([], {
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                </p>
                {verifiedRiders.length > 0 && canAssign && (
                  <>
                    <select
                      className={`${fieldInputClass} mb-2 py-1.5 text-[9px]`}
                      value={selectedRiderByOrder[order.id] ?? order.assigned_rider_id ?? verifiedRiders[0].id}
                      onChange={(e) =>
                        setSelectedRiderByOrder((prev) => ({
                          ...prev,
                          [order.id]: e.target.value,
                        }))
                      }
                    >
                      {verifiedRiders.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.full_name} ({r.online ? "Online" : "Offline"})
                        </option>
                      ))}
                    </select>
                    <button
                      className={buttonClass({ full: true, size: "xs" })}
                      disabled={busyOrderId === order.id}
                      onClick={() => void handleAssign(order.id)}
                    >
                      {busyOrderId === order.id
                        ? "Updating…"
                        : order.assigned_rider_id
                          ? "Reassign rider"
                          : "Assign rider"}
                    </button>
                  </>
                )}
              </div>
            );
          })
        )}
      </section>
    </div>
  );
}
