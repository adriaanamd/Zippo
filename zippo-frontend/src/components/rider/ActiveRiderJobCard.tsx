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
  const [showIssueForm, setShowIssueForm] = useState(false);
  const [issueOutcome, setIssueOutcome] = useState<"failed_delivery" | "refused_at_door">(
    "failed_delivery",
  );
  const [issueReason, setIssueReason] = useState("");
  const [contactAttempts, setContactAttempts] = useState(2);
  const [waitedMinutes, setWaitedMinutes] = useState(10);
  const [noCashAvailable, setNoCashAvailable] = useState(false);
  const [returnToVendor, setReturnToVendor] = useState(false);
  const stage = stageIndexForOrderStatus(assignment.order_status);
  const collectibleCentavos = assignment.collectible_centavos ?? assignment.total_centavos;
  const totalPhp = Math.round(collectibleCentavos / 100);
  const feeWaived = Boolean(assignment.fee_waived_estimate);
  const needsPrepayCash =
    assignment.payer_mode === "buyer_prepay" &&
    !assignment.prepay_collected &&
    assignment.order_status === "rider_assigned";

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
      if (needsPrepayCash) {
        const res = await apiFetch<{ collected_centavos: number }>(
          `/v1/rider/jobs/${assignment.order_id}/collect-cash`,
          { method: "POST" },
        );
        showNotice(`Collected ${peso(Math.round(res.collected_centavos / 100))} pre-pay cash.`);
      } else if (assignment.order_status === "rider_assigned") {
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

  const handleReportIssue = async () => {
    if (!issueReason.trim()) {
      showNotice("Enter a short reason for the failed or refused delivery.");
      return;
    }
    setBusy(true);
    try {
      await apiFetch(`/v1/rider/jobs/${assignment.order_id}/fail`, {
        method: "POST",
        body: JSON.stringify({
          outcome: issueOutcome,
          reason: issueReason.trim(),
          contact_attempts: contactAttempts,
          waited_minutes: waitedMinutes,
          no_cash_available: noCashAvailable,
          return_to_vendor: returnToVendor,
        }),
      });
      showNotice(
        issueOutcome === "refused_at_door"
          ? "Door refusal logged and reported to operations."
          : "Failed delivery attempt logged.",
      );
      setShowIssueForm(false);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to report delivery issue.");
    } finally {
      setBusy(false);
    }
  };

  const actionLabel = needsPrepayCash
    ? `Collect ${peso(totalPhp)} pre-pay cash`
    : assignment.order_status === "rider_assigned"
      ? "Confirm pickup"
      : assignment.order_status === "picked_up"
        ? "Mark delivered"
        : assignment.order_status === "delivered"
          ? feeWaived
            ? `Collect ${peso(totalPhp)} cash (late fee waived)`
            : `Collect ${peso(totalPhp)} cash`
          : null;

  const navLat = needsPrepayCash
    ? assignment.prepay_lat
    : stage < 2
      ? assignment.vendor_lat
      : assignment.recipient_lat;
  const navLng = needsPrepayCash
    ? assignment.prepay_lng
    : stage < 2
      ? assignment.vendor_lng
      : assignment.recipient_lng;
  const navHref =
    navLat != null && navLng != null
      ? `https://www.google.com/maps/dir/?api=1&destination=${navLat},${navLng}`
      : null;

  return (
    <section className="rounded-[15px] border border-line bg-white p-[25px] shadow-[0_12px_30px_rgba(50,20,20,0.06)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <StatusPill urgent={Boolean(assignment.is_late_risk)}>
            {assignment.order_status.replaceAll("_", " ")}
          </StatusPill>
          {assignment.is_late_risk && <StatusPill urgent>Late-risk SLA</StatusPill>}
        </div>
        <strong>{assignment.order_code}</strong>
      </div>
      <h2 className="my-5 text-[20px]">
        {needsPrepayCash
          ? assignment.prepay_address || "Buyer pre-pay stop"
          : stage < 2
            ? assignment.vendor_name || "Vendor pickup"
            : assignment.recipient_address || assignment.recipient_name}
      </h2>
      <p className="text-[11px] text-muted">
        {assignment.vendor_name} → {assignment.recipient_name} ({assignment.recipient_address})
      </p>
      {(assignment.product_name ||
        assignment.delivery_notes ||
        assignment.buyer_phone ||
        assignment.vendor_phone ||
        navHref) && (
        <div className="mt-3 space-y-1.5 rounded-[10px] border border-line bg-warm p-3 text-[10px]">
          {assignment.product_name && (
            <div className="flex flex-wrap items-center gap-2">
              <strong>
                Item: {assignment.quantity ?? 1}× {assignment.product_name}
              </strong>
              {assignment.is_food && (
                <span className="rounded-full bg-[#fff2dc] px-2 py-0.5 text-[8px] font-bold text-[#8b5808]">
                  Food item · handle upright
                </span>
              )}
            </div>
          )}
          {assignment.delivery_notes && (
            <p className="m-0 text-muted">
              <strong>Notes:</strong> {assignment.delivery_notes}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-3 pt-1">
            {assignment.vendor_phone && (
              <a
                href={`tel:${assignment.vendor_phone}`}
                className="font-bold text-burgundy underline"
              >
                Call vendor
              </a>
            )}
            {assignment.buyer_phone && (
              <a
                href={`tel:${assignment.buyer_phone}`}
                className="font-bold text-burgundy underline"
              >
                Call buyer
              </a>
            )}
            {navHref && (
              <a
                href={navHref}
                target="_blank"
                rel="noreferrer"
                className="font-bold text-forest underline"
              >
                Navigate in Google Maps ↗
              </a>
            )}
          </div>
        </div>
      )}
      {needsPrepayCash && (
        <div className="mt-2.5 rounded-[9px] border border-[#eed8af] bg-[#fff9ee] px-3 py-2 text-[10px] text-[#754a04]">
          <strong>Pre-pay cash stop first:</strong> Collect {peso(totalPhp)} from the buyer
          {assignment.prepay_address ? ` at ${assignment.prepay_address}` : ""} before going to{" "}
          {assignment.vendor_name}.
        </div>
      )}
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
      {assignment.order_status === "picked_up" && (
        <div className="mt-3 border-t border-line pt-3">
          <button
            type="button"
            className={buttonClass({ variant: "secondary", full: true, size: "xs" })}
            onClick={() => setShowIssueForm((prev) => !prev)}
          >
            {showIssueForm ? "Close delivery issue form" : "Report refused / failed delivery"}
          </button>
          {showIssueForm && (
            <div className="mt-3 space-y-2.5 rounded-[10px] border border-[#ebc2c6] bg-rose/40 p-3">
              <label className={fieldLabelClass}>
                Outcome
                <select
                  className={fieldInputClass}
                  value={issueOutcome}
                  onChange={(e) =>
                    setIssueOutcome(
                      e.target.value === "refused_at_door" ? "refused_at_door" : "failed_delivery",
                    )
                  }
                >
                  <option value="failed_delivery">
                    Failed delivery (unreachable / bad address)
                  </option>
                  <option value="refused_at_door">Recipient refused at door / no cash</option>
                </select>
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label className={fieldLabelClass}>
                  Contact attempts
                  <input
                    type="number"
                    min={0}
                    max={20}
                    className={fieldInputClass}
                    value={contactAttempts}
                    onChange={(e) => setContactAttempts(Number(e.target.value))}
                  />
                </label>
                <label className={fieldLabelClass}>
                  Waited (mins)
                  <input
                    type="number"
                    min={0}
                    max={120}
                    className={fieldInputClass}
                    value={waitedMinutes}
                    onChange={(e) => setWaitedMinutes(Number(e.target.value))}
                  />
                </label>
              </div>
              <label className={fieldLabelClass}>
                Details / reason
                <input
                  className={fieldInputClass}
                  placeholder="e.g. No answer after 2 calls and 10 min wait"
                  value={issueReason}
                  onChange={(e) => setIssueReason(e.target.value)}
                />
              </label>
              <label className="flex items-center gap-2 text-[10px] text-ink">
                <input
                  type="checkbox"
                  checked={noCashAvailable}
                  onChange={(e) => setNoCashAvailable(e.target.checked)}
                />
                No COD cash available at door (counts as COD strike)
              </label>
              <label className="flex items-center gap-2 text-[10px] text-ink">
                <input
                  type="checkbox"
                  checked={returnToVendor}
                  onChange={(e) => setReturnToVendor(e.target.checked)}
                />
                Returning perishable/gift item to vendor
              </label>
              <button
                type="button"
                className={buttonClass({ full: true, size: "xs" })}
                disabled={busy}
                onClick={() => void handleReportIssue()}
              >
                {busy ? "Submitting…" : "Submit delivery issue"}
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
