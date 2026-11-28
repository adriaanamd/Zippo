"use client";

import { VENDOR_VERIFICATIONS } from "@/mock/vendor";
import {
  buttonClass,
  dataCardClass,
  documentRowClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

type VendorStoreTabProps = {
  storeOpen: boolean;
  onToggleStore: () => void;
};

export function VendorStoreTab({ storeOpen, onToggleStore }: VendorStoreTabProps) {
  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Store profile</span>
        <h2 className="mb-[7px] text-[23px]">Public information</h2>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Shop name
            <input className={fieldInputClass} defaultValue="Mila’s Bakehouse" />
          </label>
          <label className={fieldLabelClass}>
            Phone
            <input className={fieldInputClass} defaultValue="+63 917 ••• 6612" />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Description
            <textarea
              className={`${fieldInputClass} min-h-[100px]`}
              defaultValue="Celebration cakes and pastries baked in small batches in Olongapo City."
            />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Address
            <input
              className={fieldInputClass}
              defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City"
            />
          </label>
          <label className={fieldLabelClass}>
            Weekday hours
            <input className={fieldInputClass} defaultValue="8:00 AM – 7:00 PM" />
          </label>
          <label className={fieldLabelClass}>
            Orders per hour
            <input className={fieldInputClass} type="number" defaultValue="8" />
          </label>
        </div>
        <button className={buttonClass({ className: "mt-[25px]" })}>Save store profile</button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Operations</span>
        <h2 className="mb-[7px] text-[23px]">Store availability</h2>
        <div
          className={`mb-3 mt-[18px] flex gap-2.5 rounded-[10px] border p-3.5 ${
            storeOpen
              ? "border-[#cde2d4] bg-[#eff8f2] text-forest"
              : "border-[#ddd] bg-[#f4f4f4] text-[#555]"
          }`}
        >
          <i
            className={`mt-[3px] h-[9px] w-[9px] rounded-full ${
              storeOpen ? "bg-forest" : "bg-[#888]"
            }`}
          />
          <div className="flex flex-col text-[10px]">
            <strong>{storeOpen ? "Open for orders" : "Temporarily paused"}</strong>
            <span className={`mt-[3px] text-[8px] ${storeOpen ? "text-[#5b7464]" : "text-muted"}`}>
              {storeOpen ? "4 slots available this hour" : "Buyers cannot place new orders"}
            </span>
          </div>
        </div>
        <button
          className={buttonClass({ variant: "secondary", full: true })}
          onClick={onToggleStore}
        >
          {storeOpen ? "Pause store" : "Reopen store"}
        </button>
        <hr className="my-[22px] border-0 border-t border-line" />
        <h3>Verification</h3>
        {VENDOR_VERIFICATIONS.map((doc) => (
          <div className={documentRowClass} key={doc.title}>
            <CheckIcon />
            <span className="flex flex-col text-[9px]">
              <strong>{doc.title}</strong>
              <small className="mt-[3px] text-[7px] text-muted">{doc.note}</small>
            </span>
          </div>
        ))}
      </aside>
    </div>
  );
}
