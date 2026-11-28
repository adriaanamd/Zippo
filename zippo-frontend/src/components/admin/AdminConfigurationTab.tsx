"use client";

import { useState } from "react";
import { ADMIN_CONFIG_VERSIONS } from "@/mock/admin";

export function AdminConfigurationTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className="settings-layout">
      <section className="data-card settings-form">
        <span className="eyebrow">Versioned configuration</span>
        <h2>Marketplace controls</h2>
        <div className="form-grid">
          <label className="field-label">
            Vendor commission (%)
            <input type="number" defaultValue="12" />
          </label>
          <label className="field-label">
            Service fee (PHP)
            <input type="number" defaultValue="15" />
          </label>
          <label className="field-label">
            Rider offer timeout (seconds)
            <input type="number" defaultValue="45" />
          </label>
          <label className="field-label">
            Rider cash limit (PHP)
            <input type="number" defaultValue="5000" />
          </label>
          <label className="field-label">
            New buyer COD limit
            <input type="number" defaultValue="1500" />
          </label>
          <label className="field-label">
            M2 exploration rate (%)
            <input type="number" defaultValue="10" />
          </label>
        </div>
        <button className="button" onClick={() => setSaved(true)}>
          {saved ? "Configuration saved" : "Save new version"}
        </button>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Version history</span>
        <h2>Recent changes</h2>
        {ADMIN_CONFIG_VERSIONS.map((item) => (
          <div className="config-version" key={item.version}>
            <strong>{item.version}</strong>
            <div>
              <span>{item.meta}</span>
              <small>{item.summary}</small>
            </div>
          </div>
        ))}
      </aside>
    </div>
  );
}
