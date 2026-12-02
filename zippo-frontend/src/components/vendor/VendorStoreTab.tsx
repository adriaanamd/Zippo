"use client";

import { useState, type ChangeEvent } from "react";
import { ApiClientError, apiFetch, resolveMediaUrl } from "@/lib/api/client";
import { VENDOR_COPY, type VendorLocale } from "@/lib/i18n/vendor";
import { useNotice } from "@/providers/NoticeProvider";
import type {
  VendorDocumentDTO,
  VendorHoursDTO,
  VendorProfileDTO,
} from "@/components/vendor/VendorPortal";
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
import { DeliveryMap } from "@/components/ui/DeliveryMap";

const WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function buildInitialHours(hours: VendorHoursDTO[]): VendorHoursDTO[] {
  const byDay = new Map(hours.map((h) => [h.weekday, h]));
  return WEEKDAY_NAMES.map((_, idx) => {
    const existing = byDay.get(idx);
    return existing ?? { weekday: idx, open_time: "08:00", close_time: "20:00", is_closed: false };
  });
}

type VendorStoreTabProps = {
  vendor: VendorProfileDTO;
  documents: VendorDocumentDTO[];
  storeOpen: boolean;
  locale?: VendorLocale;
  onToggleStore: () => void;
  onSaved: () => Promise<void>;
};

export function VendorStoreTab({
  vendor,
  documents,
  storeOpen,
  locale = "en",
  onToggleStore,
  onSaved,
}: VendorStoreTabProps) {
  const { showNotice } = useNotice();
  const t = VENDOR_COPY[locale].store;
  const [shopName, setShopName] = useState(vendor.shop_name);
  const [area, setArea] = useState(vendor.area);
  const [description, setDescription] = useState(vendor.description);
  const [addressLine, setAddressLine] = useState(vendor.address_line);
  const [hourlyCapacity, setHourlyCapacity] = useState(vendor.hourly_capacity);
  const [lat, setLat] = useState(vendor.lat);
  const [lng, setLng] = useState(vendor.lng);
  const [payoutMethod, setPayoutMethod] = useState(vendor.payout_method || "GCash");
  const [payoutAccountName, setPayoutAccountName] = useState(vendor.payout_account_name || "");
  const [payoutAccountNumber, setPayoutAccountNumber] = useState(
    vendor.payout_account_number || "",
  );
  const [payoutCadence, setPayoutCadence] = useState(vendor.payout_cadence || "weekly");
  const [hours, setHours] = useState<VendorHoursDTO[]>(() => buildInitialHours(vendor.hours ?? []));
  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [savingHours, setSavingHours] = useState(false);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiFetch("/v1/vendor/profile", {
        method: "PATCH",
        body: JSON.stringify({
          shop_name: shopName,
          area,
          description,
          address_line: addressLine,
          lat,
          lng,
          hourly_capacity: hourlyCapacity,
          payout_method: payoutMethod,
          payout_account_name: payoutAccountName,
          payout_account_number: payoutAccountNumber,
          payout_cadence: payoutCadence,
        }),
      });
      showNotice("Store profile updated.");
      await onSaved();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to save store profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogoUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingLogo(true);
    try {
      const form = new FormData();
      form.append("file", file);
      await apiFetch("/v1/vendor/logo/upload", { method: "POST", body: form });
      showNotice("Shop logo updated.");
      await onSaved();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to upload logo.");
    } finally {
      setUploadingLogo(false);
    }
  };

  const handleSaveHours = async () => {
    setSavingHours(true);
    try {
      await apiFetch("/v1/vendor/hours", {
        method: "PUT",
        body: JSON.stringify({ hours }),
      });
      showNotice("Operating hours saved.");
      await onSaved();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to save hours.");
    } finally {
      setSavingHours(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Store profile</span>
        <h2 className="mb-[7px] text-[23px]">Public information</h2>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Shop name
            <input
              className={fieldInputClass}
              value={shopName}
              onChange={(e) => setShopName(e.target.value)}
            />
          </label>
          <label className={fieldLabelClass}>
            Area
            <input
              className={fieldInputClass}
              value={area}
              onChange={(e) => setArea(e.target.value)}
            />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Description
            <textarea
              className={`${fieldInputClass} min-h-[100px]`}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Address
            <input
              className={fieldInputClass}
              value={addressLine}
              onChange={(e) => setAddressLine(e.target.value)}
            />
          </label>
          <label className={fieldLabelClass}>
            Orders per hour
            <input
              className={fieldInputClass}
              type="number"
              value={hourlyCapacity}
              onChange={(e) => setHourlyCapacity(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Reliability score
            <input
              className={fieldInputClass}
              value={vendor.reliability_score.toFixed(2)}
              readOnly
            />
          </label>
          <div className="col-span-full mt-3 rounded-[10px] border border-line bg-warm p-3.5 max-mobile:col-auto">
            <span className={eyebrowClass()}>COD settlement destination (bank / e-wallet)</span>
            <p className="mb-2 text-[9px] text-muted">
              Orders are COD-only. ZIPPO ops sends manual outbound transfers to this account after
              rider cash remittance.
            </p>
            <div className="grid grid-cols-2 gap-x-3 max-mobile:grid-cols-1">
              <label className={fieldLabelClass}>
                Transfer channel
                <select
                  className={fieldInputClass}
                  value={payoutMethod}
                  onChange={(e) => setPayoutMethod(e.target.value)}
                >
                  <option value="GCash">GCash</option>
                  <option value="Maya">Maya</option>
                  <option value="Bank Transfer">Bank Transfer (InstaPay / PESONet)</option>
                </select>
              </label>
              <label className={fieldLabelClass}>
                Payout cadence
                <select
                  className={fieldInputClass}
                  value={payoutCadence}
                  onChange={(e) => setPayoutCadence(e.target.value)}
                >
                  <option value="weekly">Weekly</option>
                  <option value="twice_weekly">Twice weekly</option>
                </select>
              </label>
              <label className={fieldLabelClass}>
                Account holder name
                <input
                  className={fieldInputClass}
                  value={payoutAccountName}
                  onChange={(e) => setPayoutAccountName(e.target.value)}
                  placeholder="Full name on account"
                />
              </label>
              <label className={fieldLabelClass}>
                Mobile / Account number
                <input
                  className={fieldInputClass}
                  value={payoutAccountNumber}
                  onChange={(e) => setPayoutAccountNumber(e.target.value)}
                  placeholder="0917… or bank account #"
                />
              </label>
            </div>
          </div>
          <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            <span>
              Store pin location ({lat.toFixed(5)}, {lng.toFixed(5)})
            </span>
            <div className="mt-1.5">
              <DeliveryMap
                variant="picker"
                center={[lat, lng]}
                zoom={15}
                pins={[
                  {
                    label: "S",
                    title: shopName || "Your store",
                    subtitle: "Drag pin or click map to adjust pickup spot",
                    lat,
                    lng,
                    tone: "ochre",
                    draggable: true,
                    onDragEnd: (nextLat, nextLng) => {
                      setLat(nextLat);
                      setLng(nextLng);
                    },
                  },
                ]}
                onMapClick={(nextLat, nextLng) => {
                  setLat(nextLat);
                  setLng(nextLng);
                }}
                badge="Click map or drag S pin"
              />
            </div>
          </div>
        </div>
        <button
          className={buttonClass({ className: "mt-[25px]" })}
          disabled={saving}
          onClick={() => void handleSave()}
        >
          {saving ? "Saving…" : t.saveProfile}
        </button>
        <hr className="my-[22px] border-0 border-t border-line" />
        <span className={eyebrowClass()}>Shop logo</span>
        <div className="mt-2 flex items-center gap-4">
          {vendor.logo_url ? (
            <img
              src={resolveMediaUrl(vendor.logo_url) ?? vendor.logo_url}
              alt={`${vendor.shop_name} logo`}
              className="h-14 w-14 rounded-[10px] border border-line object-cover"
            />
          ) : (
            <span className="grid h-14 w-14 place-items-center rounded-[10px] border border-dashed border-line bg-warm text-[9px] text-muted">
              No logo
            </span>
          )}
          <label className="text-[9px] text-muted">
            Upload shop logo (JPG, PNG, WebP)
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              disabled={uploadingLogo}
              onChange={(e) => void handleLogoUpload(e)}
              className="mt-1 block w-full text-[9px] text-muted file:mr-2 file:rounded-[6px] file:border file:border-line file:bg-white file:px-2 file:py-1 file:text-[9px] file:font-bold"
            />
          </label>
        </div>
        <hr className="my-[22px] border-0 border-t border-line" />
        <span className={eyebrowClass()}>Weekly operating hours</span>
        <div className="mt-2 space-y-2">
          {hours.map((entry, idx) => (
            <div
              key={entry.weekday}
              className="grid grid-cols-[50px_1fr_1fr_80px] items-center gap-2 text-[9px]"
            >
              <strong>{WEEKDAY_NAMES[entry.weekday]}</strong>
              <input
                type="time"
                className={fieldInputClass}
                disabled={entry.is_closed}
                value={entry.open_time}
                onChange={(e) =>
                  setHours((prev) =>
                    prev.map((h, i) => (i === idx ? { ...h, open_time: e.target.value } : h)),
                  )
                }
              />
              <input
                type="time"
                className={fieldInputClass}
                disabled={entry.is_closed}
                value={entry.close_time}
                onChange={(e) =>
                  setHours((prev) =>
                    prev.map((h, i) => (i === idx ? { ...h, close_time: e.target.value } : h)),
                  )
                }
              />
              <label className="flex items-center gap-1.5 text-[9px] text-muted">
                <input
                  type="checkbox"
                  checked={entry.is_closed}
                  onChange={(e) =>
                    setHours((prev) =>
                      prev.map((h, i) => (i === idx ? { ...h, is_closed: e.target.checked } : h)),
                    )
                  }
                />
                Closed
              </label>
            </div>
          ))}
        </div>
        <button
          className={buttonClass({ variant: "secondary", className: "mt-4" })}
          disabled={savingHours}
          onClick={() => void handleSaveHours()}
        >
          {savingHours ? "Saving hours…" : t.saveHours}
        </button>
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
            <strong>{storeOpen ? t.openForOrders : t.temporarilyPaused}</strong>
            <span className={`mt-[3px] text-[8px] ${storeOpen ? "text-[#5b7464]" : "text-muted"}`}>
              {storeOpen
                ? `${vendor.hourly_capacity} orders/hour capacity`
                : "Buyers cannot place new orders"}
            </span>
          </div>
        </div>
        <button
          className={buttonClass({ variant: "secondary", full: true })}
          onClick={onToggleStore}
        >
          {storeOpen ? t.pauseStore : t.reopenStore}
        </button>
        <hr className="my-[22px] border-0 border-t border-line" />
        <h3>Verification ({vendor.approval_status.replaceAll("_", " ")})</h3>
        {documents.length === 0 ? (
          <p className="text-[9px] text-muted">
            {vendor.approval_status === "approved"
              ? "Shop verified by operations."
              : "No verification documents uploaded yet."}
          </p>
        ) : (
          documents.map((doc) => (
            <div className={documentRowClass} key={doc.id}>
              <CheckIcon />
              <span className="flex flex-col text-[9px]">
                <strong>{doc.doc_type}</strong>
                <small className="mt-[3px] text-[7px] text-muted">
                  {doc.status.replaceAll("_", " ")}
                </small>
                {doc.file_url && (
                  <a
                    href={resolveMediaUrl(doc.file_url) ?? doc.file_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-0.5 text-[8px] font-semibold text-burgundy underline"
                  >
                    View document
                  </a>
                )}
              </span>
            </div>
          ))
        )}
      </aside>
    </div>
  );
}
