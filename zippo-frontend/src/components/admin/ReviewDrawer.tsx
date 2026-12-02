"use client";

import { useState } from "react";
import { resolveMediaUrl } from "@/lib/api/client";
import type { AdminDocumentDTO } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

type ReviewDrawerProps = {
  type: "vendor" | "rider";
  name: string;
  status: string;
  documents: AdminDocumentDTO[];
  busy?: boolean;
  onClose: () => void;
  onApprove: (reason: string) => void;
  onReject?: (reason: string) => void;
  onSuspend?: (reason: string) => void;
};

export function ReviewDrawer({
  type,
  name,
  status,
  documents,
  busy = false,
  onClose,
  onApprove,
  onReject,
  onSuspend,
}: ReviewDrawerProps) {
  const [reason, setReason] = useState("");
  const alreadyApproved = status === "approved" || status === "verified";
  const isSuspended = status === "suspended";

  return (
    <div className={drawerClass}>
      <div className="relative z-[1]">
        <span className={eyebrowClass()}>
          {type} verification · {status.replaceAll("_", " ")}
        </span>
        <h2 className="font-serif text-[30px] font-normal">{name}</h2>
        {documents.length === 0 ? (
          <p className="my-4 text-[10px] text-muted">
            No uploaded verification documents on record yet.
          </p>
        ) : (
          <div className="my-5 grid grid-cols-2 gap-2 max-mobile:grid-cols-1">
            {documents.map((doc) => (
              <div
                className="grid grid-cols-[18px_1fr_auto] items-center gap-2 rounded-[8px] border border-line p-[11px] [&_svg]:w-3.5 [&_svg]:text-forest"
                key={doc.id}
              >
                <CheckIcon />
                <span className="flex flex-col text-[8px]">
                  <strong>{doc.doc_type}</strong>
                  <small className="mt-[3px] text-[6px] text-muted">
                    {doc.status.replaceAll("_", " ")}
                  </small>
                </span>
                <a
                  href={resolveMediaUrl(doc.file_url) ?? doc.file_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-[7px] font-bold text-burgundy"
                >
                  View
                </a>
              </div>
            ))}
          </div>
        )}
        <label className={fieldLabelClass}>
          Review note
          <textarea
            className={`${fieldInputClass} min-h-[100px]`}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Optional audit note"
          />
        </label>
      </div>
      <div className={drawerActionsClass}>
        <button className={buttonClass({ variant: "secondary" })} onClick={onClose}>
          Close
        </button>
        {onReject && status !== "rejected" && !alreadyApproved && (
          <button
            className={buttonClass({ variant: "secondary" })}
            disabled={busy}
            onClick={() => onReject(reason)}
          >
            Request changes
          </button>
        )}
        {onSuspend && alreadyApproved && !isSuspended && (
          <button
            className={buttonClass({ variant: "secondary" })}
            disabled={busy}
            onClick={() => onSuspend(reason)}
          >
            Suspend
          </button>
        )}
        {!alreadyApproved && (
          <button className={buttonClass()} disabled={busy} onClick={() => onApprove(reason)}>
            {busy ? "Approving…" : `Approve ${type}`}
          </button>
        )}
      </div>
    </div>
  );
}
