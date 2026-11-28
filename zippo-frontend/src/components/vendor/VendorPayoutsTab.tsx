import type { StatMetric } from "@/types/vendor";
import { VENDOR_STATEMENTS } from "@/mock/vendor";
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

const PAYOUT_STATS: StatMetric[] = [
  { label: "Eligible payout", value: "₱18,650", note: "After remitted COD" },
  { label: "Pending remittance", value: "₱4,280", note: "3 rider collections" },
  { label: "Commission", value: "₱2,144", note: "12% demo rate" },
  { label: "Next statement", value: "Dec 5", note: "Twice-weekly schedule" },
];

const PAYOUT_COLS = "min-w-[690px] grid-cols-[0.8fr_1.2fr_0.6fr_0.8fr_0.9fr_0.8fr]";

export function VendorPayoutsTab() {
  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {PAYOUT_STATS.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Statements</span>
            <h2 className="m-0 text-[23px]">Payout history</h2>
          </div>
          <button className={rowActionClass}>Export CSV</button>
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${PAYOUT_COLS}`}>
            <span>Statement</span>
            <span>Period</span>
            <span>Orders</span>
            <span>Deductions</span>
            <span>Net payout</span>
            <span>Status</span>
          </div>
          {VENDOR_STATEMENTS.map((row) => (
            <div className={`${tableRowClass} ${PAYOUT_COLS}`} key={row.id}>
              <strong>{row.id}</strong>
              <span>{row.period}</span>
              <span>{row.orders}</span>
              <span>{row.deductions}</span>
              <span>{row.netPayout}</span>
              <span>{row.status}</span>
            </div>
          ))}
        </div>
        <p className="mt-4 text-[8px] text-muted">
          Outbound transfer statuses are simulated. No money movement occurs in this frontend.
        </p>
      </section>
    </>
  );
}
