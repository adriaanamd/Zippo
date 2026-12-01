"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ORDER_TIMELINE_STEPS } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch, resolveMediaUrl, type BackendOrder } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { DeliveryMap, type GeoMapPin, type GeoMapRoute } from "@/components/ui/DeliveryMap";
import { EmptyState } from "@/components/ui/EmptyState";
import { StatusPill } from "@/components/ui/StatusPill";

function stepIndexForStatus(status: string): number {
  switch (status) {
    case "accepted":
      return 2;
    case "preparing":
    case "ready":
    case "rider_assigned":
      return 3;
    case "picked_up":
      return 4;
    case "delivered":
    case "cash_collected":
    case "cash_remitted":
      return 5;
    default:
      return 1;
  }
}

export function BuyerOrdersView() {
  const router = useRouter();
  const [orders, setOrders] = useState<BackendOrder[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [riderLoc, setRiderLoc] = useState<{ lat: number; lng: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setAuthError(null);
      try {
        const list = await apiFetch<BackendOrder[]>("/v1/orders");
        if (active) {
          setOrders(list);
          if (list.length > 0) setSelectedId(list[0].id);
        }
      } catch (err) {
        if (active) {
          setAuthError(
            err instanceof ApiClientError && err.status === 401
              ? "Sign in to view and track your orders."
              : "Unable to load orders.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const activeOrder = orders.find((o) => o.id === selectedId) ?? orders[0] ?? null;

  useEffect(() => {
    if (!activeOrder) return;
    let active = true;
    const orderId = activeOrder.id;
    const isTerminal = [
      "delivered",
      "cash_collected",
      "cash_remitted",
      "cancelled",
      "refused_at_door",
      "failed_delivery",
    ].includes(activeOrder.status);

    async function pollTrack() {
      try {
        const res = await fetch(`/api/zippo/v1/orders/${orderId}/track`, {
          headers: {
            Authorization: `Bearer ${window.sessionStorage.getItem("zippo_access_token") ?? ""}`,
          },
        });
        const text = await res.text();
        const match = text.match(/data:\s*(\{.*\})/);
        if (active && match) {
          const parsed = JSON.parse(match[1]) as {
            status?: string;
            rider_location?: { lat: number; lng: number } | null;
          };
          setRiderLoc(parsed.rider_location ?? null);
          if (parsed.status && parsed.status !== activeOrder?.status) {
            const refreshed = await apiFetch<BackendOrder[]>("/v1/orders");
            if (active) setOrders(refreshed);
          }
        }
      } catch {
        // Ignore transient SSE poll errors
      }
    }

    void pollTrack();
    if (isTerminal) {
      return () => {
        active = false;
      };
    }
    const interval = window.setInterval(() => {
      void pollTrack();
    }, 4000);
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [activeOrder]);

  if (loading) {
    return (
      <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px]">
        <p className="text-[12px] text-muted">Loading your orders…</p>
      </div>
    );
  }

  if (authError) {
    return (
      <EmptyState
        title="Sign in to track orders"
        copy={authError}
        action="Sign in"
        onAction={() => router.push("/login")}
      />
    );
  }

  if (!activeOrder) {
    return (
      <EmptyState
        title="No orders yet"
        copy="Once you place a COD gift order, its live status and delivery map will appear here."
        action="Find a gift"
        onAction={() => router.push("/app/gift")}
      />
    );
  }

  const completedSteps = stepIndexForStatus(activeOrder.status);
  const statusLabel = activeOrder.status.replaceAll("_", " ");
  const cashAmount = Math.round(activeOrder.total_php);
  const pins: GeoMapPin[] = [];
  if (activeOrder.vendor_lat != null && activeOrder.vendor_lng != null) {
    pins.push({
      label: "V",
      title: activeOrder.vendor_name || "Vendor pickup",
      lat: activeOrder.vendor_lat,
      lng: activeOrder.vendor_lng,
      tone: "ochre",
    });
  }
  if (activeOrder.recipient_lat != null && activeOrder.recipient_lng != null) {
    pins.push({
      label: "D",
      title: activeOrder.recipient_address || "Drop-off",
      lat: activeOrder.recipient_lat,
      lng: activeOrder.recipient_lng,
      tone: "burgundy",
    });
  }
  if (riderLoc) {
    pins.push({
      label: "R",
      title: "Rider live GPS",
      subtitle: "Out for delivery",
      lat: riderLoc.lat,
      lng: riderLoc.lng,
      tone: "forest",
      pulse: true,
    });
  }

  const routes: GeoMapRoute[] = [];
  const hasVendor = activeOrder.vendor_lat != null && activeOrder.vendor_lng != null;
  const hasRecipient = activeOrder.recipient_lat != null && activeOrder.recipient_lng != null;
  if (riderLoc && hasRecipient) {
    routes.push({
      points: [
        [riderLoc.lat, riderLoc.lng],
        [activeOrder.recipient_lat!, activeOrder.recipient_lng!],
      ],
      tone: "forest",
      label: "Rider to drop-off",
    });
  } else if (hasVendor && hasRecipient) {
    routes.push({
      points: [
        [activeOrder.vendor_lat!, activeOrder.vendor_lng!],
        [activeOrder.recipient_lat!, activeOrder.recipient_lng!],
      ],
      tone: "burgundy",
      label: "Planned delivery route",
    });
  }

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mb-[30px] flex items-end justify-between max-mobile:flex-col max-mobile:items-start max-mobile:gap-[15px]">
        <div>
          <span className={eyebrowClass()}>Your account</span>
          <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
            Orders & delivery
          </h1>
          <p className="text-[12px] leading-[1.7] text-muted">
            Follow fulfillment and COD status independently.
          </p>
        </div>
        <button className={buttonClass()} onClick={() => router.push("/app/gift")}>
          Send another gift
        </button>
      </div>
      {orders.length > 1 && (
        <div className="mb-4 flex flex-wrap gap-2">
          {orders.map((o) => (
            <button
              key={o.id}
              onClick={() => setSelectedId(o.id)}
              className={`rounded-full border px-3 py-1.5 text-[10px] font-bold ${
                o.id === activeOrder.id
                  ? "border-burgundy bg-rose text-burgundy"
                  : "border-line bg-white"
              }`}
            >
              {o.order_code} · {o.product_name || o.recipient_name}
            </button>
          ))}
        </div>
      )}
      <div className="grid grid-cols-[1.1fr_0.9fr] overflow-hidden rounded-[15px] border border-line bg-white max-mobile:grid-cols-1">
        <div className="p-[35px]">
          <StatusPill>{statusLabel}</StatusPill>
          <small className="ml-2.5 text-muted">Order {activeOrder.order_code}</small>
          <h2 className="mb-[5px] mt-[25px]">
            {activeOrder.product_name || `Gift for ${activeOrder.recipient_name}`}
          </h2>
          <p className="text-[11px] text-muted">
            {activeOrder.vendor_name ? `${activeOrder.vendor_name} · ` : ""}
            For {activeOrder.recipient_name} · Payer: {activeOrder.payer_mode.replaceAll("_", " ")}
          </p>
          <div className="mt-[38px] grid grid-cols-5">
            {ORDER_TIMELINE_STEPS.map((step, i) => {
              const done = i < completedSteps;
              return (
                <div
                  className={`relative text-center before:absolute before:-left-1/2 before:top-2 before:h-0.5 before:w-full before:content-[''] first:before:hidden ${
                    done ? "before:bg-burgundy" : "before:bg-[#ddd]"
                  }`}
                  key={step}
                >
                  <i
                    className={`relative z-[1] mx-auto grid h-[18px] w-[18px] place-items-center rounded-full [&_svg]:w-2.5 ${
                      done ? "bg-burgundy text-white" : "bg-[#ddd]"
                    }`}
                  >
                    {i < completedSteps - 1 ? <CheckIcon /> : ""}
                  </i>
                  <span className="mt-[7px] block text-[8px] max-mobile:text-[6px]">{step}</span>
                </div>
              );
            })}
          </div>
        </div>
        <DeliveryMap pins={pins} routes={routes} bottomOverlay>
          <div className="pointer-events-none absolute bottom-[15px] left-[15px] right-[15px] z-[680] flex flex-col rounded-[9px] border border-line bg-white/95 p-3 text-[10px] shadow-sm">
            <strong>{riderLoc ? "Rider live GPS active" : "Tracking starts after pickup"}</strong>
            <span className="mt-[3px] text-[8px] text-muted">
              {riderLoc
                ? `Coordinates: ${riderLoc.lat.toFixed(4)}, ${riderLoc.lng.toFixed(4)}`
                : "Rider location is hidden until pickup."}
            </span>
          </div>
        </DeliveryMap>
      </div>
      <div className="mt-[18px] grid grid-cols-2 gap-[15px] max-mobile:grid-cols-1">
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">
            Fulfillment
          </span>
          <strong className="mt-[9px] block">{statusLabel}</strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">
            {activeOrder.events.length} immutable status event(s) logged
          </p>
        </div>
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">Cash</span>
          <strong className="mt-[9px] block">
            {activeOrder.status === "cash_collected" || activeOrder.status === "cash_remitted"
              ? "Cash collected"
              : "Cash not yet collected"}
          </strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">
            Exact amount due: {peso(cashAmount)}
          </p>
        </div>
      </div>
      {(activeOrder.recipient_pin || activeOrder.proof_photo_url) && (
        <div className="mt-[15px] grid grid-cols-2 gap-[15px] max-mobile:grid-cols-1">
          {activeOrder.recipient_pin && (
            <div className="rounded-[11px] border border-line bg-white p-5">
              <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">
                Recipient delivery PIN
              </span>
              <strong className="mt-2 block font-mono text-[22px] tracking-[0.2em] text-burgundy">
                {activeOrder.recipient_pin}
              </strong>
              <p className="mb-0 mt-1 text-[9px] text-muted">
                The rider will ask for this 4-digit code at delivery.
              </p>
            </div>
          )}
          {activeOrder.proof_photo_url && (
            <div className="rounded-[11px] border border-line bg-white p-5">
              <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">
                Proof of delivery photo
              </span>
              <img
                src={resolveMediaUrl(activeOrder.proof_photo_url) ?? ""}
                alt={`Proof of delivery for ${activeOrder.order_code}`}
                className="mt-2 h-36 w-full rounded-[8px] border border-line object-cover"
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
