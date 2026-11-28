import type { StatMetric } from "@/types/vendor";
import { VENDOR_STATEMENTS } from "@/mock/vendor";
import { StatCard } from "@/components/ui/StatCard";

const PAYOUT_STATS: StatMetric[] = [
  { label: "Eligible payout", value: "₱18,650", note: "After remitted COD" },
  { label: "Pending remittance", value: "₱4,280", note: "3 rider collections" },
  { label: "Commission", value: "₱2,144", note: "12% demo rate" },
  { label: "Next statement", value: "Dec 5", note: "Twice-weekly schedule" },
];

export function VendorPayoutsTab() {
  return (
    <>
      <div className="stat-grid">
        {PAYOUT_STATS.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Statements</span>
            <h2>Payout history</h2>
          </div>
          <button className="row-action">Export CSV</button>
        </div>
        <div className="responsive-table">
          <div className="table-head payout-cols">
            <span>Statement</span>
            <span>Period</span>
            <span>Orders</span>
            <span>Deductions</span>
            <span>Net payout</span>
            <span>Status</span>
          </div>
          {VENDOR_STATEMENTS.map((row) => (
            <div className="table-row payout-cols" key={row.id}>
              <strong>{row.id}</strong>
              <span>{row.period}</span>
              <span>{row.orders}</span>
              <span>{row.deductions}</span>
              <span>{row.netPayout}</span>
              <span>{row.status}</span>
            </div>
          ))}
        </div>
        <p className="table-disclaimer">
          Outbound transfer statuses are simulated. No money movement occurs in this frontend.
        </p>
      </section>
    </>
  );
}
