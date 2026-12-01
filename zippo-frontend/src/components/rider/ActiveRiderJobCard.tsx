"use client";

import { useState, type ChangeEvent } from "react";
import { RIDER_JOB_STAGES } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch, resolveMediaUrl } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { RiderAssignmentDTO } from "@/components/rider/RiderPortal";
import { buttonClass, fieldInputClass, fieldLabelClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { StatusPill } from "@/components/ui/StatusPill";

function stageIndexForOrderStatus(status: string): number {
  switch (status) {
    case "rider_assigned":
      return 1;
    case "picked_up":
      return 2;
    case "delivered":
      return 3;
    case "cash_collected":
    case "cash_remitted":
      return 4;
    default:
      return 0;
  }
}

export function ActiveRiderJobCard({
  assignment,
  onRefresh,
}: {
  assignment: RiderAssignmentDTO;
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [busy, setBusy] = useState(false);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [proofPhotoUrl, setProofPhotoUrl] = useState<string>("");
  const [recipientCode, setRecipientCode] = useState("");
  const stage = stageIndexForOrderStatus(assignment.order_status);
  const collectibleCentavos = assignment.collectible_centavos ?? assignment.total_centavos;
  const totalPhp = Math.round(collectibleCentavos / 100);
  const feeWaived = Boolean(assignment.fee_waived_estimate);

  const handlePhotoSelect = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingPhoto(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await apiFetch<{ photo_url: string }>(
        `/v1/rider/jobs/${assignment.order_id}/proof-photo`,
        { method: "POST", body: form },
      );
      setProofPhotoUrl(res.photo_url);
      showNotice("Proof photo uploaded.");
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to upload proof photo.");
    } finally {
      setUploadingPhoto(false);
    }
  };

  const handleAction = async () => {
    if (assignment.order_status === "picked_up") {
      if (!proofPhotoUrl) {
        showNotice("Upload a proof-of-delivery photo first.");
        return;
      }
      if (!assignment.is_surprise && !/^\d{4}$/.test(recipientCode.trim())) {
        showNotice("Enter the 4-digit numeric recipient confirmation PIN.");
        return;
      }
    }
    setBusy(true);
    try {
      if (assignment.order_status === "rider_assigned") {
        await apiFetch(`/v1/rider/jobs/${assignment.order_id}/pickup`, { method: "POST" });
        showNotice("Pickup confirmed. Live tracking is now active.");
      } else if (assignment.order_status === "picked_up") {
        await apiFetch(`/v1/rider/jobs/${assignment.order_id}/deliver`, {
          method: "POST",
          body: JSON.stringify({
            photo_url: proofPhotoUrl,
            recipient_code: assignment.is_surprise ? null : recipientCode.trim(),
          }),
        });
        showNotice("Delivery proof recorded.");
      } else if (assignment.order_status === "delivered") {
        const res = await apiFetch<{ collected_centavos: number; fee_waived: boolean }>(
          `/v1/rider/jobs/${assignment.order_id}/collect-cash`,
          { method: "POST" },
        );
        const collectedPhp = Math.round(res.collected_centavos / 100);
        showNotice(
          res.fee_waived
            ? `Collected ${peso(collectedPhp)} COD cash (delivery fee waived for late SLA).`
            : `Collected ${peso(collectedPhp)} COD cash.`,
        );
      }
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to update delivery step.");
    } finally {
      setBusy(false);
    }
  };

  const actionLabel =
    assignment.order_status === "rider_assigned"
      ? "Confirm pickup"
      : assignment.order_status === "picked_up"
        ? "Mark delivered"
        : assignment.order_status === "delivered"
          ? feeWaived
            ? `Collect ${peso(totalPhp)} cash (late fee waived)`
            : `Collect ${peso(totalPhp)} cash`
          : null;

  return (
    <section className="rounded-[15px] border border-line bg-white p-[25px] shadow-[0_12px_30px_rgba(50,20,20,0.06)]">
      <div className="flex justify-between">
        <StatusPill>{assignment.order_status.replaceAll("_", " ")}</StatusPill>
        <strong>{assignment.order_code}</strong>
      </div>
      <h2 className="my-5 text-[20px]">
        {stage < 2
          ? assignment.vendor_name || "Vendor pickup"
          : assignment.recipient_address || assignment.recipient_name}
      </h2>
      <p className="text-[11px] text-muted">
        {assignment.vendor_name} → {assignment.recipient_name} ({assignment.recipient_address})
      </p>
      <div className="my-[25px] grid grid-cols-5">
        {RIDER_JOB_STAGES.map((label, i) => {
          const done = i <= stage;
          return (
            <span
              className={`relative text-center before:absolute before:-left-1/2 before:top-3 before:h-0.5 before:w-full before:content-[''] first:before:hidden ${
                done ? "before:bg-burgundy" : "before:bg-[#ded9d8]"
              }`}
              key={label}
            >
              <i
                className={`relative z-[1] mx-auto grid h-[25px] w-[25px] place-items-center rounded-full text-[8px] not-italic [&_svg]:w-[11px] ${
                  done ? "bg-burgundy text-white" : "bg-[#eee]"
                }`}
              >
                {i < stage ? <CheckIcon /> : i + 1}
              </i>
              <small className="mt-1.5 block text-[6px] text-muted">{label}</small>
            </span>
          );
        })}
      </div>
      {assignment.order_status === "picked_up" && (
        <div className="mb-3 space-y-2.5 rounded-[10px] border border-line bg-warm p-3">
          {assignment.is_surprise ? (
            <p className="m-0 rounded-[7px] bg-[#fff2dc] px-2.5 py-2 text-[9px] font-semibold text-[#8b5808]">
              Surprise gift — photo proof only. Do not ask for a PIN
              {assignment.hide_sender_name ? " or reveal the sender's name." : "."}
            </p>
          ) : (
            <label className={fieldLabelClass}>
              4-digit recipient confirmation PIN (required)
              <input
                className={fieldInputClass}
                inputMode="numeric"
                maxLength={4}
                placeholder="e.g. 4829"
                value={recipientCode}
                onChange={(e) => setRecipientCode(e.target.value.replace(/\D/g, "").slice(0, 4))}
              />
            </label>
          )}
          <label className={fieldLabelClass}>
            Proof-of-delivery photo (required)
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              disabled={uploadingPhoto}
              onChange={(e) => void handlePhotoSelect(e)}
              className="mt-1 block w-full text-[10px] text-muted file:mr-3 file:rounded-[7px] file:border file:border-line file:bg-white file:px-2.5 file:py-1.5 file:text-[9px] file:font-bold file:text-ink"
            />
          </label>
          {uploadingPhoto && <p className="m-0 text-[9px] text-muted">Uploading proof photo…</p>}
          {proofPhotoUrl && (
            <img
              src={resolveMediaUrl(proofPhotoUrl) ?? ""}
              alt="Proof of delivery preview"
              className="h-32 w-full rounded-[8px] border border-line object-cover"
            />
          )}
        </div>
      )}
      {actionLabel ? (
        <button
          className={buttonClass({ full: true })}
          disabled={busy || uploadingPhoto}
          onClick={() => void handleAction()}
        >
          {busy ? "Updating…" : actionLabel}
        </button>
      ) : (
        <div className="flex items-center gap-2.5 rounded-[10px] bg-[#eff8f2] p-3.5 text-forest">
          <CheckIcon />
          <span className="flex flex-col text-[10px]">
            <strong>Job complete</strong>
            <small className="mt-0.5 text-[8px]">
              {peso(totalPhp)} recorded on your rider cash balance.
            </small>
          </span>
        </div>
      )}
    </section>
  );
}
