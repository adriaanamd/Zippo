"use client";

import { useState } from "react";
import { ADMIN_CUSTOMERS } from "@/mock/admin";

export function AdminCustomersTab() {
  const [blocked, setBlocked] = useState<string[]>([]);

  const toggleBlocked = (name: string) => {
    setBlocked((prev) =>
      prev.includes(name) ? prev.filter((item) => item !== name) : [...prev, name],
    );
  };

  return (
    <section className="data-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">COD support</span>
          <h2>Customer accounts</h2>
        </div>
        <input className="search-input" placeholder="Search customer…" />
      </div>
      <div className="responsive-table">
        <div className="table-head vendor-review-cols">
          <span>Customer</span>
          <span>Verified phone</span>
          <span>History</span>
          <span>COD record</span>
          <span>Limit</span>
          <span />
        </div>
        {ADMIN_CUSTOMERS.map((customer) => (
          <div className="table-row vendor-review-cols" key={customer.name}>
            <strong>{customer.name}</strong>
            <span>{customer.phone}</span>
            <span>{customer.history}</span>
            <span>{customer.codRecord}</span>
            <strong>{customer.limit}</strong>
            <button className="row-action" onClick={() => toggleBlocked(customer.name)}>
              {blocked.includes(customer.name) ? "Unblock" : "Review"}
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
