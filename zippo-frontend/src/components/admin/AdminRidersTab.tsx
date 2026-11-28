"use client";

import { useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { ADMIN_RIDERS } from "@/mock/admin";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  searchInputClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";
import { ReviewDrawer } from "@/components/admin/ReviewDrawer";

const RIDER_FLEET_STATS: StatMetric[] = [
  { label: "Online now", value: "12", note: "8 available" },
  { label: "On delivery", value: "4", note: "2 near window end" },
  { label: "Pending review", value: "3", note: "Documents incomplete" },
  { label: "Cash-limit alerts", value: "1", note: "Remittance required" },
];

const RIDER_REVIEW_COLS = "min-w-[720px] grid-cols-[1.2fr_0.8fr_0.8fr_0.8fr_0.9fr_0.5fr]";

export function AdminRidersTab() {
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {RIDER_FLEET_STATS.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Fleet</span>
            <h2 className="m-0 text-[23px]">Rider availability</h2>
          </div>
          <input className={searchInputClass} placeholder="Search rider…" />
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${RIDER_REVIEW_COLS}`}>
            <span>Rider</span>
            <span>Shift</span>
            <span>Jobs</span>
            <span>Cash held</span>
            <span>Verification</span>
            <span />
          </div>
          {ADMIN_RIDERS.map((rider) => (
            <button
              className={`${tableRowClass} ${RIDER_REVIEW_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
              onClick={() => setSelected(rider.name)}
              key={rider.name}
            >
              <strong>{rider.name}</strong>
              <span>{rider.shift}</span>
              <span>{rider.jobs}</span>
              <strong>{rider.cashHeld}</strong>
              <StatusPill urgent={rider.verification !== "Verified"}>
                {rider.verification}
              </StatusPill>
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
