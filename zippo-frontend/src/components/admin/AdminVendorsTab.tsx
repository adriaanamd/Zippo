"use client";

import { useState } from "react";
import { ADMIN_VENDORS } from "@/mock/admin";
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

export function AdminVendorsTab() {
  const [selected, setSelected] = useState<string | null>(null);
  const [approved, setApproved] = useState<string[]>([]);

  return (
    <>
      <div className="mb-4 flex items-center justify-between rounded-[11px] border border-[#eedcb9] bg-[#fff8e9] p-4 max-mobile:flex-col max-mobile:items-start max-mobile:gap-3">
        <div className="flex items-center gap-3">
          <span className="grid h-[34px] w-[34px] place-items-center rounded-[9px] bg-[#f2d59f] font-extrabold text-[#754a04]">
            2
          </span>
          <div>
            <strong>Two vendors need document review</strong>
            <p className="mb-0 mt-1 text-[8px] text-muted">
              Review business identity, address, and permits before approval.
            </p>
          </div>
        </div>
        <button className={buttonClass({ variant: "secondary" })}>Review oldest first</button>
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Marketplace</span>
            <h2 className="m-0 text-[23px]">Vendor directory</h2>
          </div>
          <input className={searchInputClass} placeholder="Search shop…" />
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
          {ADMIN_VENDORS.map((vendor) => {
            const currentStatus = approved.includes(vendor.shop) ? "Approved" : vendor.status;
            return (
              <button
                className={`${tableRowClass} ${VENDOR_REVIEW_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
                onClick={() => setSelected(vendor.shop)}
                key={vendor.shop}
              >
                <strong>{vendor.shop}</strong>
                <span>{vendor.category}</span>
                <span>{vendor.area}</span>
                <span>{vendor.catalog}</span>
                <StatusPill urgent={currentStatus.includes("Pending")}>{currentStatus}</StatusPill>
                <b>Review</b>
              </button>
            );
          })}
        </div>
      </section>
      {selected && (
        <ReviewDrawer
          type="vendor"
          name={selected}
          onClose={() => setSelected(null)}
          onApprove={() => {
            setApproved([...approved, selected]);
            setSelected(null);
          }}
        />
      )}
    </>
  );
}
