"use client";

import { useState } from "react";
import { RIDER_DOCUMENTS } from "@/mock/rider";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function RiderProfileTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className="settings-layout rider-profile">
      <section className="data-card settings-form">
        <span className="eyebrow">Personal details</span>
        <h2>Rider profile</h2>
        <div className="form-grid">
          <label className="field-label">
            Full name
            <input defaultValue="Marco Dela Cruz" />
          </label>
          <label className="field-label">
            Mobile
            <input defaultValue="+63 917 ••• 7834" />
          </label>
          <label className="field-label">
            Vehicle
            <input defaultValue="Honda Click 125i" />
          </label>
          <label className="field-label">
            Plate number
            <input defaultValue="123 •••" />
          </label>
          <label className="field-label full">
            Emergency contact
            <input defaultValue="Maria Dela Cruz · +63 9•• ••• 1120" />
          </label>
        </div>
        <button className="button" onClick={() => setSaved(true)}>
          {saved ? "Saved" : "Save changes"}
        </button>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Verification</span>
        <h2>Documents</h2>
        {RIDER_DOCUMENTS.map((doc) => (
          <div className="document-row" key={doc.title}>
            <CheckIcon />
            <span>
              <strong>{doc.title}</strong>
              <small>{doc.status}</small>
            </span>
          </div>
        ))}
        <button className="button secondary full">Safety & support</button>
      </aside>
    </div>
  );
}
