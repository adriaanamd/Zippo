"use client";

import { useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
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

type RiderProfileDTO = {
  id: string;
  full_name: string;
  phone: string | null;
  vehicle_type: string;
  capacity_units: number;
  verification_status: string;
  documents: Array<{
    id: string;
    doc_type: string;
    file_url: string;
    status: string;
    expires_at: string | null;
  }>;
};

export function RiderProfileTab({ onRefreshDashboard }: { onRefreshDashboard: () => Promise<void> }) {
  const { showNotice } = useNotice();
  const [profile, setProfile] = useState<RiderProfileDTO | null>(null);
  const [fullName, setFullName] = useState("");
  const [vehicleType, setVehicleType] = useState("motorcycle");
  const [capacityUnits, setCapacityUnits] = useState(4);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    void apiFetch<RiderProfileDTO>("/v1/rider/profile")
      .then((res) => {
        setProfile(res);
        setFullName(res.full_name);
        setVehicleType(res.vehicle_type);
        setCapacityUnits(res.capacity_units);
      })
      .catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiFetch("/v1/rider/profile", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName,
          vehicle_type: vehicleType,
          capacity_units: capacityUnits,
        }),
      });
      showNotice("Rider profile saved.");
      await onRefreshDashboard();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to save rider profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Personal details</span>
        <h2 className="mb-[7px] text-[23px]">Rider profile</h2>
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
            <input className={fieldInputClass} value={profile?.phone ?? "—"} readOnly />
          </label>
          <label className={fieldLabelClass}>
            Vehicle type
            <input
              className={fieldInputClass}
              value={vehicleType}
              onChange={(e) => setVehicleType(e.target.value)}
            />
          </label>
          <label className={fieldLabelClass}>
            Capacity units
            <input
              className={fieldInputClass}
              type="number"
              value={capacityUnits}
              onChange={(e) => setCapacityUnits(Number(e.target.value))}
            />
          </label>
        </div>
        <button
          className={buttonClass({ className: "mt-[25px]" })}
          disabled={saving}
          onClick={() => void handleSave()}
        >
          {saving ? "Saving…" : "Save changes"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>
          Verification · {profile?.verification_status.replaceAll("_", " ") ?? "—"}
        </span>
        <h2 className="mb-[7px] text-[23px]">Documents</h2>
        {!profile || profile.documents.length === 0 ? (
          <p className="text-[9px] text-muted">
            {profile?.verification_status === "verified"
              ? "Rider identity and vehicle verified by operations."
              : "No documents uploaded yet."}
          </p>
        ) : (
          profile.documents.map((doc) => (
            <div className={documentRowClass} key={doc.id}>
              <CheckIcon />
              <span className="flex flex-col text-[9px]">
                <strong>{doc.doc_type}</strong>
                <small className="mt-[3px] text-[7px] text-muted">
                  {doc.status.replaceAll("_", " ")}
                  {doc.expires_at ? ` · expires ${new Date(doc.expires_at).toLocaleDateString()}` : ""}
                </small>
              </span>
            </div>
          ))
        )}
      </aside>
    </div>
  );
}
