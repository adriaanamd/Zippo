"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";

const ORDER_FILTERS = ["All", "New", "Preparing", "Ready", "Completed"] as const;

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
      <div className="workspace-toolbar">
        <div className="segmented">
          {ORDER_FILTERS.map((item) => (
            <button
              className={filter === item ? "active" : ""}
              onClick={() => setFilter(item)}
              key={item}
            >
              {item}
            </button>
          ))}
        </div>
        <input className="search-input" placeholder="Search order reference…" />
      </div>
      <section className="data-card">
        <div className="responsive-table vendor-order-table">
          <div className="table-head vendor-cols">
            <span>Order</span>
            <span>Delivery</span>
            <span>Total</span>
            <span>Status</span>
            <span>Action</span>
          </div>
          {rows
            .filter((row) => filter === "All" || row.status.includes(filter))
            .map((row, i) => (
              <div className="table-row vendor-cols" key={row.id}>
                <div>
                  <strong>{row.id}</strong>
                  <span>{row.item}</span>
                </div>
                <span>{row.window}</span>
                <strong>{peso(row.total)}</strong>
                <span className={`status-pill ${row.status === "New" ? "urgent" : ""}`}>
                  {row.status}
                </span>
                <button
                  className="row-action"
                  onClick={() => (i === 0 ? onAccept() : setDrawerOpen(!drawerOpen))}
                >
                  {i === 0 && !accepted ? "Accept" : "Update status"}
                </button>
              </div>
            ))}
        </div>
      </section>
      {drawerOpen && (
        <div className="action-drawer">
          <div>
            <span className="eyebrow">Update fulfillment</span>
            <h2>ZP-240117</h2>
            <p>Move this order to the next stage only when the gift is actually ready.</p>
          </div>
          <div className="drawer-actions">
            <button className="button secondary" onClick={() => setDrawerOpen(false)}>
              Cancel
            </button>
            <button className="button" onClick={() => setDrawerOpen(false)}>
              Mark ready for pickup
            </button>
          </div>
        </div>
      )}
    </>
  );
}
