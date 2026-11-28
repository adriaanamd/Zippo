"use client";

import { useState } from "react";
import { ADMIN_CUSTOMERS } from "@/mock/admin";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  rowActionClass,
  searchInputClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";

const CUSTOMER_COLS = "min-w-[720px] grid-cols-[1.2fr_0.8fr_1fr_0.7fr_0.9fr_0.5fr]";

export function AdminCustomersTab() {
  const [blocked, setBlocked] = useState<string[]>([]);

  const toggleBlocked = (name: string) => {
    setBlocked((prev) =>
      prev.includes(name) ? prev.filter((item) => item !== name) : [...prev, name],
    );
  };

  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>COD support</span>
          <h2 className="m-0 text-[23px]">Customer accounts</h2>
        </div>
        <input className={searchInputClass} placeholder="Search customer…" />
      </div>
      <div className={responsiveTableClass}>
        <div className={`${tableHeadClass} ${CUSTOMER_COLS}`}>
          <span>Customer</span>
          <span>Verified phone</span>
          <span>History</span>
          <span>COD record</span>
          <span>Limit</span>
          <span />
        </div>
        {ADMIN_CUSTOMERS.map((customer) => (
          <div className={`${tableRowClass} ${CUSTOMER_COLS}`} key={customer.name}>
            <strong>{customer.name}</strong>
            <span>{customer.phone}</span>
            <span>{customer.history}</span>
            <span>{customer.codRecord}</span>
            <strong>{customer.limit}</strong>
            <button className={rowActionClass} onClick={() => toggleBlocked(customer.name)}>
              {blocked.includes(customer.name) ? "Unblock" : "Review"}
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
