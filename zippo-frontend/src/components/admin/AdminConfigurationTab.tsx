"use client";

import { useState } from "react";
import { ADMIN_CONFIG_VERSIONS } from "@/mock/admin";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";

export function AdminConfigurationTab() {
  const [saved, setSaved] = useState(false);

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Versioned configuration</span>
        <h2 className="mb-[7px] text-[23px]">Marketplace controls</h2>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Vendor commission (%)
            <input className={fieldInputClass} type="number" defaultValue="12" />
          </label>
          <label className={fieldLabelClass}>
            Service fee (PHP)
            <input className={fieldInputClass} type="number" defaultValue="15" />
          </label>
          <label className={fieldLabelClass}>
            Rider offer timeout (seconds)
            <input className={fieldInputClass} type="number" defaultValue="45" />
          </label>
          <label className={fieldLabelClass}>
            Rider cash limit (PHP)
            <input className={fieldInputClass} type="number" defaultValue="5000" />
          </label>
          <label className={fieldLabelClass}>
            New buyer COD limit
            <input className={fieldInputClass} type="number" defaultValue="1500" />
          </label>
          <label className={fieldLabelClass}>
            M2 exploration rate (%)
            <input className={fieldInputClass} type="number" defaultValue="10" />
          </label>
        </div>
        <button className={buttonClass({ className: "mt-[25px]" })} onClick={() => setSaved(true)}>
          {saved ? "Configuration saved" : "Save new version"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Version history</span>
        <h2 className="mb-[7px] text-[23px]">Recent changes</h2>
        {ADMIN_CONFIG_VERSIONS.map((item) => (
          <div className="grid grid-cols-[45px_1fr] border-b border-line py-3.5" key={item.version}>
            <strong className="text-burgundy">{item.version}</strong>
            <div className="flex flex-col text-[8px]">
              <span>{item.meta}</span>
              <small className="mt-1 text-muted">{item.summary}</small>
            </div>
          </div>
        ))}
      </aside>
    </div>
  );
}
