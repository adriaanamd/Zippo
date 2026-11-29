"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api/client";
import type { AdminAuditLogDTO } from "@/components/admin/AdminPortal";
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
  const [query, setQuery] = useState("");
  const [events, setEvents] = useState<AdminAuditLogDTO[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    const res = await apiFetch<AdminAuditLogDTO[]>("/v1/admin/audit-logs");
    setEvents(res);
  }, []);

  useEffect(() => {
    void loadLogs().catch(() => {});
  }, [loadLogs]);

  const filtered = events.filter((ev) => {
    if (filter === "Vendor & rider" && !ev.action.startsWith("vendor.") && !ev.action.startsWith("rider.")) {
      return false;
    }
    if (filter === "Config & flags" && !ev.action.startsWith("config.") && !ev.action.startsWith("feature_flag.")) {
      return false;
    }
    if (filter === "Cash & orders" && !ev.action.startsWith("cash.") && !ev.action.startsWith("order.")) {
      return false;
    }
    const q = query.trim().toLowerCase();
    return (
      !q ||
      ev.action.toLowerCase().includes(q) ||
      ev.actor_name.toLowerCase().includes(q) ||
      ev.target_id.toLowerCase().includes(q)
    );
  });

  return (
    <>
      <div className={workspaceToolbarClass}>
        <select
          className={searchInputClass}
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option>All events</option>
          <option>Vendor & rider</option>
          <option>Config & flags</option>
          <option>Cash & orders</option>
        </select>
        <input
          className={searchInputClass}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search actor, action, reference…"
        />
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Read-only</span>
            <h2 className="m-0 text-[23px]">Audit event stream ({filtered.length})</h2>
          </div>
          <StatusPill>Immutable Postgres log</StatusPill>
        </div>
        <div>
          {filtered.length === 0 ? (
            <p className="py-6 text-center text-[10px] text-muted">No audit log entries yet.</p>
          ) : (
            filtered.map((event) => (
              <div className="border-t border-line py-3.5 text-[8px]" key={event.id}>
                <div className="grid grid-cols-[95px_1fr_1.4fr_80px] items-center gap-3 max-mobile:grid-cols-[75px_1fr]">
                  <span className="text-muted">
                    {new Date(event.created_at).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </span>
                  <div className="flex flex-col">
                    <strong>{event.action}</strong>
                    <small className="mt-[3px] text-muted">
                      {event.actor_name} · {event.target_type}
                    </small>
                  </div>
                  <p className="m-0 truncate text-[8px] max-mobile:col-start-2">
                    Target: {event.target_id}
                  </p>
                  <button
                    className="border-0 bg-transparent text-[7px] font-bold text-burgundy max-mobile:col-start-2 max-mobile:text-left"
                    onClick={() => setExpandedId(expandedId === event.id ? null : event.id)}
                  >
                    {expandedId === event.id ? "Hide diff" : "View changes"}
                  </button>
                </div>
                {expandedId === event.id && (
                  <pre className="mt-2 overflow-x-auto rounded-[6px] bg-warm p-2.5 text-[8px]">
                    {JSON.stringify(
                      { before: event.before_state, after: event.after_state },
                      null,
                      2,
                    )}
                  </pre>
                )}
              </div>
            ))
          )}
        </div>
      </section>
    </>
  );
}
