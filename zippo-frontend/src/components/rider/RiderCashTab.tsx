"use client";

import { useState } from "react";
import { RIDER_CASH_LEDGER } from "@/mock/rider";

export function RiderCashTab() {
  const [submitted, setSubmitted] = useState(false);

  return (
    <>
      <div className="cash-balance-card">
        <span>Cash currently held</span>
        <strong>₱1,080</strong>
        <div>
          <span>Demo carry limit</span>
          <b>₱5,000</b>
        </div>
        <div className="cash-meter">
          <i />
        </div>
        <small>22% of configurable pilot limit</small>
      </div>
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Collection ledger</span>
            <h2>Today’s cash</h2>
          </div>
          <span className="status-pill">Balanced</span>
        </div>
        {RIDER_CASH_LEDGER.map((entry) => (
          <div className="cash-row" key={entry.orderId}>
            <div>
              <strong>{entry.orderId}</strong>
              <small>{entry.payer}</small>
            </div>
            <b>{entry.amount}</b>
            <span>{entry.status}</span>
          </div>
        ))}
        <div className="remit-box">
          <div>
            <strong>End-of-shift remittance</strong>
            <p>Submit a simulated handover reference for operations review.</p>
          </div>
          <button className="button" disabled={submitted} onClick={() => setSubmitted(true)}>
            {submitted ? "Submitted for review" : "Submit remittance"}
          </button>
        </div>
      </section>
    </>
  );
}
