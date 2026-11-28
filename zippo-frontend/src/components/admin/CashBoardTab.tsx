import type { StatMetric } from "@/types/vendor";
import { ADMIN_LEDGER_ENTRIES } from "@/mock/admin";
import { StatCard } from "@/components/ui/StatCard";

const CASH_STATS: StatMetric[] = [
  { label: "Collected today", value: "₱31,480", note: "28 collections" },
  { label: "Held by riders", value: "₱18,240", note: "7 active balances" },
  { label: "Remitted", value: "₱13,240", note: "4 reconciled batches" },
  { label: "Variance", value: "₱0", note: "Ledger balanced" },
];

export function CashBoardTab() {
  return (
    <>
      <div className="stat-grid admin">
        {CASH_STATS.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <section className="data-card orders-table">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Read-only display</span>
            <h2>Double-entry ledger</h2>
          </div>
          <span className="status-pill">Demo only</span>
        </div>
        <div className="table-head">
          <span>Entry</span>
          <span>Account</span>
          <span>Reference</span>
          <span>Debit</span>
          <span>Credit</span>
          <span>Status</span>
        </div>
        {ADMIN_LEDGER_ENTRIES.map((entry) => (
          <div className="table-row six" key={entry.id}>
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
