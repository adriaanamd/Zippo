"use client";

import { useState } from "react";
import { ApiClientError, apiFetch, resolveMediaUrl } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import type { VendorDocumentDTO, VendorProfileDTO } from "@/components/vendor/VendorPortal";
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

type VendorStoreTabProps = {
  vendor: VendorProfileDTO;
  documents: VendorDocumentDTO[];
  storeOpen: boolean;
  onToggleStore: () => void;
  onSaved: () => Promise<void>;
};

export function VendorStoreTab({
  vendor,
  documents,
  storeOpen,
  onToggleStore,
  onSaved,
}: VendorStoreTabProps) {
  const { showNotice } = useNotice();
  const [shopName, setShopName] = useState(vendor.shop_name);
  const [area, setArea] = useState(vendor.area);
  const [description, setDescription] = useState(vendor.description);
  const [addressLine, setAddressLine] = useState(vendor.address_line);
  const [hourlyCapacity, setHourlyCapacity] = useState(vendor.hourly_capacity);
  const [lat, setLat] = useState(vendor.lat);
  const [lng, setLng] = useState(vendor.lng);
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
            <input className={fieldInputClass} value={vendor.reliability_score.toFixed(2)} readOnly />
          </label>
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
          {saving ? "Saving…" : "Save store profile"}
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
            <strong>{storeOpen ? "Open for orders" : "Temporarily paused"}</strong>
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
          {storeOpen ? "Pause store" : "Reopen store"}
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
