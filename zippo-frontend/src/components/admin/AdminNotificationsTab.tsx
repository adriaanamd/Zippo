"use client";

import { useState } from "react";
import { ADMIN_NOTIFICATIONS } from "@/mock/admin";

export function AdminNotificationsTab() {
  const [sent, setSent] = useState(false);

  return (
    <div className="settings-layout">
      <section className="data-card">
        <span className="eyebrow">Message center</span>
        <h2>Send a demo notification</h2>
        <label className="field-label">
          Audience
          <select>
            <option>All online riders</option>
            <option>Active vendors</option>
            <option>Customer on order</option>
          </select>
        </label>
        <label className="field-label">
          Message
          <textarea placeholder="Write an operational update…" />
        </label>
        <button className="button" onClick={() => setSent(true)}>
          {sent ? "Queued for demo delivery" : "Review and queue"}
        </button>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Delivery health</span>
        <h2>Recent messages</h2>
        {ADMIN_NOTIFICATIONS.map((item) => (
          <div className="notification-row" key={item.title}>
            <div>
              <strong>{item.title}</strong>
              <small>{item.time}</small>
            </div>
            <span className={`status-pill ${item.status === "Retrying" ? "urgent" : ""}`}>
              {item.status}
            </span>
          </div>
        ))}
      </aside>
    </div>
  );
}
