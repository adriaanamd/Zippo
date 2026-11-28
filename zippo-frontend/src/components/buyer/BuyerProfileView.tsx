"use client";

import { useState } from "react";
import { CheckIcon } from "@/components/icons/CheckIcon";

const PREFERENCE_ITEMS = [
  "Order status updates",
  "Delivery reminders",
  "Gift ideas and occasions",
] as const;

export function BuyerProfileView() {
  const [saved, setSaved] = useState(false);

  return (
    <div className="orders-page">
      <div className="page-title">
        <div>
          <span className="eyebrow">Buyer account</span>
          <h1>Profile & preferences</h1>
          <p>Manage sample contact details, addresses, notifications, and sessions.</p>
        </div>
      </div>
      <div className="settings-layout">
        <section className="data-card settings-form">
          <span className="eyebrow">Personal details</span>
          <h2>Mika Santos</h2>
          <div className="verified-line">
            <CheckIcon />
            <span>Mobile verified for demo COD orders</span>
          </div>
          <div className="form-grid">
            <label className="field-label">
              Full name
              <input defaultValue="Mika Santos" />
            </label>
            <label className="field-label">
              Mobile
              <input defaultValue="+63 917 ••• 2048" />
            </label>
            <label className="field-label full">
              Email
              <input defaultValue="mika@example.com" />
            </label>
            <label className="field-label full">
              Default address
              <textarea defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City" />
            </label>
          </div>
          <button className="button" onClick={() => setSaved(true)}>
            {saved ? "Changes saved" : "Save profile"}
          </button>
        </section>
        <aside className="data-card">
          <span className="eyebrow">Account controls</span>
          <h2>Preferences</h2>
          {PREFERENCE_ITEMS.map((item, i) => (
            <label className="preference-row" key={item}>
              <span>
                {item}
                <small>{i === 2 ? "Optional marketing" : "Recommended"}</small>
              </span>
              <input type="checkbox" defaultChecked={i < 2} />
            </label>
          ))}
          <hr />
          <h3>Active session</h3>
          <div className="session-row">
            <div>
              <strong>Current browser</strong>
              <small>Olongapo City · Now</small>
            </div>
            <button>Revoke others</button>
          </div>
          <button className="button secondary full">Change password</button>
        </aside>
      </div>
    </div>
  );
}
