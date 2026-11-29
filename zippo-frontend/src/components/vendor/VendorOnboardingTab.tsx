"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import type { VendorDocumentDTO, VendorProfileDTO } from "@/components/vendor/VendorPortal";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

type VendorOnboardingTabProps = {
  vendor: VendorProfileDTO;
  documents: VendorDocumentDTO[];
  productCount: number;
  onRefresh: () => Promise<void>;
};

export function VendorOnboardingTab({
  vendor,
  documents,
  productCount,
  onRefresh,
}: VendorOnboardingTabProps) {
  const { showNotice } = useNotice();
  const [docType, setDocType] = useState("Barangay clearance");
  const [fileUrl, setFileUrl] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const steps = [
    {
      title: "Business details",
      note: vendor.shop_name ? `Registered as ${vendor.shop_name}` : "Pending",
      done: Boolean(vendor.shop_name),
    },
    {
      title: "Shop location",
      note: vendor.address_line ? `${vendor.address_line}, ${vendor.area}` : "Pending",
      done: Boolean(vendor.address_line),
    },
    {
      title: "Documents",
      note:
        documents.length > 0
          ? `${documents.length} document(s) submitted`
          : vendor.approval_status === "approved"
            ? "Verified"
            : "Upload business permit",
      done: documents.length > 0 || vendor.approval_status === "approved",
    },
    {
      title: "Catalog review",
      note: `${productCount} product(s) listed`,
      done: productCount > 0,
    },
    {
      title: "Approval status",
      note: vendor.approval_status.replaceAll("_", " "),
      done: vendor.approval_status === "approved",
    },
  ];

  const handleUploadDoc = async () => {
    if (!fileUrl.trim()) {
      showNotice("Enter a document reference URL.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/v1/vendor/documents", {
        method: "POST",
        body: JSON.stringify({ doc_type: docType, file_url: fileUrl.trim() }),
      });
      setFileUrl("");
      showNotice("Document submitted for review.");
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to submit document.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Application status</span>
        <h2 className="mb-[7px] text-[23px]">
          {vendor.approval_status === "approved" ? "Shop approved" : "Onboarding checklist"}
        </h2>
        <div className="mt-5">
          {steps.map((step) => (
            <div
              className="relative grid grid-cols-[30px_1fr] gap-2.5 pb-5 before:absolute before:bottom-0 before:left-3.5 before:top-7 before:w-0.5 before:bg-[#cce0d3] before:content-[''] last:before:hidden"
              key={step.title}
            >
              <i
                className={`grid h-[29px] w-[29px] place-items-center rounded-full [&_svg]:w-[13px] ${
                  step.done ? "bg-[#edf8f1] text-forest" : "bg-[#f2f2f2] text-muted"
                }`}
              >
                <CheckIcon />
              </i>
              <span className="flex flex-col text-[9px]">
                <strong>{step.title}</strong>
                <small className="mt-[3px] text-[8px] leading-[1.6] text-muted">{step.note}</small>
              </span>
            </div>
          ))}
        </div>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Submit document</span>
        <h2 className="mb-[7px] text-[23px]">Verification upload</h2>
        <label className={fieldLabelClass}>
          Document type
          <select
            className={fieldInputClass}
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
          >
            <option>Barangay clearance</option>
            <option>Food safety attestation</option>
            <option>Business permit</option>
          </select>
        </label>
        <label className={fieldLabelClass}>
          Document URL
          <input
            className={fieldInputClass}
            value={fileUrl}
            onChange={(e) => setFileUrl(e.target.value)}
            placeholder="https://..."
          />
        </label>
        <button
          className={buttonClass({ variant: "secondary", full: true, className: "mt-4" })}
          disabled={submitting}
          onClick={() => void handleUploadDoc()}
        >
          {submitting ? "Submitting…" : "Submit document"}
        </button>
      </aside>
    </div>
  );
}
