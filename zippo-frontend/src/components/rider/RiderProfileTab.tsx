"use client";

import { useState } from "react";
import { RIDER_DOCUMENTS } from "@/mock/rider";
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

export function RiderProfileTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Personal details</span>
        <h2 className="mb-[7px] text-[23px]">Rider profile</h2>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Full name
            <input className={fieldInputClass} defaultValue="Marco Dela Cruz" />
          </label>
          <label className={fieldLabelClass}>
            Mobile
            <input className={fieldInputClass} defaultValue="+63 917 ••• 7834" />
          </label>
          <label className={fieldLabelClass}>
            Vehicle
            <input className={fieldInputClass} defaultValue="Honda Click 125i" />
          </label>
          <label className={fieldLabelClass}>
            Plate number
            <input className={fieldInputClass} defaultValue="123 •••" />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Emergency contact
            <input className={fieldInputClass} defaultValue="Maria Dela Cruz · +63 9•• ••• 1120" />
          </label>
        </div>
        <button className={buttonClass({ className: "mt-[25px]" })} onClick={() => setSaved(true)}>
          {saved ? "Saved" : "Save changes"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Verification</span>
        <h2 className="mb-[7px] text-[23px]">Documents</h2>
        {RIDER_DOCUMENTS.map((doc) => (
          <div className={documentRowClass} key={doc.title}>
            <CheckIcon />
            <span className="flex flex-col text-[9px]">
              <strong>{doc.title}</strong>
              <small className="mt-[3px] text-[7px] text-muted">{doc.status}</small>
            </span>
          </div>
        ))}
        <button className={buttonClass({ variant: "secondary", full: true, className: "mt-3" })}>
          Safety & support
        </button>
      </aside>
    </div>
  );
}
