"use client";

import { useState } from "react";
import { ADMIN_AUDIT_EVENTS } from "@/mock/admin";

export function AdminAuditTab() {
  const [filter, setFilter] = useState("All events");

  return (
    <>
      <div className="workspace-toolbar">
        <select className="search-input" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option>All events</option>
          <option>Admin actions</option>
          <option>System events</option>
          <option>Financial events</option>
        </select>
        <input className="search-input" placeholder="Search actor, action, reference…" />
      </div>
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Read-only</span>
            <h2>Audit event stream</h2>
          </div>
          <span className="status-pill">Append-only demo</span>
        </div>
        <div className="audit-list">
          {ADMIN_AUDIT_EVENTS.map((event) => (
            <div className="audit-event" key={event.time + event.action}>
              <span>{event.time}</span>
              <div>
                <strong>{event.action}</strong>
                <small>
                  {event.actor} · {event.reference}
                </small>
              </div>
              <p>{event.summary}</p>
              <button>View changes</button>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
