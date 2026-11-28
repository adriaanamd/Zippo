"use client";

import { useState } from "react";
import { CheckIcon } from "@/components/icons/CheckIcon";

type ReviewDrawerProps = {
  type: "vendor" | "rider";
  name: string;
  onClose: () => void;
  onApprove: () => void;
};

const VENDOR_DOCS = [
  "Business identity",
  "Barangay clearance",
  "Shop address",
  "Owner ID",
] as const;
const RIDER_DOCS = [
  "Driver’s license",
  "Vehicle registration",
  "Government ID",
  "Safety orientation",
] as const;

export function ReviewDrawer({ type, name, onClose, onApprove }: ReviewDrawerProps) {
  const [reason, setReason] = useState("");
  const docs = type === "vendor" ? VENDOR_DOCS : RIDER_DOCS;

  return (
    <div className="action-drawer detail-drawer">
      <div>
        <span className="eyebrow">{type} verification</span>
        <h2>{name}</h2>
        <p>Sample documents are masked and shown for interface review only.</p>
        <div className="document-grid">
          {docs.map((item) => (
            <div className="document-tile" key={item}>
              <CheckIcon />
              <span>
                <strong>{item}</strong>
                <small>Document preview available</small>
              </span>
              <button>View</button>
            </div>
          ))}
        </div>
        <label className="field-label">
          Review note
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Required for rejection or suspension"
          />
        </label>
      </div>
      <div className="drawer-actions">
        <button className="button secondary" onClick={onClose}>
          Close
        </button>
        <button className="button secondary">Reject</button>
        <button className="button" onClick={onApprove}>
          Approve {type}
        </button>
      </div>
    </div>
  );
}
