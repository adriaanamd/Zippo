"use client";

import { useState } from "react";
import { ADMIN_NOTIFICATIONS } from "@/mock/admin";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

export function AdminNotificationsTab() {
  const [sent, setSent] = useState(false);

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Message center</span>
        <h2 className="mb-[7px] text-[23px]">Send a demo notification</h2>
        <label className={fieldLabelClass}>
          Audience
          <select className={fieldInputClass}>
            <option>All online riders</option>
            <option>Active vendors</option>
            <option>Customer on order</option>
          </select>
        </label>
        <label className={fieldLabelClass}>
          Message
          <textarea
            className={`${fieldInputClass} min-h-[100px]`}
            placeholder="Write an operational update…"
          />
        </label>
        <button className={buttonClass({ className: "mt-4" })} onClick={() => setSent(true)}>
          {sent ? "Queued for demo delivery" : "Review and queue"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Delivery health</span>
        <h2 className="mb-[7px] text-[23px]">Recent messages</h2>
        {ADMIN_NOTIFICATIONS.map((item) => (
          <div
            className="flex items-center justify-between border-b border-line py-[13px]"
            key={item.title}
          >
            <div className="flex flex-col text-[9px]">
              <strong>{item.title}</strong>
              <small className="mt-[3px] text-[7px] text-muted">{item.time}</small>
            </div>
            <StatusPill urgent={item.status === "Retrying"}>{item.status}</StatusPill>
          </div>
        ))}
      </aside>
    </div>
  );
}
