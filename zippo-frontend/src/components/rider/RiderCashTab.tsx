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
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type RiderCashDetailsDTO = {
  balance_centavos: number;
  carry_cap_centavos: number;
  exceeds_carry_cap: boolean;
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
  const [submitting, setSubmitting] = useState(false);

  const loadCash = useCallback(async () => {
    const data = await apiFetch<RiderCashDetailsDTO>("/v1/rider/cash/details");
    setCash(data);
  }, []);

  useEffect(() => {
    void loadCash().catch(() => {});
  }, [loadCash]);

  const balancePhp = Math.round((cash?.balance_centavos ?? 0) / 100);
  const capPhp = Math.round((cash?.carry_cap_centavos ?? 500000) / 100);
  const pct = capPhp > 0 ? Math.min(100, Math.round((balancePhp / capPhp) * 100)) : 0;

  const handleSubmitRemittance = async () => {
    if (!cash || cash.balance_centavos <= 0) return;
    setSubmitting(true);
    try {
      await apiFetch("/v1/rider/remittances", {
        method: "POST",
        body: JSON.stringify({ remitted_centavos: cash.balance_centavos }),
      });
      showNotice("Remittance submitted for operations reconciliation.");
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
              <span className="text-forest">Collected</span>
            </div>
          ))
        )}
        <div className="mt-[15px] flex items-center justify-between gap-[15px] rounded-[10px] bg-warm p-[15px] max-mobile:flex-col max-mobile:items-start">
          <div>
            <strong>End-of-shift remittance</strong>
            <p className="mb-0 mt-1 text-[8px] text-muted">
              Submit your current held cash ({peso(balancePhp)}) for operations reconciliation.
            </p>
          </div>
          <button
            className={buttonClass({ size: "xs", className: "px-[11px] text-[8px]" })}
            disabled={submitting || !cash || cash.balance_centavos <= 0}
            onClick={() => void handleSubmitRemittance()}
          >
            {submitting ? "Submitting…" : "Submit remittance"}
          </button>
        </div>
      </section>
    </>
  );
}
