"use client";

import { useState } from "react";
import { ADMIN_ZONES } from "@/mock/admin";

export function AdminZonesTab() {
  const [zone, setZone] = useState("Central Olongapo");

  return (
    <div className="dispatch-layout">
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Mock service map</span>
            <h2>{zone}</h2>
          </div>
          <span className="status-pill">No real routability</span>
        </div>
        <div className="map-mock dispatch-map">
          <div className="zone-shape" />
          <div className="road one" />
          <div className="road two" />
          <span className="map-pin vendor">Z</span>
          <div className="map-badge">Illustrative service boundary</div>
        </div>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Zone controls</span>
        <h2>Fee bands</h2>
        {ADMIN_ZONES.map((item) => (
          <button
            className={`zone-row ${zone === item.name ? "active" : ""}`}
            onClick={() => setZone(item.name)}
            key={item.name}
          >
            <span>
              <strong>{item.name}</strong>
              <small>{item.feeNote}</small>
            </span>
            <b>{zone === item.name ? "Selected" : "View"}</b>
          </button>
        ))}
        <button className="button full">Save zone version</button>
      </aside>
    </div>
  );
}
