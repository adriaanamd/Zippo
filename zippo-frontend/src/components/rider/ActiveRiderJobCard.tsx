"use client";

import { useState } from "react";
import { RIDER_JOB_STAGES } from "@/mock/rider";
import { buttonClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { StatusPill } from "@/components/ui/StatusPill";

const STAGE_COPY = [
  "Order is ready. Confirm the order code before pickup.",
  "You arrived. Check packaging and confirm pickup.",
  "Deliver within the 2:30–3:30 PM window.",
  "Collect exactly ₱610 in cash from the buyer.",
  "Proof and cash have been recorded in this demo.",
] as const;

export function ActiveRiderJobCard() {
  const [stage, setStage] = useState(0);

  return (
    <section className="rounded-[15px] border border-line bg-white p-[25px] shadow-[0_12px_30px_rgba(50,20,20,0.06)]">
      <div className="flex justify-between">
        <StatusPill>Active job</StatusPill>
        <strong>ZP-240117</strong>
      </div>
      <h2 className="my-5 text-[20px]">
        {stage < 2 ? "Mila’s Bakehouse" : "Rizal Avenue drop-off"}
      </h2>
      <p>{STAGE_COPY[stage]}</p>
      <div className="my-[25px] grid grid-cols-5">
        {RIDER_JOB_STAGES.map((label, i) => {
          const done = i <= stage;
          return (
            <span
              className={`relative text-center before:absolute before:-left-1/2 before:top-3 before:h-0.5 before:w-full before:content-[''] first:before:hidden ${
                done ? "before:bg-burgundy" : "before:bg-[#ded9d8]"
              }`}
              key={label}
            >
              <i
                className={`relative z-[1] mx-auto grid h-[25px] w-[25px] place-items-center rounded-full text-[8px] not-italic [&_svg]:w-[11px] ${
                  done ? "bg-burgundy text-white" : "bg-[#eee]"
                }`}
              >
                {i < stage ? <CheckIcon /> : i + 1}
              </i>
              <small className="mt-1.5 block text-[6px] text-muted">{label}</small>
            </span>
          );
        })}
      </div>
      {stage < 4 ? (
        <button className={buttonClass({ full: true })} onClick={() => setStage(stage + 1)}>
          {RIDER_JOB_STAGES[stage + 1]}
        </button>
      ) : (
        <div className="flex items-center gap-2.5 rounded-[10px] bg-[#eff8f2] p-3.5 text-forest">
          <CheckIcon />
          <span className="flex flex-col text-[10px]">
            <strong>Job complete</strong>
            <small className="mt-0.5 text-[8px]">₱610 added to your rider cash balance.</small>
          </span>
        </div>
      )}
    </section>
  );
}
