"use client";

import { useState } from "react";
import { ADMIN_AUDIT_EVENTS } from "@/mock/admin";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  searchInputClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

export function AdminAuditTab() {
  const [filter, setFilter] = useState("All events");

  return (
    <>
      <div className={workspaceToolbarClass}>
        <select
          className={searchInputClass}
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option>All events</option>
          <option>Admin actions</option>
          <option>System events</option>
          <option>Financial events</option>
        </select>
        <input className={searchInputClass} placeholder="Search actor, action, reference…" />
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Read-only</span>
            <h2 className="m-0 text-[23px]">Audit event stream</h2>
          </div>
          <StatusPill>Append-only demo</StatusPill>
        </div>
        <div>
          {ADMIN_AUDIT_EVENTS.map((event) => (
            <div
              className="grid grid-cols-[65px_1fr_1.4fr_80px] items-center gap-3 border-t border-line py-3.5 text-[8px] max-mobile:grid-cols-[50px_1fr]"
              key={event.time + event.action}
            >
              <span className="text-muted">{event.time}</span>
              <div className="flex flex-col">
                <strong>{event.action}</strong>
                <small className="mt-[3px] text-muted">
                  {event.actor} · {event.reference}
                </small>
              </div>
              <p className="m-0 text-[8px] max-mobile:col-start-2">{event.summary}</p>
              <button className="border-0 bg-transparent text-[7px] font-bold text-burgundy max-mobile:col-start-2 max-mobile:text-left">
                View changes
              </button>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
