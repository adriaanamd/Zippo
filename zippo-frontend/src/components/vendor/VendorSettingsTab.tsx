"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch, type ApiUser } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  preferenceRowClass,
  rowActionClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type StaffMemberDTO = {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
};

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
  const [staff, setStaff] = useState<StaffMemberDTO[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviting, setInviting] = useState(false);

  const isOwner = Boolean(me?.roles.includes("vendor_owner"));

  const loadStaff = useCallback(async () => {
    try {
      const list = await apiFetch<StaffMemberDTO[]>("/v1/vendor/staff");
      setStaff(list);
    } catch {
      // ignore if unavailable
    }
  }, []);

  useEffect(() => {
    void apiFetch<{ consents: Record<string, boolean> }>("/v1/me/consents")
      .then((res) => setConsents(res.consents))
      .catch(() => {});
    void loadStaff();
  }, [loadStaff]);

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

  const handleInviteStaff = async () => {
    if (!inviteEmail.trim()) {
      showNotice("Enter a staff member's email address.");
      return;
    }
    setInviting(true);
    try {
      await apiFetch("/v1/vendor/staff", {
        method: "POST",
        body: JSON.stringify({ email: inviteEmail.trim() }),
      });
      setInviteEmail("");
      showNotice("Staff member added to your shop.");
      await loadStaff();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to add staff member.");
    } finally {
      setInviting(false);
    }
  };

  const handleRemoveStaff = async (userId: string) => {
    try {
      await apiFetch(`/v1/vendor/staff/${userId}`, { method: "DELETE" });
      showNotice("Staff access removed.");
      await loadStaff();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to remove staff.");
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
        <h2 className="mb-[7px] text-[23px]">Shop team</h2>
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
        <div className="mt-3">
          <span className={eyebrowClass()}>Assigned staff ({staff.length})</span>
          {staff.length === 0 ? (
            <p className="mt-1.5 text-[9px] text-muted">No vendor staff assigned yet.</p>
          ) : (
            <div className="mt-2 space-y-2">
              {staff.map((member) => (
                <div
                  key={member.user_id}
                  className="flex items-center justify-between rounded-[8px] border border-line px-3 py-2 text-[9px]"
                >
                  <div className="flex flex-col">
                    <strong>{member.full_name}</strong>
                    <small className="text-[7px] text-muted">{member.email}</small>
                  </div>
                  {isOwner && (
                    <button
                      className={rowActionClass}
                      type="button"
                      onClick={() => void handleRemoveStaff(member.user_id)}
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
          {isOwner && (
            <div className="mt-4 border-t border-line pt-3">
              <label className={fieldLabelClass}>
                Add staff by ZIPPO email
                <input
                  className={fieldInputClass}
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="staff@example.com"
                />
              </label>
              <button
                className={buttonClass({ variant: "secondary", full: true, className: "mt-3" })}
                type="button"
                disabled={inviting}
                onClick={() => void handleInviteStaff()}
              >
                {inviting ? "Adding…" : "Grant staff access"}
              </button>
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
