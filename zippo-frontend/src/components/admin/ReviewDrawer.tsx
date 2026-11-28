"use client";

import { useState } from "react";
import {
  buttonClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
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
    <div className={drawerClass}>
      <div className="relative z-[1]">
        <span className={eyebrowClass()}>{type} verification</span>
        <h2 className="font-serif text-[30px] font-normal">{name}</h2>
        <p>Sample documents are masked and shown for interface review only.</p>
        <div className="my-5 grid grid-cols-2 gap-2 max-mobile:grid-cols-1">
          {docs.map((item) => (
            <div
              className="grid grid-cols-[18px_1fr_auto] items-center gap-2 rounded-[8px] border border-line p-[11px] [&_svg]:w-3.5 [&_svg]:text-forest"
              key={item}
            >
              <CheckIcon />
              <span className="flex flex-col text-[8px]">
                <strong>{item}</strong>
                <small className="mt-[3px] text-[6px] text-muted">Document preview available</small>
              </span>
              <button className="border-0 bg-transparent text-[7px] font-bold text-burgundy">
                View
              </button>
            </div>
          ))}
        </div>
        <label className={fieldLabelClass}>
          Review note
          <textarea
            className={`${fieldInputClass} min-h-[100px]`}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Required for rejection or suspension"
          />
        </label>
      </div>
      <div className={drawerActionsClass}>
        <button className={buttonClass({ variant: "secondary" })} onClick={onClose}>
          Close
        </button>
        <button className={buttonClass({ variant: "secondary" })}>Reject</button>
        <button className={buttonClass()} onClick={onApprove}>
          Approve {type}
        </button>
      </div>
    </div>
  );
}
