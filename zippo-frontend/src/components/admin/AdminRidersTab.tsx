"use client";

import { useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { ADMIN_RIDERS } from "@/mock/admin";
import { StatCard } from "@/components/ui/StatCard";
import { ReviewDrawer } from "@/components/admin/ReviewDrawer";

const RIDER_FLEET_STATS: StatMetric[] = [
  { label: "Online now", value: "12", note: "8 available" },
  { label: "On delivery", value: "4", note: "2 near window end" },
  { label: "Pending review", value: "3", note: "Documents incomplete" },
  { label: "Cash-limit alerts", value: "1", note: "Remittance required" },
];

export function AdminRidersTab() {
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <>
      <div className="stat-grid admin">
        {RIDER_FLEET_STATS.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Fleet</span>
            <h2>Rider availability</h2>
          </div>
          <input className="search-input" placeholder="Search rider…" />
        </div>
        <div className="responsive-table">
          <div className="table-head rider-review-cols">
            <span>Rider</span>
            <span>Shift</span>
            <span>Jobs</span>
            <span>Cash held</span>
            <span>Verification</span>
            <span />
          </div>
          {ADMIN_RIDERS.map((rider) => (
            <button
              className="table-row rider-review-cols clickable"
              onClick={() => setSelected(rider.name)}
              key={rider.name}
            >
              <strong>{rider.name}</strong>
              <span>{rider.shift}</span>
              <span>{rider.jobs}</span>
              <strong>{rider.cashHeld}</strong>
              <span className={`status-pill ${rider.verification !== "Verified" ? "urgent" : ""}`}>
                {rider.verification}
              </span>
              <b>Inspect</b>
            </button>
          ))}
        </div>
      </section>
      {selected && (
        <ReviewDrawer
          type="rider"
          name={selected}
          onClose={() => setSelected(null)}
          onApprove={() => setSelected(null)}
        />
      )}
    </>
  );
}
