"use client";

import { useCallback, useEffect, useState, type ChangeEvent } from "react";
import { ApiClientError, apiFetch, resolveMediaUrl } from "@/lib/api/client";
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

export function RiderProfileTab({
  onRefreshDashboard,
}: {
  onRefreshDashboard: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [profile, setProfile] = useState<RiderProfileDTO | null>(null);
  const [fullName, setFullName] = useState("");
  const [vehicleType, setVehicleType] = useState("motorcycle");
  const [capacityUnits, setCapacityUnits] = useState(4);
  const [saving, setSaving] = useState(false);
  const [docType, setDocType] = useState("Driver's license");
  const [docUrl, setDocUrl] = useState("");
  const [docExpiry, setDocExpiry] = useState("");
  const [uploadingDoc, setUploadingDoc] = useState(false);

  const loadProfile = useCallback(async () => {
    const res = await apiFetch<RiderProfileDTO>("/v1/rider/profile");
    setProfile(res);
    setFullName(res.full_name);
    setVehicleType(res.vehicle_type);
    setCapacityUnits(res.capacity_units);
  }, []);

  useEffect(() => {
    void loadProfile().catch(() => {});
  }, [loadProfile]);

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
      await Promise.all([loadProfile(), onRefreshDashboard()]);
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to save rider profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleUploadFile = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingDoc(true);
    try {
      const form = new FormData();
      form.append("doc_type", docType);
      if (docExpiry) form.append("expires_at", new Date(docExpiry).toISOString());
      form.append("file", file);
      await apiFetch("/v1/rider/documents/upload", { method: "POST", body: form });
      showNotice(`${docType} uploaded for ops review.`);
      await Promise.all([loadProfile(), onRefreshDashboard()]);
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to upload document.");
    } finally {
      setUploadingDoc(false);
    }
  };

  const handleSubmitUrl = async () => {
    if (!docUrl.trim()) {
      showNotice("Select a file or enter a document URL.");
      return;
    }
    setUploadingDoc(true);
    try {
      await apiFetch("/v1/rider/documents", {
        method: "POST",
        body: JSON.stringify({
          doc_type: docType,
          file_url: docUrl.trim(),
          expires_at: docExpiry ? new Date(docExpiry).toISOString() : null,
        }),
      });
      setDocUrl("");
      showNotice(`${docType} submitted for ops review.`);
      await Promise.all([loadProfile(), onRefreshDashboard()]);
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to submit document.");
    } finally {
      setUploadingDoc(false);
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
                  {doc.expires_at
                    ? ` · expires ${new Date(doc.expires_at).toLocaleDateString()}`
                    : ""}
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
        <div className="mt-4 border-t border-line pt-4">
          <span className={eyebrowClass()}>Submit verification document</span>
          <label className={fieldLabelClass}>
            Document type
            <select
              className={fieldInputClass}
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
            >
              <option>Driver&apos;s license</option>
              <option>Valid Government ID</option>
              <option>Vehicle OR/CR</option>
              <option>NBI / Barangay clearance</option>
            </select>
          </label>
          <label className={fieldLabelClass}>
            Expiry date (optional)
            <input
              type="date"
              className={fieldInputClass}
              value={docExpiry}
              onChange={(e) => setDocExpiry(e.target.value)}
            />
          </label>
          <label className={fieldLabelClass}>
            Upload file (JPG, PNG, WebP, or PDF)
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,application/pdf"
              disabled={uploadingDoc}
              onChange={(e) => void handleUploadFile(e)}
              className="mt-1 block w-full text-[9px] text-muted file:mr-2 file:rounded-[6px] file:border file:border-line file:bg-white file:px-2 file:py-1 file:text-[9px] file:font-bold"
            />
          </label>
          <label className={fieldLabelClass}>
            Or document URL
            <input
              className={fieldInputClass}
              value={docUrl}
              onChange={(e) => setDocUrl(e.target.value)}
              placeholder="https://..."
            />
          </label>
          <button
            type="button"
            className={buttonClass({
              variant: "secondary",
              full: true,
              size: "xs",
              className: "mt-3",
            })}
            disabled={uploadingDoc}
            onClick={() => void handleSubmitUrl()}
          >
            {uploadingDoc ? "Submitting…" : "Submit document URL"}
          </button>
        </div>
      </aside>
    </div>
  );
}
