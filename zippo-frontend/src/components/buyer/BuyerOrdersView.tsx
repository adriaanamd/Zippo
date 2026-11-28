"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ORDER_TIMELINE_STEPS } from "@/mock/orders";
import { apiFetch, type BackendOrder } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { MockMap } from "@/components/ui/MockMap";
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
  const [latestOrder, setLatestOrder] = useState<BackendOrder | null>(null);
  const [riderLoc, setRiderLoc] = useState<{ lat: number; lng: number } | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const orders = await apiFetch<BackendOrder[]>("/v1/orders");
        if (active && orders.length > 0) {
          setLatestOrder(orders[0]);
        }
      } catch {
        // Fallback to sample UI if unauthenticated or offline
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!latestOrder) return;
    let active = true;
    async function pollTrack() {
      try {
        const res = await fetch(`/api/zippo/v1/orders/${latestOrder?.id}/track`, {
          headers: {
            Authorization: `Bearer ${window.sessionStorage.getItem("zippo_access_token") ?? ""}`,
          },
        });
        const text = await res.text();
        const match = text.match(/data:\s*(\{.*\})/);
        if (active && match) {
          const parsed = JSON.parse(match[1]) as {
            rider_location?: { lat: number; lng: number } | null;
          };
          setRiderLoc(parsed.rider_location ?? null);
        }
      } catch {
        // ignore stream read errors in fallback mode
      }
    }
    void pollTrack();
    return () => {
      active = false;
    };
  }, [latestOrder]);

  const completedSteps = latestOrder ? stepIndexForStatus(latestOrder.status) : 3;
  const statusLabel = latestOrder ? latestOrder.status.replaceAll("_", " ") : "Preparing";
  const orderCode = latestOrder?.order_code ?? "ZP-240118";
  const cashAmount = latestOrder ? Math.round(latestOrder.total_php) : 555;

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
      <div className="grid grid-cols-[1.1fr_0.9fr] overflow-hidden rounded-[15px] border border-line bg-white max-mobile:grid-cols-1">
        <div className="p-[35px]">
          <StatusPill>{statusLabel}</StatusPill>
          <small className="ml-2.5 text-muted">Order {orderCode}</small>
          <h2 className="mb-[5px] mt-[25px]">
            {latestOrder ? `For ${latestOrder.recipient_name}` : "Blush Garden Bouquet"}
          </h2>
          <p className="text-[11px] text-muted">
            {latestOrder
              ? `Payer mode: ${latestOrder.payer_mode}`
              : "Harbor Blooms · Today, estimated 2:00–3:00 PM"}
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
        <MockMap
          pins={[
            { label: "V", className: "left-[25%] top-[35%]" },
            { label: "D", className: "left-[70%] top-[60%]" },
          ]}
        >
          <div className="absolute bottom-[15px] left-[15px] right-[15px] z-[3] flex flex-col rounded-[9px] bg-white p-3 text-[10px]">
            <strong>
              {riderLoc ? "Rider live GPS active" : "Tracking starts after pickup"}
            </strong>
            <span className="mt-[3px] text-[8px] text-muted">
              {riderLoc
                ? `Coordinates: ${riderLoc.lat.toFixed(4)}, ${riderLoc.lng.toFixed(4)}`
                : "Rider location is hidden until pickup."}
            </span>
          </div>
        </MockMap>
      </div>
      <div className="mt-[18px] grid grid-cols-2 gap-[15px] max-mobile:grid-cols-1">
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">
            Fulfillment
          </span>
          <strong className="mt-[9px] block">{statusLabel}</strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">
            {latestOrder
              ? `${latestOrder.events.length} immutable status event(s) logged`
              : "Estimated ready time: 1:35 PM"}
          </p>
        </div>
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">Cash</span>
          <strong className="mt-[9px] block">
            {latestOrder?.status === "cash_collected" || latestOrder?.status === "cash_remitted"
              ? "Cash collected"
              : "Cash not yet collected"}
          </strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">
            Exact amount due: {peso(cashAmount)}
          </p>
        </div>
      </div>
    </div>
  );
}
