import type { StatMetric } from "@/types/vendor";
import { ADMIN_LEDGER_ENTRIES } from "@/mock/admin";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";

const CASH_STATS: StatMetric[] = [
  { label: "Collected today", value: "₱31,480", note: "28 collections" },
  { label: "Held by riders", value: "₱18,240", note: "7 active balances" },
  { label: "Remitted", value: "₱13,240", note: "4 reconciled batches" },
  { label: "Variance", value: "₱0", note: "Ledger balanced" },
];

const LEDGER_COLS = "grid-cols-[110px_1fr_1.2fr_1fr_1fr_80px] gap-2.5 max-mobile:min-w-[650px]";

export function CashBoardTab() {
  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {CASH_STATS.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <section className={`${dataCardClass} mt-[18px] max-mobile:overflow-x-auto`}>
        <div className={`${cardHeadingClass} items-center`}>
          <div>
            <span className={eyebrowClass()}>Read-only display</span>
            <h2 className="m-0 text-[23px]">Double-entry ledger</h2>
          </div>
          <StatusPill>Demo only</StatusPill>
        </div>
        <div className={`${tableHeadClass} ${LEDGER_COLS}`}>
          <span>Entry</span>
          <span>Account</span>
          <span>Reference</span>
          <span>Debit</span>
          <span>Credit</span>
          <span>Status</span>
        </div>
        {ADMIN_LEDGER_ENTRIES.map((entry) => (
          <div className={`${tableRowClass} ${LEDGER_COLS}`} key={entry.id}>
            <strong>{entry.id}</strong>
            <span>{entry.account}</span>
            <span>{entry.reference}</span>
            <span>{entry.debit}</span>
            <span>{entry.credit}</span>
            <span>{entry.status}</span>
          </div>
        ))}
      </section>
    </>
  );
}
