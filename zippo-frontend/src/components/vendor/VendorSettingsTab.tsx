"use client";

import { useState } from "react";
import { VENDOR_ALERT_PREFERENCES } from "@/mock/vendor";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  preferenceRowClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

export function VendorSettingsTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Notifications</span>
        <h2 className="mb-[7px] text-[23px]">Order alerts</h2>
        {VENDOR_ALERT_PREFERENCES.map((item) => (
          <label className={preferenceRowClass} key={item}>
            <span className="flex flex-col">
              {item}
              <small className="mt-[3px] text-[7px] text-muted">Push and web notification</small>
            </span>
            <input type="checkbox" defaultChecked />
          </label>
        ))}
        <button className={buttonClass({ className: "mt-4" })} onClick={() => setSaved(true)}>
          {saved ? "Preferences saved" : "Save preferences"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Staff access</span>
        <h2 className="mb-[7px] text-[23px]">Team members</h2>
        <div className="mb-3 flex items-center justify-between border-b border-line py-[13px]">
          <div className="flex flex-col text-[9px]">
            <strong>Mila Ramos</strong>
            <small className="mt-[3px] text-[7px] text-muted">Owner · Full access</small>
          </div>
          <StatusPill>Active</StatusPill>
        </div>
        <div className="mb-3 flex items-center justify-between border-b border-line py-[13px]">
          <div className="flex flex-col text-[9px]">
            <strong>Joana M.</strong>
            <small className="mt-[3px] text-[7px] text-muted">Staff · Orders only</small>
          </div>
          <button className="border-0 bg-transparent text-[8px] font-bold text-burgundy">
            Edit
          </button>
        </div>
        <button className={buttonClass({ variant: "secondary", full: true })}>
          Invite staff member
        </button>
      </aside>
    </div>
  );
}
