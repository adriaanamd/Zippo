"use client";

import { useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { RiderOfferDTO } from "@/components/rider/RiderPortal";
import { buttonClass } from "@/lib/styles/primitives";

export function JobOfferCard({
  offer,
  onRefresh,
}: {
  offer: RiderOfferDTO;
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [busy, setBusy] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState<number>(() =>
    Math.max(0, Math.ceil((new Date(offer.expires_at).getTime() - Date.now()) / 1000)),
  );

  useEffect(() => {
    const updateRemaining = () => {
      const rem = Math.max(
        0,
        Math.ceil((new Date(offer.expires_at).getTime() - Date.now()) / 1000),
      );
      setSecondsLeft(rem);
      return rem;
    };
    if (updateRemaining() === 0) return;
    const timer = window.setInterval(() => {
      if (updateRemaining() === 0) {
        window.clearInterval(timer);
        void onRefresh();
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [offer.expires_at, onRefresh]);

  const handleAccept = async () => {
    setBusy(true);
    try {
      await apiFetch(`/v1/rider/offers/${offer.id}/accept`, { method: "POST" });
      showNotice(`Accepted job ${offer.order_code}.`);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to accept offer.");
    } finally {
      setBusy(false);
    }
  };

  const handleDecline = async () => {
    setBusy(true);
    try {
      await apiFetch(`/v1/rider/offers/${offer.id}/decline`, { method: "POST" });
      showNotice("Offer declined.");
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to decline offer.");
    } finally {
      setBusy(false);
    }
  };

  const windowLabel =
    offer.window_start && offer.window_end
      ? `${new Date(offer.window_start).toLocaleTimeString([], {
          hour: "numeric",
          minute: "2-digit",
        })}–${new Date(offer.window_end).toLocaleTimeString([], {
          hour: "numeric",
          minute: "2-digit",
        })}`
      : "Scheduled window";

  return (
    <section className="rounded-[15px] border border-line bg-white p-[25px] shadow-[0_12px_30px_rgba(50,20,20,0.06)]">
      <div className="flex justify-between">
        <span className="text-[10px] font-extrabold text-burgundy">
          Dispatch offer · {offer.order_code}
        </span>
        <strong className={secondsLeft <= 10 ? "text-crimson" : "text-ink"}>
          {secondsLeft > 0 ? `Expires in ${secondsLeft}s` : "Expiring…"}
        </strong>
      </div>
      <h2 className="my-5 text-[20px]">
        {offer.vendor_name} to {offer.recipient_address}
      </h2>
      <div className="grid gap-0">
        <div className="relative flex gap-3 pb-5">
          <i className="grid h-[25px] w-[25px] flex-none place-items-center rounded-full border border-burgundy text-[9px] font-extrabold not-italic text-burgundy">
            1
          </i>
          <span className="flex flex-col">
            <small className="mb-1 text-[8px] text-muted">Pickup · {offer.vendor_area}</small>
            <strong className="text-[11px]">{offer.vendor_name}</strong>
          </span>
        </div>
        <div className="relative flex gap-3 pb-5">
          <i className="grid h-[25px] w-[25px] flex-none place-items-center rounded-full border border-burgundy text-[9px] font-extrabold not-italic text-burgundy">
            2
          </i>
          <span className="flex flex-col">
            <small className="mb-1 text-[8px] text-muted">Drop-off · {offer.recipient_name}</small>
            <strong className="text-[11px]">{offer.recipient_address}</strong>
          </span>
        </div>
      </div>
      <div className="grid grid-cols-3 rounded-[10px] bg-warm p-3.5 max-mobile:grid-cols-1 max-mobile:gap-2.5">
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Delivery window</small>
          <strong className="mt-[5px] text-[10px]">{windowLabel}</strong>
        </span>
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Delivery fee</small>
          <strong className="mt-[5px] text-[10px]">
            {peso(Math.round(offer.delivery_fee_centavos / 100))}
          </strong>
        </span>
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Cash to collect</small>
          <strong className="mt-[5px] text-[10px]">
            {peso(Math.round(offer.total_centavos / 100))}
          </strong>
        </span>
      </div>
      <div className="mt-[17px] grid grid-cols-[1fr_2fr] gap-[9px]">
        <button
          className={buttonClass({ variant: "secondary" })}
          disabled={busy}
          onClick={() => void handleDecline()}
        >
          Decline
        </button>
        <button
          className={buttonClass()}
          disabled={busy}
          onClick={() => void handleAccept()}
        >
          Accept job
        </button>
      </div>
      <p className="mb-0 mt-[11px] text-center text-[8px] text-muted">
        Declining an unsafe job has no penalty.
      </p>
    </section>
  );
}
