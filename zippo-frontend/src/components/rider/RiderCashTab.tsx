"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type RiderCashDetailsDTO = {
  balance_centavos: number;
  carry_cap_centavos: number;
  exceeds_carry_cap: boolean;
  earnings_total_centavos?: number;
  earnings_today_centavos?: number;
  net_remittance_centavos?: number;
  surplus_payout_centavos?: number;
  collections: Array<{
    id: string;
    order_id: string;
    order_code: string;
    payer_mode: string;
    amount_centavos: number;
    fee_waived: boolean;
    status: string;
    collected_at: string;
  }>;
  remittances: Array<{
    id: string;
    expected_centavos: number;
    remitted_centavos: number;
    variance_centavos: number;
    status: string;
    created_at: string;
  }>;
};

export function RiderCashTab({ onRefreshDashboard }: { onRefreshDashboard: () => Promise<void> }) {
  const { showNotice } = useNotice();
  const [cash, setCash] = useState<RiderCashDetailsDTO | null>(null);
  const [remitPhpInput, setRemitPhpInput] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);

  const loadCash = useCallback(async () => {
    const data = await apiFetch<RiderCashDetailsDTO>("/v1/rider/cash/details");
    setCash(data);
    setRemitPhpInput(String(Math.round(data.balance_centavos / 100)));
  }, []);

  useEffect(() => {
    void loadCash().catch(() => {});
  }, [loadCash]);

  const balancePhp = Math.round((cash?.balance_centavos ?? 0) / 100);
  const capPhp = Math.round((cash?.carry_cap_centavos ?? 500000) / 100);
  const earningsTotalPhp = Math.round((cash?.earnings_total_centavos ?? 0) / 100);
  const earningsTodayPhp = Math.round((cash?.earnings_today_centavos ?? 0) / 100);
  const netRemitPhp = Math.round(
    (cash?.net_remittance_centavos ?? cash?.balance_centavos ?? 0) / 100,
  );
  const surplusPayoutPhp = Math.round((cash?.surplus_payout_centavos ?? 0) / 100);
  const pct = capPhp > 0 ? Math.min(100, Math.round((balancePhp / capPhp) * 100)) : 0;

  const parsedRemitPhp = Math.max(0, Number(remitPhpInput) || 0);
  const remittedCentavos = Math.round(parsedRemitPhp * 100);
  const variancePhp = balancePhp - parsedRemitPhp;

  const handleSubmitRemittance = async () => {
    if (!cash || cash.balance_centavos <= 0) return;
    setSubmitting(true);
    try {
      const res = await apiFetch<{ status: string; variance_centavos: number }>(
        "/v1/rider/remittances",
        {
          method: "POST",
          body: JSON.stringify({ remitted_centavos: remittedCentavos }),
        },
      );
      showNotice(
        res.variance_centavos === 0
          ? "Balanced remittance submitted for operations reconciliation."
          : `Remittance submitted with ${peso(Math.round(Math.abs(res.variance_centavos) / 100))} variance for ops review.`,
      );
      await Promise.all([loadCash(), onRefreshDashboard()]);
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to submit remittance.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <div className="mb-[15px] rounded-[14px] bg-burgundy p-[25px] text-white">
        <span className="text-[9px] text-[#ecc8cc]">Cash currently held</span>
        <strong className="mb-5 mt-[7px] block font-serif text-[42px] font-normal">
          {peso(balancePhp)}
        </strong>
        <div className="flex justify-between text-[8px]">
          <span>Carry limit</span>
          <b>{peso(capPhp)}</b>
        </div>
        <div className="my-2 h-[7px] overflow-hidden rounded-full bg-[#ffffff2b]">
          <i className="block h-full rounded-full bg-white" style={{ width: `${pct}%` }} />
        </div>
        <small className="text-[7px] text-[#ecc8cc]">{pct}% of configured carry cap</small>
      </div>
      {cash?.exceeds_carry_cap && (
        <div className="mb-[15px] rounded-[10px] border border-[#ebc2c6] bg-rose p-3.5 text-[10px] text-burgundy">
          <strong>Carry limit reached:</strong> Submit cash remittance below to unlock new job
          offers and order claims.
        </div>
      )}
      <div className="mb-[15px] grid grid-cols-3 rounded-[12px] border border-line bg-white">
        <div className="flex flex-col border-r border-line p-4">
          <span className="text-[8px] text-muted">Earnings today</span>
          <strong className="mt-1 text-[17px]">{peso(earningsTodayPhp)}</strong>
        </div>
        <div className="flex flex-col border-r border-line p-4">
          <span className="text-[8px] text-muted">Total accrued</span>
          <strong className="mt-1 text-[17px]">{peso(earningsTotalPhp)}</strong>
        </div>
        <div className="flex flex-col p-4">
          <span className="text-[8px] text-muted">
            {surplusPayoutPhp > 0 ? "Surplus payout" : "Net cash after fees"}
          </span>
          <strong className="mt-1 text-[17px] text-forest">
            {peso(surplusPayoutPhp > 0 ? surplusPayoutPhp : netRemitPhp)}
          </strong>
        </div>
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Collection ledger</span>
            <h2 className="m-0 text-[23px]">COD collections</h2>
          </div>
          <StatusPill urgent={cash?.exceeds_carry_cap}>
            {cash?.exceeds_carry_cap ? "Over cap" : "Balanced"}
          </StatusPill>
        </div>
        {!cash || cash.collections.length === 0 ? (
          <p className="border-t border-line py-4 text-[10px] text-muted">
            No COD cash collections recorded yet.
          </p>
        ) : (
          cash.collections.map((entry) => (
            <div
              className="grid grid-cols-[1fr_auto_80px] items-center gap-3 border-t border-line py-3.5 text-[9px]"
              key={entry.id}
            >
              <div className="flex flex-col">
                <strong>{entry.order_code}</strong>
                <small className="mt-[3px] text-muted">
                  {entry.payer_mode.replaceAll("_", " ")}
                </small>
              </div>
              <b>{peso(Math.round(entry.amount_centavos / 100))}</b>
              <span className={entry.fee_waived ? "text-ochre" : "text-forest"}>
                {entry.fee_waived ? "Fee waived" : "Collected"}
              </span>
            </div>
          ))
        )}
        <div className="mt-[15px] rounded-[10px] bg-warm p-[15px]">
          <div className="flex items-end justify-between gap-4 max-mobile:flex-col max-mobile:items-stretch">
            <div className="flex-1">
              <strong>End-of-shift remittance</strong>
              <p className="mb-2 mt-1 text-[8px] text-muted">
                Expected cash: {peso(balancePhp)}.{" "}
                {variancePhp === 0
                  ? "Exact match (balanced)."
                  : variancePhp > 0
                    ? `Shortage variance of ${peso(variancePhp)} will be flagged for ops.`
                    : `Over-remittance of ${peso(Math.abs(variancePhp))} will be flagged for ops.`}
              </p>
              <label className={fieldLabelClass}>
                Actual cash remitted (PHP)
                <input
                  type="number"
                  min={0}
                  className={fieldInputClass}
                  value={remitPhpInput}
                  onChange={(e) => setRemitPhpInput(e.target.value)}
                />
              </label>
            </div>
            <button
              className={buttonClass({ size: "xs", className: "px-[14px] py-2.5 text-[9px]" })}
              disabled={submitting || !cash || cash.balance_centavos <= 0}
              onClick={() => void handleSubmitRemittance()}
            >
              {submitting ? "Submitting…" : "Submit remittance"}
            </button>
          </div>
        </div>
      </section>
      <section className={`${dataCardClass} mt-[15px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Settlement log</span>
            <h2 className="m-0 text-[23px]">Remittance history</h2>
          </div>
          <StatusPill>{cash?.remittances.length ?? 0} batch(es)</StatusPill>
        </div>
        {!cash || cash.remittances.length === 0 ? (
          <p className="border-t border-line py-4 text-[10px] text-muted">
            No remittance batches submitted yet.
          </p>
        ) : (
          cash.remittances.map((rem) => (
            <div
              className="grid grid-cols-[1fr_auto_auto] items-center gap-3 border-t border-line py-3.5 text-[9px]"
              key={rem.id}
            >
              <div className="flex flex-col">
                <strong>
                  Remitted {peso(Math.round(rem.remitted_centavos / 100))} of{" "}
                  {peso(Math.round(rem.expected_centavos / 100))}
                </strong>
                <small className="mt-[3px] text-muted">
                  {new Date(rem.created_at).toLocaleString()}
                  {rem.variance_centavos !== 0
                    ? ` · variance ${peso(Math.round(rem.variance_centavos / 100))}`
                    : ""}
                </small>
              </div>
              <StatusPill urgent={rem.status === "variance_pending"}>
                {rem.status.replaceAll("_", " ")}
              </StatusPill>
            </div>
          ))
        )}
      </section>
    </>
  );
}
