"use client";

import { useEffect, useState } from "react";
import { apiFetch, type ApiUser } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  preferenceRowClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

const VENDOR_ALERT_ITEMS = [
  { key: "vendor_new_order", label: "New order alert" },
  { key: "vendor_accept_timer", label: "Acceptance timer warning" },
  { key: "vendor_rider_pickup", label: "Rider pickup update" },
  { key: "vendor_payout_ready", label: "Payout statement ready" },
] as const;

export function VendorSettingsTab({ me }: { me: ApiUser | null }) {
  const { showNotice } = useNotice();
  const [consents, setConsents] = useState<Record<string, boolean>>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    void apiFetch<{ consents: Record<string, boolean> }>("/v1/me/consents")
      .then((res) => setConsents(res.consents))
      .catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiFetch("/v1/me/consents", {
        method: "PUT",
        body: JSON.stringify({ consents }),
      });
      showNotice("Alert preferences saved.");
    } catch {
      showNotice("Unable to save preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Notifications</span>
        <h2 className="mb-[7px] text-[23px]">Order alerts</h2>
        {VENDOR_ALERT_ITEMS.map((item) => (
          <label className={preferenceRowClass} key={item.key}>
            <span className="flex flex-col">
              {item.label}
              <small className="mt-[3px] text-[7px] text-muted">Push and web notification</small>
            </span>
            <input
              type="checkbox"
              checked={consents[item.key] ?? true}
              onChange={(e) => setConsents((prev) => ({ ...prev, [item.key]: e.target.checked }))}
            />
          </label>
        ))}
        <button
          className={buttonClass({ className: "mt-4" })}
          disabled={saving}
          onClick={() => void handleSave()}
        >
          {saving ? "Saving…" : "Save preferences"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Account access</span>
        <h2 className="mb-[7px] text-[23px]">Shop owner</h2>
        {me ? (
          <div className="mb-3 flex items-center justify-between border-b border-line py-[13px]">
            <div className="flex flex-col text-[9px]">
              <strong>{me.full_name}</strong>
              <small className="mt-[3px] text-[7px] text-muted">
                {me.email} · {me.roles.join(", ")}
              </small>
            </div>
            <StatusPill>Active</StatusPill>
          </div>
        ) : (
          <p className="text-[9px] text-muted">Account details unavailable.</p>
        )}
      </aside>
    </div>
  );
}
