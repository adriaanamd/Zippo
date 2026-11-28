"use client";

import { useState } from "react";
import { VENDOR_ALERT_PREFERENCES } from "@/mock/vendor";

export function VendorSettingsTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className="settings-layout">
      <section className="data-card">
        <span className="eyebrow">Notifications</span>
        <h2>Order alerts</h2>
        {VENDOR_ALERT_PREFERENCES.map((item) => (
          <label className="preference-row" key={item}>
            <span>
              {item}
              <small>Push and web notification</small>
            </span>
            <input type="checkbox" defaultChecked />
          </label>
        ))}
        <button className="button" onClick={() => setSaved(true)}>
          {saved ? "Preferences saved" : "Save preferences"}
        </button>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Staff access</span>
        <h2>Team members</h2>
        <div className="session-row">
          <div>
            <strong>Mila Ramos</strong>
            <small>Owner · Full access</small>
          </div>
          <span className="status-pill">Active</span>
        </div>
        <div className="session-row">
          <div>
            <strong>Joana M.</strong>
            <small>Staff · Orders only</small>
          </div>
          <button>Edit</button>
        </div>
        <button className="button secondary full">Invite staff member</button>
      </aside>
    </div>
  );
}
