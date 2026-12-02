"use client";

import type { StatMetric } from "@/types/vendor";
import type { VendorPayoutSummaryDTO } from "@/components/vendor/VendorPortal";
import { peso } from "@/lib/format/currency";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  rowActionClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";

const PAYOUT_COLS = "min-w-[760px] grid-cols-[0.7fr_1.1fr_0.7fr_0.7fr_0.8fr_0.7fr_1fr]";
const ORDER_BREAKDOWN_COLS = "min-w-[680px] grid-cols-[0.9fr_0.8fr_0.8fr_0.8fr_0.8fr_1fr]";

export function VendorPayoutsTab({ summary }: { summary: VendorPayoutSummaryDTO | null }) {
  const eligible = summary ? Math.round(summary.eligible_centavos / 100) : 0;
  const pending = summary ? Math.round(summary.pending_remittance_centavos / 100) : 0;
  const commission = summary ? Math.round(summary.commission_centavos / 100) : 0;
  const ratePct = ((summary?.commission_bps ?? 1200) / 100).toFixed(0);
  const payouts = summary?.payouts ?? [];
  const breakdown = summary?.per_order_breakdown ?? [];

  const stats: StatMetric[] = [
    { label: "Eligible payout", value: peso(eligible), note: "After collected COD" },
    { label: "Pending remittance", value: peso(pending), note: "In-transit / awaiting cash" },
    { label: "Commission", value: peso(commission), note: `${ratePct}% platform rate` },
    { label: "Statements", value: String(payouts.length), note: "Recorded payouts" },
  ];

  const handleExportCsv = () => {
    const header = "id,period,gross_php,commission_php,net_php,status\n";
    const body = payouts
      .map(
        (p) =>
          `${p.id},${p.period_label},${(p.gross_centavos / 100).toFixed(2)},${(p.commission_centavos / 100).toFixed(2)},${(p.net_centavos / 100).toFixed(2)},${p.status}`,
      )
      .join("\n");
    const blob = new Blob([header + body], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "zippo-vendor-payouts.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {stats.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Statements</span>
            <h2 className="m-0 text-[23px]">Payout history</h2>
          </div>
          <button className={rowActionClass} onClick={handleExportCsv}>
            Export CSV
          </button>
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${PAYOUT_COLS}`}>
            <span>Statement</span>
            <span>Period</span>
            <span>Gross</span>
            <span>Commission</span>
            <span>Net payout</span>
            <span>Status</span>
            <span>Transfer ref</span>
          </div>
          {payouts.length === 0 ? (
            <p className="py-6 text-center text-[10px] text-muted">
              No payout statements generated yet.
            </p>
          ) : (
            payouts.map((row) => (
              <div className={`${tableRowClass} ${PAYOUT_COLS}`} key={row.id}>
                <strong>{row.id.slice(0, 8)}</strong>
                <span>{row.period_label}</span>
                <span>{peso(Math.round(row.gross_centavos / 100))}</span>
                <span>{peso(Math.round(row.commission_centavos / 100))}</span>
                <span>{peso(Math.round(row.net_centavos / 100))}</span>
                <StatusPill urgent={row.status !== "paid"}>{row.status}</StatusPill>
                <span className="truncate text-[9px] text-muted">
                  {row.transfer_reference || "Pending ops transfer"}
                </span>
              </div>
            ))
          )}
        </div>
      </section>
      <section className={`${dataCardClass} mt-[18px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>COD reconciliation</span>
            <h2 className="m-0 text-[23px]">Per-order commission breakdown</h2>
          </div>
          <StatusPill>{breakdown.length} order(s)</StatusPill>
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${ORDER_BREAKDOWN_COLS}`}>
            <span>Order</span>
            <span>Order status</span>
            <span>Gross</span>
            <span>Fee ({ratePct}%)</span>
            <span>Vendor net</span>
            <span>Settlement</span>
          </div>
          {breakdown.length === 0 ? (
            <p className="py-6 text-center text-[10px] text-muted">
              No completed or active COD orders yet.
            </p>
          ) : (
            breakdown.map((row) => (
              <div className={`${tableRowClass} ${ORDER_BREAKDOWN_COLS}`} key={row.order_id}>
                <strong>{row.order_code}</strong>
                <span>{row.status.replaceAll("_", " ")}</span>
                <span>{peso(Math.round(row.gross_centavos / 100))}</span>
                <span>{peso(Math.round(row.commission_centavos / 100))}</span>
                <strong>{peso(Math.round(row.net_centavos / 100))}</strong>
                <StatusPill urgent={row.settlement_state === "eligible"}>
                  {row.settlement_state.replaceAll("_", " ")}
                </StatusPill>
              </div>
            ))
          )}
        </div>
      </section>
    </>
  );
}
