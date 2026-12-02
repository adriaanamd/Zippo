"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminVendorDTO } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  searchInputClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";
import { ReviewDrawer } from "@/components/admin/ReviewDrawer";

const VENDOR_REVIEW_COLS = "min-w-[720px] grid-cols-[1.2fr_0.8fr_1fr_0.7fr_0.9fr_0.5fr]";

export function AdminVendorsTab({
  vendors,
  onRefresh,
}: {
  vendors: AdminVendorDTO[];
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);

  const pendingVendors = vendors.filter((v) => v.approval_status !== "approved");
  const filtered = vendors.filter((v) => {
    const q = query.trim().toLowerCase();
    return (
      !q ||
      v.shop_name.toLowerCase().includes(q) ||
      v.area.toLowerCase().includes(q) ||
      v.category.toLowerCase().includes(q)
    );
  });
  const selected = vendors.find((v) => v.id === selectedId) ?? null;

  const runVendorDecision = async (
    action: "approve" | "reject" | "suspend",
    reason: string,
    notice: string,
  ) => {
    if (!selected) return;
    setBusy(true);
    try {
      await apiFetch(`/v1/admin/vendors/${selected.id}/${action}`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      showNotice(`${selected.shop_name} ${notice}`);
      setSelectedId(null);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : `Failed to ${action} vendor.`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {pendingVendors.length > 0 && (
        <div className="mb-4 flex items-center justify-between rounded-[11px] border border-[#eedcb9] bg-[#fff8e9] p-4 max-mobile:flex-col max-mobile:items-start max-mobile:gap-3">
          <div className="flex items-center gap-3">
            <span className="grid h-[34px] w-[34px] place-items-center rounded-[9px] bg-[#f2d59f] font-extrabold text-[#754a04]">
              {pendingVendors.length}
            </span>
            <div>
              <strong>{pendingVendors.length} vendor(s) need document review</strong>
              <p className="mb-0 mt-1 text-[8px] text-muted">
                Review business identity, address, and permits before approval.
              </p>
            </div>
          </div>
          <button
            className={buttonClass({ variant: "secondary" })}
            onClick={() => setSelectedId(pendingVendors[0].id)}
          >
            Review oldest first
          </button>
        </div>
      )}
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Marketplace</span>
            <h2 className="m-0 text-[23px]">Vendor directory ({filtered.length})</h2>
          </div>
          <input
            className={searchInputClass}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search shop…"
          />
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${VENDOR_REVIEW_COLS}`}>
            <span>Shop</span>
            <span>Category</span>
            <span>Area</span>
            <span>Catalog</span>
            <span>Status</span>
            <span />
          </div>
          {filtered.map((vendor) => {
            const isPending = vendor.approval_status !== "approved";
            return (
              <button
                className={`${tableRowClass} ${VENDOR_REVIEW_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
                onClick={() => setSelectedId(vendor.id)}
                key={vendor.id}
              >
                <strong>{vendor.shop_name}</strong>
                <span>{vendor.category}</span>
                <span>{vendor.area}</span>
                <span>{vendor.product_count} products</span>
                <StatusPill urgent={isPending}>
                  {vendor.approval_status.replaceAll("_", " ")}
                </StatusPill>
                <b>Review</b>
              </button>
            );
          })}
        </div>
      </section>
      {selected && (
        <ReviewDrawer
          type="vendor"
          name={selected.shop_name}
          status={selected.approval_status}
          documents={selected.documents}
          busy={busy}
          onClose={() => setSelectedId(null)}
          onApprove={(reason) => void runVendorDecision("approve", reason, "approved.")}
          onReject={(reason) => void runVendorDecision("reject", reason, "returned for updates.")}
          onSuspend={(reason) => void runVendorDecision("suspend", reason, "suspended.")}
        />
      )}
    </>
  );
}
