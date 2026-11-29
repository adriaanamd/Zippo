"use client";

import { useCallback, useEffect, useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  rowActionClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";

type AdminCashPayload = {
  collected_today_centavos: number;
  held_by_riders_centavos: number;
  active_balances_count: number;
  remitted_centavos: number;
  reconciled_batches_count: number;
  variance_centavos: number;
  ledger_entries: Array<{
    id: string;
    account_code: string;
    order_code: string;
    debit_centavos: number;
    credit_centavos: number;
    memo: string;
    created_at: string;
  }>;
  remittances: Array<{
    id: string;
    rider_name: string;
    expected_centavos: number;
    remitted_centavos: number;
    variance_centavos: number;
    status: string;
    created_at: string;
  }>;
};

const LEDGER_COLS = "grid-cols-[110px_1fr_1.2fr_1fr_1fr_1fr] gap-2.5 max-mobile:min-w-[650px]";
const REMIT_COLS = "grid-cols-[1fr_1fr_1fr_1fr_1fr_80px] gap-2.5 max-mobile:min-w-[650px]";

export function CashBoardTab() {
  const { showNotice } = useNotice();
  const [cash, setCash] = useState<AdminCashPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const loadCash = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<AdminCashPayload>("/v1/admin/cash");
      setCash(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCash();
  }, [loadCash]);

  const handleReconcile = async (id: string) => {
    try {
      await apiFetch(`/v1/admin/remittances/${id}/reconcile`, { method: "POST" });
      showNotice("Remittance reconciled.");
      await loadCash();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to reconcile remittance.");
    }
  };

  if (loading && !cash) {
    return <p className="text-[12px] text-muted">Loading cash & ledger…</p>;
  }

  const stats: StatMetric[] = [
    {
      label: "Collected COD",
      value: peso(Math.round((cash?.collected_today_centavos ?? 0) / 100)),
      note: "Recorded collections",
    },
    {
      label: "Held by riders",
      value: peso(Math.round((cash?.held_by_riders_centavos ?? 0) / 100)),
      note: `${cash?.active_balances_count ?? 0} active balance(s)`,
    },
    {
      label: "Remitted",
      value: peso(Math.round((cash?.remitted_centavos ?? 0) / 100)),
      note: `${cash?.reconciled_batches_count ?? 0} reconciled batch(es)`,
    },
    {
      label: "Variance",
      value: peso(Math.round((cash?.variance_centavos ?? 0) / 100)),
      note: cash?.variance_centavos === 0 ? "Ledger balanced" : "Review variance",
    },
  ];

  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {stats.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <section className={`${dataCardClass} mt-[18px] max-mobile:overflow-x-auto`}>
        <div className={`${cardHeadingClass} items-center`}>
          <div>
            <span className={eyebrowClass()}>Shift handovers</span>
            <h2 className="m-0 text-[23px]">Rider remittances</h2>
          </div>
          <StatusPill>{cash?.remittances.length ?? 0} record(s)</StatusPill>
        </div>
        <div className={`${tableHeadClass} ${REMIT_COLS}`}>
          <span>Rider</span>
          <span>Expected</span>
          <span>Remitted</span>
          <span>Variance</span>
          <span>Status</span>
          <span />
        </div>
        {!cash || cash.remittances.length === 0 ? (
          <p className="py-4 text-center text-[10px] text-muted">No remittances submitted yet.</p>
        ) : (
          cash.remittances.map((rem) => (
            <div className={`${tableRowClass} ${REMIT_COLS}`} key={rem.id}>
              <strong>{rem.rider_name}</strong>
              <span>{peso(Math.round(rem.expected_centavos / 100))}</span>
              <span>{peso(Math.round(rem.remitted_centavos / 100))}</span>
              <span>{peso(Math.round(rem.variance_centavos / 100))}</span>
              <StatusPill urgent={rem.status !== "reconciled"}>{rem.status}</StatusPill>
              {rem.status !== "reconciled" ? (
                <button className={rowActionClass} onClick={() => void handleReconcile(rem.id)}>
                  Reconcile
                </button>
              ) : (
                <span className="text-[8px] text-muted">Done</span>
              )}
            </div>
          ))
        )}
      </section>
      <section className={`${dataCardClass} mt-[18px] max-mobile:overflow-x-auto`}>
        <div className={`${cardHeadingClass} items-center`}>
          <div>
            <span className={eyebrowClass()}>PostgreSQL accounting</span>
            <h2 className="m-0 text-[23px]">Double-entry ledger</h2>
          </div>
          <StatusPill>Balanced invariant</StatusPill>
        </div>
        <div className={`${tableHeadClass} ${LEDGER_COLS}`}>
          <span>Entry</span>
          <span>Account</span>
          <span>Reference</span>
          <span>Debit</span>
          <span>Credit</span>
          <span>Memo</span>
        </div>
        {!cash || cash.ledger_entries.length === 0 ? (
          <p className="py-4 text-center text-[10px] text-muted">No ledger entries posted yet.</p>
        ) : (
          cash.ledger_entries.map((entry) => (
            <div className={`${tableRowClass} ${LEDGER_COLS}`} key={entry.id}>
              <strong>{entry.id.slice(0, 8)}</strong>
              <span>{entry.account_code}</span>
              <span>{entry.order_code}</span>
              <span>
                {entry.debit_centavos > 0 ? peso(Math.round(entry.debit_centavos / 100)) : "—"}
              </span>
              <span>
                {entry.credit_centavos > 0 ? peso(Math.round(entry.credit_centavos / 100)) : "—"}
              </span>
              <span className="truncate">{entry.memo}</span>
            </div>
          ))
        )}
      </section>
    </>
  );
}
