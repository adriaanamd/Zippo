"use client";

import { useState } from "react";
import { RIDER_JOB_STAGES } from "@/mock/rider";
import { CheckIcon } from "@/components/icons/CheckIcon";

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
    <section className="offer-card active-job">
      <div className="offer-top">
        <span className="status-pill">Active job</span>
        <strong>ZP-240117</strong>
      </div>
      <h2>{stage < 2 ? "Mila’s Bakehouse" : "Rizal Avenue drop-off"}</h2>
      <p>{STAGE_COPY[stage]}</p>
      <div className="job-progress">
        {RIDER_JOB_STAGES.map((label, i) => (
          <span className={i <= stage ? "done" : ""} key={label}>
            <i>{i < stage ? <CheckIcon /> : i + 1}</i>
            <small>{label}</small>
          </span>
        ))}
      </div>
      {stage < 4 ? (
        <button className="button full" onClick={() => setStage(stage + 1)}>
          {RIDER_JOB_STAGES[stage + 1]}
        </button>
      ) : (
        <div className="completion-banner">
          <CheckIcon />
          <span>
            <strong>Job complete</strong>
            <small>₱610 added to your rider cash balance.</small>
          </span>
        </div>
      )}
    </section>
  );
}
