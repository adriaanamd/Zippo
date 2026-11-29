"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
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

type AdminCustomerDTO = {
  id: string;
  full_name: string;
  email: string;
  phone: string | null;
  phone_verified: boolean;
  is_active: boolean;
  order_count: number;
  strike_count: number;
  cod_limit_centavos: number;
};

const CUSTOMER_COLS = "min-w-[720px] grid-cols-[1.2fr_0.9fr_0.7fr_0.8fr_0.8fr_0.6fr]";

export function AdminCustomersTab() {
  const { showNotice } = useNotice();
  const [customers, setCustomers] = useState<AdminCustomerDTO[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<AdminCustomerDTO[]>("/v1/admin/customers");
      setCustomers(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCustomers();
  }, [loadCustomers]);

  const toggleStatus = async (customer: AdminCustomerDTO) => {
    try {
      await apiFetch(`/v1/admin/customers/${customer.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !customer.is_active }),
      });
      showNotice(
        `${customer.full_name} ${customer.is_active ? "suspended" : "reactivated"}.`,
      );
      await loadCustomers();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to update account.");
    }
  };

  const filtered = customers.filter((c) => {
    const q = query.trim().toLowerCase();
    return (
      !q ||
      c.full_name.toLowerCase().includes(q) ||
      c.email.toLowerCase().includes(q) ||
      (c.phone ?? "").toLowerCase().includes(q)
    );
  });

  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>COD support</span>
          <h2 className="m-0 text-[23px]">Customer accounts ({filtered.length})</h2>
        </div>
        <input
          className={searchInputClass}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search customer…"
        />
      </div>
      <div className={responsiveTableClass}>
        <div className={`${tableHeadClass} ${CUSTOMER_COLS}`}>
          <span>Customer</span>
          <span>Phone</span>
          <span>History</span>
          <span>COD record</span>
          <span>Limit</span>
          <span />
        </div>
        {loading ? (
          <p className="py-6 text-center text-[10px] text-muted">Loading customers…</p>
        ) : filtered.length === 0 ? (
          <p className="py-6 text-center text-[10px] text-muted">No customer accounts found.</p>
        ) : (
          filtered.map((customer) => (
            <div className={`${tableRowClass} ${CUSTOMER_COLS}`} key={customer.id}>
              <div className="flex flex-col">
                <strong>{customer.full_name}</strong>
                <small className="text-[7px] text-muted">{customer.email}</small>
              </div>
              <span>
                {customer.phone ?? "Unset"}{" "}
                {customer.phone_verified ? "· Verified" : "· Unverified"}
              </span>
              <span>{customer.order_count} orders</span>
              <span>{customer.strike_count} strike(s)</span>
              <strong>{peso(Math.round(customer.cod_limit_centavos / 100))}</strong>
              <button className={rowActionClass} onClick={() => void toggleStatus(customer)}>
                {customer.is_active ? "Suspend" : "Activate"}
              </button>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
