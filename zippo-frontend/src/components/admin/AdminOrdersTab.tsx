"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";
import { AdminOrderTable } from "@/components/admin/AdminOrderTable";

const ORDER_FILTERS = ["All", "Active", "Late risk", "Delivered", "Cancelled"] as const;

export function AdminOrdersTab() {
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("All");
  const order = ORDERS.find((item) => item.id === selected);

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
        <input className="search-input" placeholder="Search order, buyer, vendor…" />
      </div>
      <section className="data-card">
        <AdminOrderTable onSelect={setSelected} />
      </section>
      {order && (
        <div className="action-drawer detail-drawer">
          <div>
            <span className="eyebrow">Order detail</span>
            <h2>{order.id}</h2>
            <div className="detail-grid">
              <span>
                <small>Buyer</small>
                <strong>{order.buyer}</strong>
              </span>
              <span>
                <small>Vendor</small>
                <strong>{order.vendor}</strong>
              </span>
              <span>
                <small>Fulfillment</small>
                <strong>{order.status}</strong>
              </span>
              <span>
                <small>Cash</small>
                <strong>{order.cash}</strong>
              </span>
              <span>
                <small>Window</small>
                <strong>{order.window}</strong>
              </span>
              <span>
                <small>Exact total</small>
                <strong>{peso(order.total)}</strong>
              </span>
            </div>
            <h3>Immutable event history</h3>
            <div className="event-list">
              <p>
                <i />
                1:08 PM · Vendor accepted order
              </p>
              <p>
                <i />
                1:12 PM · Preparation started
              </p>
              <p>
                <i />
                1:24 PM · Dispatch feasibility checked
              </p>
            </div>
          </div>
          <div className="drawer-actions">
            <button className="button secondary" onClick={() => setSelected(null)}>
              Close
            </button>
            <button className="button">Add support note</button>
          </div>
        </div>
      )}
    </>
  );
}
