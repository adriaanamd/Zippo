"use client";

import { VENDOR_VERIFICATIONS } from "@/mock/vendor";
import { CheckIcon } from "@/components/icons/CheckIcon";

type VendorStoreTabProps = {
  storeOpen: boolean;
  onToggleStore: () => void;
};

export function VendorStoreTab({ storeOpen, onToggleStore }: VendorStoreTabProps) {
  return (
    <div className="settings-layout">
      <section className="data-card settings-form">
        <span className="eyebrow">Store profile</span>
        <h2>Public information</h2>
        <div className="form-grid">
          <label className="field-label">
            Shop name
            <input defaultValue="Mila’s Bakehouse" />
          </label>
          <label className="field-label">
            Phone
            <input defaultValue="+63 917 ••• 6612" />
          </label>
          <label className="field-label full">
            Description
            <textarea defaultValue="Celebration cakes and pastries baked in small batches in Olongapo City." />
          </label>
          <label className="field-label full">
            Address
            <input defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City" />
          </label>
          <label className="field-label">
            Weekday hours
            <input defaultValue="8:00 AM – 7:00 PM" />
          </label>
          <label className="field-label">
            Orders per hour
            <input type="number" defaultValue="8" />
          </label>
        </div>
        <button className="button">Save store profile</button>
      </section>
      <aside className="data-card store-preview">
        <span className="eyebrow">Operations</span>
        <h2>Store availability</h2>
        <div className={`availability-card ${storeOpen ? "" : "paused"}`}>
          <i />
          <div>
            <strong>{storeOpen ? "Open for orders" : "Temporarily paused"}</strong>
            <span>
              {storeOpen ? "4 slots available this hour" : "Buyers cannot place new orders"}
            </span>
          </div>
        </div>
        <button className="button secondary full" onClick={onToggleStore}>
          {storeOpen ? "Pause store" : "Reopen store"}
        </button>
        <hr />
        <h3>Verification</h3>
        {VENDOR_VERIFICATIONS.map((doc) => (
          <div className="document-row" key={doc.title}>
            <CheckIcon />
            <span>
              <strong>{doc.title}</strong>
              <small>{doc.note}</small>
            </span>
          </div>
        ))}
      </aside>
    </div>
  );
}
