"use client";

import { useState } from "react";

export function JobOfferCard({ onAccept }: { onAccept: () => void }) {
  const [declined, setDeclined] = useState(false);

  if (declined) {
    return (
      <section className="offline-card">
        <strong>Offer declined safely</strong>
        <p>There is no penalty. We’ll show another suitable offer when available.</p>
        <button className="plain-link" onClick={() => setDeclined(false)}>
          Show sample offer again
        </button>
      </section>
    );
  }

  return (
    <section className="offer-card">
      <div className="offer-top">
        <span className="live-dot">New job offer</span>
        <strong>00:38</strong>
      </div>
      <h2>Mila’s Bakehouse to West Bajac-Bajac</h2>
      <div className="route-list">
        <div>
          <i>1</i>
          <span>
            <small>Pickup · 1.8 km</small>
            <strong>Mila’s Bakehouse</strong>
          </span>
        </div>
        <div>
          <i>2</i>
          <span>
            <small>Drop-off · 3.1 km</small>
            <strong>Rizal Avenue, near city hall</strong>
          </span>
        </div>
      </div>
      <div className="offer-facts">
        <span>
          <small>Delivery window</small>
          <strong>2:30–3:30 PM</strong>
        </span>
        <span>
          <small>Your pay</small>
          <strong>₱105</strong>
        </span>
        <span>
          <small>Cash to collect</small>
          <strong>₱610</strong>
        </span>
      </div>
      <div className="offer-actions">
        <button className="button secondary" onClick={() => setDeclined(true)}>
          Decline
        </button>
        <button className="button" onClick={onAccept}>
          Accept job
        </button>
      </div>
      <p className="safe-note">Declining an unsafe job has no penalty.</p>
    </section>
  );
}
