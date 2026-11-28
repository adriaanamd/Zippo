"use client";

import { useState } from "react";
import { ADMIN_VENDORS } from "@/mock/admin";
import { ReviewDrawer } from "@/components/admin/ReviewDrawer";

export function AdminVendorsTab() {
  const [selected, setSelected] = useState<string | null>(null);
  const [approved, setApproved] = useState<string[]>([]);

  return (
    <>
      <div className="queue-summary">
        <div>
          <span className="queue-icon">2</span>
          <div>
            <strong>Two vendors need document review</strong>
            <p>Review business identity, address, and permits before approval.</p>
          </div>
        </div>
        <button className="button secondary">Review oldest first</button>
      </div>
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Marketplace</span>
            <h2>Vendor directory</h2>
          </div>
          <input className="search-input" placeholder="Search shop…" />
        </div>
        <div className="responsive-table">
          <div className="table-head vendor-review-cols">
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
                className="table-row vendor-review-cols clickable"
                onClick={() => setSelected(vendor.shop)}
                key={vendor.shop}
              >
                <strong>{vendor.shop}</strong>
                <span>{vendor.category}</span>
                <span>{vendor.area}</span>
                <span>{vendor.catalog}</span>
                <span
                  className={`status-pill ${currentStatus.includes("Pending") ? "urgent" : ""}`}
                >
                  {currentStatus}
                </span>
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
