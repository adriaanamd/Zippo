"use client";

import { useState } from "react";
import { buttonClass, plainLinkClass } from "@/lib/styles/primitives";

export function JobOfferCard({ onAccept }: { onAccept: () => void }) {
  const [declined, setDeclined] = useState(false);

  if (declined) {
    return (
      <section className="my-5 rounded-[12px] border border-dashed border-[#d4ccca] bg-white p-[26px] text-center">
        <strong>Offer declined safely</strong>
        <p className="my-[7px] text-[9px] text-muted">
          There is no penalty. We’ll show another suitable offer when available.
        </p>
        <button className={plainLinkClass} onClick={() => setDeclined(false)}>
          Show sample offer again
        </button>
      </section>
    );
  }

  return (
    <section className="rounded-[15px] border border-line bg-white p-[25px] shadow-[0_12px_30px_rgba(50,20,20,0.06)]">
      <div className="flex justify-between">
        <span className="text-[10px] font-extrabold text-burgundy">New job offer</span>
        <strong>00:38</strong>
      </div>
      <h2 className="my-5 text-[20px]">Mila’s Bakehouse to West Bajac-Bajac</h2>
      <div className="grid gap-0">
        <div className="relative flex gap-3 pb-5">
          <i className="grid h-[25px] w-[25px] flex-none place-items-center rounded-full border border-burgundy text-[9px] font-extrabold not-italic text-burgundy">
            1
          </i>
          <span className="flex flex-col">
            <small className="mb-1 text-[8px] text-muted">Pickup · 1.8 km</small>
            <strong className="text-[11px]">Mila’s Bakehouse</strong>
          </span>
        </div>
        <div className="relative flex gap-3 pb-5">
          <i className="grid h-[25px] w-[25px] flex-none place-items-center rounded-full border border-burgundy text-[9px] font-extrabold not-italic text-burgundy">
            2
          </i>
          <span className="flex flex-col">
            <small className="mb-1 text-[8px] text-muted">Drop-off · 3.1 km</small>
            <strong className="text-[11px]">Rizal Avenue, near city hall</strong>
          </span>
        </div>
      </div>
      <div className="grid grid-cols-3 rounded-[10px] bg-warm p-3.5 max-mobile:grid-cols-1 max-mobile:gap-2.5">
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Delivery window</small>
          <strong className="mt-[5px] text-[10px]">2:30–3:30 PM</strong>
        </span>
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Your pay</small>
          <strong className="mt-[5px] text-[10px]">₱105</strong>
        </span>
        <span className="flex flex-col">
          <small className="text-[8px] text-muted">Cash to collect</small>
          <strong className="mt-[5px] text-[10px]">₱610</strong>
        </span>
      </div>
      <div className="mt-[17px] grid grid-cols-[1fr_2fr] gap-[9px]">
        <button className={buttonClass({ variant: "secondary" })} onClick={() => setDeclined(true)}>
          Decline
        </button>
        <button className={buttonClass()} onClick={onAccept}>
          Accept job
        </button>
      </div>
      <p className="mb-0 mt-[11px] text-center text-[8px] text-muted">
        Declining an unsafe job has no penalty.
      </p>
    </section>
  );
}
