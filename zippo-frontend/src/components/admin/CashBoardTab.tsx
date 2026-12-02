"use client";

import { useCallback, useEffect, useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  rowActionClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";

type AdminPayoutPayload = {
  eligible_vendors_count: number;
  eligible_orders_count: number;
  payouts: Array<{
    id: string;
    vendor_id: string;
    shop_name: string;
    payout_method: string;
    payout_account_name: string;
    payout_account_number: string;
    payout_cadence: string;
    period_label: string;
    gross_centavos: number;
    commission_centavos: number;
    net_centavos: number;
    status: string;
    transfer_reference: string;
    paid_at: string | null;
    created_at: string;
  }>;
};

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
const REMIT_COLS = "grid-cols-[1fr_1fr_1fr_1fr_1fr_1.3fr] gap-2.5 max-mobile:min-w-[760px]";
const PAYOUT_COLS =
  "grid-cols-[1.1fr_1fr_0.8fr_0.8fr_0.8fr_1.2fr] gap-2.5 max-mobile:min-w-[700px]";

export function CashBoardTab() {
  const { showNotice } = useNotice();
  const [cash, setCash] = useState<AdminCashPayload | null>(null);
  const [payoutsData, setPayoutsData] = useState<AdminPayoutPayload | null>(null);
  const [transferRefs, setTransferRefs] = useState<Record<string, string>>({});
  const [varianceNotes, setVarianceNotes] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);

  const loadCash = useCallback(async () => {
    setLoading(true);
    try {
      const [data, pData] = await Promise.all([
        apiFetch<AdminCashPayload>("/v1/admin/cash"),
        apiFetch<AdminPayoutPayload>("/v1/admin/payouts"),
      ]);
      setCash(data);
      setPayoutsData(pData);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCash();
  }, [loadCash]);

  const handleReconcile = async (remittance: AdminCashPayload["remittances"][number]) => {
    const hasVariance = remittance.variance_centavos !== 0;
    const reason = (varianceNotes[remittance.id] ?? "").trim();
    if (hasVariance && !reason) {
      showNotice("Add a note describing how the remittance variance was resolved.");
      return;
    }
    try {
      await apiFetch(`/v1/admin/remittances/${remittance.id}/reconcile`, {
        method: "POST",
        body: JSON.stringify({
          resolution_status: hasVariance ? "variance_resolved" : "reconciled",
          reason,
        }),
      });
      showNotice(hasVariance ? "Remittance variance resolution recorded." : "Remittance reconciled.");
      await loadCash();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to reconcile remittance.");
    }
  };

  const handleGeneratePayouts = async () => {
    try {
      const res = await apiFetch<{ generated_count: number }>("/v1/admin/payouts/generate", {
        method: "POST",
        body: JSON.stringify({}),
      });
      showNotice(`Generated ${res.generated_count} vendor COD payout statement(s).`);
      await loadCash();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to generate payouts.");
    }
  };

  const handleMarkPaid = async (payoutId: string) => {
    const ref = (transferRefs[payoutId] ?? "").trim();
    if (!ref) {
      showNotice("Enter the bank / GCash / Maya transfer reference number.");
      return;
    }
    try {
      await apiFetch(`/v1/admin/payouts/${payoutId}/mark-paid`, {
        method: "POST",
        body: JSON.stringify({ transfer_reference: ref }),
      });
      showNotice("Vendor payout marked as paid.");
      await loadCash();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to mark payout paid.");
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
              <StatusPill
                urgent={rem.status === "variance_pending" || rem.status === "pending"}
              >
                {rem.status.replaceAll("_", " ")}
              </StatusPill>
              {["balanced", "variance_pending", "pending"].includes(rem.status) ? (
                <div className="flex items-center gap-1.5">
                  {rem.variance_centavos !== 0 && (
                    <input
                      className={`${fieldInputClass} h-7 py-0 text-[8px]`}
                      placeholder="Resolution note"
                      value={varianceNotes[rem.id] ?? ""}
                      onChange={(e) =>
                        setVarianceNotes((prev) => ({ ...prev, [rem.id]: e.target.value }))
                      }
                    />
                  )}
                  <button className={rowActionClass} onClick={() => void handleReconcile(rem)}>
                    {rem.variance_centavos !== 0 ? "Resolve" : "Reconcile"}
                  </button>
                </div>
              ) : (
                <span className="text-[8px] text-muted">
                  {rem.status === "variance_resolved" ? "Variance resolved" : "Done"}
                </span>
              )}
            </div>
          ))
        )}
      </section>
      <section className={`${dataCardClass} mt-[18px] max-mobile:overflow-x-auto`}>
        <div className={`${cardHeadingClass} items-center`}>
          <div>
            <span className={eyebrowClass()}>Outbound COD settlement (no gateway)</span>
            <h2 className="m-0 text-[23px]">Vendor payouts</h2>
          </div>
          <button
            className={buttonClass({ size: "compact" })}
            disabled={(payoutsData?.eligible_orders_count ?? 0) === 0}
            onClick={() => void handleGeneratePayouts()}
          >
            Generate batch ({payoutsData?.eligible_orders_count ?? 0} eligible)
          </button>
        </div>
        <div className={`${tableHeadClass} ${PAYOUT_COLS}`}>
          <span>Vendor & account</span>
          <span>Period</span>
          <span>Net payout</span>
          <span>Status</span>
          <span>Cadence</span>
          <span>Transfer ref</span>
        </div>
        {!payoutsData || payoutsData.payouts.length === 0 ? (
          <p className="py-4 text-center text-[10px] text-muted">
            No vendor payout statements generated yet.
          </p>
        ) : (
          payoutsData.payouts.map((p) => (
            <div className={`${tableRowClass} ${PAYOUT_COLS}`} key={p.id}>
              <div className="flex flex-col text-[9px]">
                <strong>{p.shop_name}</strong>
                <small className="text-[7px] text-muted">
                  {p.payout_method
                    ? `${p.payout_method}: ${p.payout_account_number}`
                    : "No account set"}
                </small>
              </div>
              <span className="text-[9px]">{p.period_label}</span>
              <strong>{peso(Math.round(p.net_centavos / 100))}</strong>
              <StatusPill urgent={p.status !== "paid"}>{p.status}</StatusPill>
              <span className="text-[9px]">{p.payout_cadence}</span>
              {p.status !== "paid" ? (
                <div className="flex items-center gap-1.5">
                  <input
                    className={`${fieldInputClass} h-7 py-0 text-[9px]`}
                    placeholder="Ref #"
                    value={transferRefs[p.id] ?? ""}
                    onChange={(e) =>
                      setTransferRefs((prev) => ({ ...prev, [p.id]: e.target.value }))
                    }
                  />
                  <button className={rowActionClass} onClick={() => void handleMarkPaid(p.id)}>
                    Pay
                  </button>
                </div>
              ) : (
                <span className="text-[8px] text-forest">{p.transfer_reference}</span>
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
