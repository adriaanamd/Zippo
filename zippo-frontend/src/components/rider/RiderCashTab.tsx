"use client";

import { useState } from "react";
import { RIDER_CASH_LEDGER } from "@/mock/rider";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

export function RiderCashTab() {
  const [submitted, setSubmitted] = useState(false);

  return (
    <>
      <div className="mb-[15px] rounded-[14px] bg-burgundy p-[25px] text-white">
        <span className="text-[9px] text-[#ecc8cc]">Cash currently held</span>
        <strong className="mb-5 mt-[7px] block font-serif text-[42px] font-normal">₱1,080</strong>
        <div className="flex justify-between text-[8px]">
          <span>Demo carry limit</span>
          <b>₱5,000</b>
        </div>
        <div className="my-2 h-[7px] overflow-hidden rounded-full bg-[#ffffff2b]">
          <i className="block h-full w-[22%] rounded-full bg-white" />
        </div>
        <small className="text-[7px] text-[#ecc8cc]">22% of configurable pilot limit</small>
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Collection ledger</span>
            <h2 className="m-0 text-[23px]">Today’s cash</h2>
          </div>
          <StatusPill>Balanced</StatusPill>
        </div>
        {RIDER_CASH_LEDGER.map((entry) => (
          <div
            className="grid grid-cols-[1fr_auto_80px] items-center gap-3 border-t border-line py-3.5 text-[9px]"
            key={entry.orderId}
          >
            <div className="flex flex-col">
              <strong>{entry.orderId}</strong>
              <small className="mt-[3px] text-muted">{entry.payer}</small>
            </div>
            <b>{entry.amount}</b>
            <span className="text-forest">{entry.status}</span>
          </div>
        ))}
        <div className="mt-[15px] flex items-center justify-between gap-[15px] rounded-[10px] bg-warm p-[15px] max-mobile:flex-col max-mobile:items-start">
          <div>
            <strong>End-of-shift remittance</strong>
            <p className="mb-0 mt-1 text-[8px] text-muted">
              Submit a simulated handover reference for operations review.
            </p>
          </div>
          <button
            className={buttonClass({ size: "xs", className: "px-[11px] text-[8px]" })}
            disabled={submitted}
            onClick={() => setSubmitted(true)}
          >
            {submitted ? "Submitted for review" : "Submit remittance"}
          </button>
        </div>
      </section>
    </>
  );
}
