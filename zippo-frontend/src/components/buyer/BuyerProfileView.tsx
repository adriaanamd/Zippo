"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiClientError, apiFetch, type ApiUser, type UserAddress } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  preferenceRowClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { DeliveryMap } from "@/components/ui/DeliveryMap";
import { EmptyState } from "@/components/ui/EmptyState";

type SessionDTO = {
  id: string;
  device_label: string;
  expires_at: string;
  revoked_at: string | null;
};

const PREFERENCE_KEYS = [
  { key: "order_updates", label: "Order status updates", note: "Recommended" },
  { key: "delivery_reminders", label: "Delivery reminders", note: "Recommended" },
  { key: "occasion_reminders", label: "Gift ideas and occasions", note: "Optional marketing" },
] as const;

export function BuyerProfileView() {
  const router = useRouter();
  const { showNotice } = useNotice();
  const [me, setMe] = useState<ApiUser | null>(null);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [addressLine, setAddressLine] = useState("");
  const [addressCoords, setAddressCoords] = useState<{ lat: number; lng: number }>({
    lat: 14.835,
    lng: 120.283,
  });
  const [addresses, setAddresses] = useState<UserAddress[]>([]);
  const [sessions, setSessions] = useState<SessionDTO[]>([]);
  const [consents, setConsents] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadProfile = async () => {
    setLoading(true);
    try {
      const [userRes, sessionsRes, addrsRes, consentsRes] = await Promise.all([
        apiFetch<ApiUser>("/v1/me"),
        apiFetch<SessionDTO[]>("/v1/me/sessions"),
        apiFetch<UserAddress[]>("/v1/me/addresses"),
        apiFetch<{ consents: Record<string, boolean> }>("/v1/me/consents"),
      ]);
      setMe(userRes);
      setFullName(userRes.full_name);
      setPhone(userRes.phone ?? "");
      setSessions(sessionsRes.filter((s) => !s.revoked_at));
      setAddresses(addrsRes);
      if (addrsRes.length > 0) {
        setAddressLine(`${addrsRes[0].street_line}, ${addrsRes[0].barangay}`);
        setAddressCoords({ lat: addrsRes[0].lat, lng: addrsRes[0].lng });
      }
      setConsents(consentsRes.consents);
    } catch {
      setMe(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadProfile();
  }, []);

  if (loading) {
    return (
      <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px]">
        <p className="text-[12px] text-muted">Loading your profile…</p>
      </div>
    );
  }

  if (!me) {
    return (
      <EmptyState
        title="Sign in to view your profile"
        copy="Your verified phone, saved addresses, and active sessions live here."
        action="Sign in"
        onAction={() => router.push("/login")}
      />
    );
  }

  const handleSaveProfile = async () => {
    setSaving(true);
    try {
      const updated = await apiFetch<ApiUser>("/v1/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, phone }),
      });
      setMe(updated);
      if (addressLine.trim() && addresses.length === 0) {
        await apiFetch<UserAddress>("/v1/me/addresses", {
          method: "POST",
          body: JSON.stringify({
            label: "Default",
            barangay: "East Bajac-Bajac",
            street_line: addressLine.trim(),
            landmark: "",
            lat: addressCoords.lat,
            lng: addressCoords.lng,
          }),
        });
      }
      showNotice("Profile saved.");
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleToggleConsent = async (key: string, checked: boolean) => {
    const next = { ...consents, [key]: checked };
    setConsents(next);
    try {
      await apiFetch("/v1/me/consents", {
        method: "PUT",
        body: JSON.stringify({ consents: { [key]: checked } }),
      });
    } catch {
      showNotice("Unable to update notification preference.");
    }
  };

  const handleRevokeSession = async (sessionId: string) => {
    try {
      await apiFetch(`/v1/me/sessions/${sessionId}`, { method: "DELETE" });
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      showNotice("Session revoked.");
    } catch {
      showNotice("Unable to revoke session.");
    }
  };

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mb-[30px] flex items-end justify-between max-mobile:flex-col max-mobile:items-start max-mobile:gap-[15px]">
        <div>
          <span className={eyebrowClass()}>Buyer account</span>
          <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
            Profile & preferences
          </h1>
          <p className="text-[12px] leading-[1.7] text-muted">
            Manage contact details, addresses, notifications, and sessions.
          </p>
        </div>
      </div>
      <div className={settingsLayoutClass}>
        <section className={dataCardClass}>
          <span className={eyebrowClass()}>Personal details</span>
          <h2 className="mb-[7px] text-[23px]">{me.full_name}</h2>
          <div className="my-3 flex items-center gap-[7px] rounded-[8px] bg-[#eff8f2] p-2.5 text-[9px] text-forest [&_svg]:w-[13px]">
            <CheckIcon />
            <span>
              {me.phone_verified ? "Mobile verified for COD orders" : "Verify phone for COD orders"}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
            <label className={fieldLabelClass}>
              Full name
              <input
                className={fieldInputClass}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </label>
            <label className={fieldLabelClass}>
              Mobile
              <input
                className={fieldInputClass}
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+639171234567"
              />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Email
              <input className={fieldInputClass} value={me.email} readOnly />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Default address
              <textarea
                className={`${fieldInputClass} min-h-[100px]`}
                value={addressLine}
                onChange={(e) => setAddressLine(e.target.value)}
                placeholder="Enter your Olongapo City street and barangay"
              />
            </label>
            <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              <span>
                Saved address pin ({addressCoords.lat.toFixed(5)}, {addressCoords.lng.toFixed(5)})
              </span>
              <div className="mt-1.5">
                <DeliveryMap
                  variant="picker"
                  center={[addressCoords.lat, addressCoords.lng]}
                  zoom={15}
                  pins={[
                    {
                      label: "D",
                      title: "Default delivery pin",
                      subtitle: addressLine || "Click map or drag pin",
                      lat: addressCoords.lat,
                      lng: addressCoords.lng,
                      tone: "burgundy",
                      draggable: true,
                      onDragEnd: (lat, lng) => setAddressCoords({ lat, lng }),
                    },
                  ]}
                  onMapClick={(lat, lng) => setAddressCoords({ lat, lng })}
                  badge="Click map or drag D pin"
                />
              </div>
            </div>
          </div>
          <button
            className={buttonClass({ className: "mt-[25px]" })}
            disabled={saving}
            onClick={() => void handleSaveProfile()}
          >
            {saving ? "Saving…" : "Save profile"}
          </button>
        </section>
        <aside className={dataCardClass}>
          <span className={eyebrowClass()}>Account controls</span>
          <h2 className="mb-[7px] text-[23px]">Preferences</h2>
          {PREFERENCE_KEYS.map((item) => (
            <label className={preferenceRowClass} key={item.key}>
              <span className="flex flex-col">
                {item.label}
                <small className="mt-[3px] text-[7px] text-muted">{item.note}</small>
              </span>
              <input
                type="checkbox"
                checked={Boolean(consents[item.key])}
                onChange={(e) => void handleToggleConsent(item.key, e.target.checked)}
              />
            </label>
          ))}
          <hr className="my-[22px] border-0 border-t border-line" />
          <h3>Active sessions ({sessions.length})</h3>
          {sessions.map((s) => (
            <div
              className="mb-3 flex items-center justify-between border-b border-line py-[13px]"
              key={s.id}
            >
              <div className="flex flex-col text-[9px]">
                <strong>{s.device_label}</strong>
                <small className="mt-[3px] text-[7px] text-muted">
                  Expires {new Date(s.expires_at).toLocaleDateString()}
                </small>
              </div>
              <button
                className="border-0 bg-transparent text-[8px] font-bold text-burgundy"
                onClick={() => void handleRevokeSession(s.id)}
              >
                Revoke
              </button>
            </div>
          ))}
        </aside>
      </div>
    </div>
  );
}
