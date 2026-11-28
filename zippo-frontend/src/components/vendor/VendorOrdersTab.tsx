"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";
import {
  buttonClass,
  dataCardClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  responsiveTableClass,
  rowActionClass,
  searchInputClass,
  segmentedButtonClass,
  segmentedGroupClass,
  tableHeadClass,
  tableRowClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

const ORDER_FILTERS = ["All", "New", "Preparing", "Ready", "Completed"] as const;
const VENDOR_COLS = "min-w-[660px] grid-cols-[1.5fr_1fr_0.6fr_0.8fr_0.7fr]";

type VendorOrdersTabProps = {
  accepted: boolean;
  onAccept: () => void;
};

export function VendorOrdersTab({ accepted, onAccept }: VendorOrdersTabProps) {
  const [filter, setFilter] = useState<string>("All");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const rows = [{ ...ORDERS[0], status: accepted ? "Preparing" : "New" }, ...ORDERS.slice(1)];

  return (
    <>
      <div className={workspaceToolbarClass}>
        <div className={segmentedGroupClass}>
          {ORDER_FILTERS.map((item) => (
            <button
              className={segmentedButtonClass(filter === item)}
              onClick={() => setFilter(item)}
              key={item}
            >
              {item}
            </button>
          ))}
        </div>
        <input className={searchInputClass} placeholder="Search order reference…" />
      </div>
      <section className={dataCardClass}>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${VENDOR_COLS}`}>
            <span>Order</span>
            <span>Delivery</span>
            <span>Total</span>
            <span>Status</span>
            <span>Action</span>
          </div>
          {rows
            .filter((row) => filter === "All" || row.status.includes(filter))
            .map((row, i) => (
              <div className={`${tableRowClass} ${VENDOR_COLS}`} key={row.id}>
                <div className="flex flex-col">
                  <strong>{row.id}</strong>
                  <span className="mt-[3px] text-muted">{row.item}</span>
                </div>
                <span>{row.window}</span>
                <strong>{peso(row.total)}</strong>
                <StatusPill urgent={row.status === "New"}>{row.status}</StatusPill>
                <button
                  className={rowActionClass}
                  onClick={() => (i === 0 ? onAccept() : setDrawerOpen(!drawerOpen))}
                >
                  {i === 0 && !accepted ? "Accept" : "Update status"}
                </button>
              </div>
            ))}
        </div>
      </section>
      {drawerOpen && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>Update fulfillment</span>
            <h2 className="font-serif text-[30px] font-normal">ZP-240117</h2>
            <p>Move this order to the next stage only when the gift is actually ready.</p>
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => setDrawerOpen(false)}
            >
              Cancel
            </button>
            <button className={buttonClass()} onClick={() => setDrawerOpen(false)}>
              Mark ready for pickup
            </button>
          </div>
        </div>
      )}
    </>
  );
}
