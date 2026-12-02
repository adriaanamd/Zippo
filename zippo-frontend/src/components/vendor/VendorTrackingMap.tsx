"use client";

import { useState } from "react";
import type { BackendOrder } from "@/lib/api/client";
import type { VendorProfileDTO } from "@/components/vendor/VendorPortal";
import { cardHeadingClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";
import { DeliveryMap, type GeoMapPin, type GeoMapRoute } from "@/components/ui/DeliveryMap";
import { StatusPill } from "@/components/ui/StatusPill";

type VendorTrackingMapProps = {
  vendor: VendorProfileDTO;
  orders: BackendOrder[];
  focusedOrderId?: string | null;
};

const TERMINAL_STATUSES = new Set(["delivered", "cash_collected", "cash_remitted", "cancelled"]);

export function VendorTrackingMap({
  vendor,
  orders,
  focusedOrderId = null,
}: VendorTrackingMapProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const activeOrders = orders.filter((o) => !TERMINAL_STATUSES.has(o.status));
  const effectiveFocusId = focusedOrderId ?? selectedId;
  const visibleOrders = effectiveFocusId
    ? activeOrders.filter((o) => o.id === effectiveFocusId)
    : activeOrders;

  const pins: GeoMapPin[] = [
    {
      label: "S",
      title: `${vendor.shop_name} (Your store)`,
      subtitle: vendor.address_line || vendor.area,
      lat: vendor.lat,
      lng: vendor.lng,
      tone: "ochre",
    },
  ];

  const routes: GeoMapRoute[] = [];

  for (const order of visibleOrders) {
    if (order.recipient_lat != null && order.recipient_lng != null) {
      pins.push({
        label: visibleOrders.length === 1 ? "D" : order.order_code.slice(-2),
        title: `${order.order_code} → ${order.recipient_name}`,
        subtitle: `${order.status.replaceAll("_", " ")} · ${order.recipient_address ?? ""}`,
        lat: order.recipient_lat,
        lng: order.recipient_lng,
        tone: "burgundy",
      });
    }

    const hasRiderLoc = order.rider_lat != null && order.rider_lng != null;
    if (hasRiderLoc) {
      pins.push({
        label: "R",
        title: `${order.assigned_rider_name || "Assigned rider"} (${order.order_code})`,
        subtitle:
          order.status === "picked_up"
            ? "Picked up — delivering to recipient"
            : "En route to your store for pickup",
        lat: order.rider_lat!,
        lng: order.rider_lng!,
        tone: "forest",
        pulse: true,
      });

      if (
        order.status === "picked_up" &&
        order.recipient_lat != null &&
        order.recipient_lng != null
      ) {
        routes.push({
          points: [
            [order.rider_lat!, order.rider_lng!],
            [order.recipient_lat, order.recipient_lng],
          ],
          tone: "forest",
          label: `${order.order_code} · Out for delivery`,
        });
      } else {
        routes.push({
          points: [
            [order.rider_lat!, order.rider_lng!],
            [vendor.lat, vendor.lng],
          ],
          tone: "forest",
          label: `${order.order_code} · Rider heading to store`,
        });
      }
    }

    if (
      order.status !== "picked_up" &&
      order.recipient_lat != null &&
      order.recipient_lng != null
    ) {
      routes.push({
        points: [
          [vendor.lat, vendor.lng],
          [order.recipient_lat, order.recipient_lng],
        ],
        tone: "burgundy",
        label: `${order.order_code} · Delivery route`,
      });
    }
  }

  const ridersLiveCount = visibleOrders.filter(
    (o) => o.rider_lat != null && o.rider_lng != null,
  ).length;

  return (
    <section className={`${dataCardClass} mt-[18px]`}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Live pickup tracking</span>
          <h2 className="m-0 text-[23px]">Store & assigned rider GPS</h2>
        </div>
        <StatusPill>
          {activeOrders.length} active · {ridersLiveCount} rider GPS live
        </StatusPill>
      </div>
      {activeOrders.length > 0 && !focusedOrderId && (
        <div className="mb-3 flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedId(null)}
            className={`rounded-full border px-2.5 py-1 text-[10px] font-bold ${
              selectedId === null
                ? "border-burgundy bg-rose text-burgundy"
                : "border-line bg-white text-muted"
            }`}
          >
            All active ({activeOrders.length})
          </button>
          {activeOrders.map((order) => (
            <button
              type="button"
              key={order.id}
              onClick={() => setSelectedId(order.id)}
              className={`rounded-full border px-2.5 py-1 text-[10px] font-bold ${
                selectedId === order.id
                  ? "border-burgundy bg-rose text-burgundy"
                  : "border-line bg-white text-muted"
              }`}
            >
              {order.order_code} · {order.status.replaceAll("_", " ")}
            </button>
          ))}
        </div>
      )}
      <DeliveryMap
        variant="vendor"
        pins={pins}
        routes={routes}
        badge="S Store · R Rider GPS (recipient drop-off masked)"
      />
    </section>
  );
}
