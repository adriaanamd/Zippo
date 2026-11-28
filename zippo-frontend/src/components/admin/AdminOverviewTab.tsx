import type { Order } from "@/types/order";
import type { StatMetric } from "@/types/vendor";
import { StatCard } from "@/components/ui/StatCard";
import { AdminOrderTable } from "@/components/admin/AdminOrderTable";

const OVERVIEW_STATS: StatMetric[] = [
  { label: "Orders today", value: "42", note: "+12% vs last Wed" },
  { label: "Active deliveries", value: "8", note: "2 at late risk" },
  { label: "On-time rate", value: "94.6%", note: "Above pilot target" },
  { label: "Cash held", value: "₱18,240", note: "Across 7 riders" },
];

const MAP_PINS = ["R1", "R2", "V", "D"] as const;

type AdminOverviewTabProps = {
  lateOrders: Order[];
  onNavigateTab: (tab: string) => void;
};

export function AdminOverviewTab({ lateOrders, onNavigateTab }: AdminOverviewTabProps) {
  return (
    <>
      <div className="stat-grid admin">
        {OVERVIEW_STATS.map((stat) => (
          <StatCard key={stat.label} {...stat} />
        ))}
      </div>
      <div className="portal-grid admin-grid">
        <section className="data-card">
          <div className="card-heading">
            <div>
              <span className="eyebrow">Mock network</span>
              <h2>Delivery activity</h2>
            </div>
            <button onClick={() => onNavigateTab("Live dispatch")}>Open dispatch</button>
          </div>
          <div className="map-mock admin-map">
            <div className="road one" />
            <div className="road two" />
            <div className="road three" />
            {MAP_PINS.map((pin, i) => (
              <span
                style={{ left: `${22 + i * 18}%`, top: `${25 + (i % 2) * 35}%` }}
                className="map-pin"
                key={pin}
              >
                {pin}
              </span>
            ))}
            <div className="map-badge">Simulated locations</div>
          </div>
        </section>
        <section className="data-card">
          <div className="card-heading">
            <div>
              <span className="eyebrow">Needs attention</span>
              <h2>Late-risk queue</h2>
            </div>
            <span className="count-badge">2</span>
          </div>
          {lateOrders.slice(0, 3).map((order, i) => (
            <div className="alert-row" key={order.id}>
              <i className={i === 0 ? "critical" : ""} />
              <div>
                <strong>
                  {order.id} · {order.status}
                </strong>
                <span>
                  {order.vendor} · {order.window}
                </span>
              </div>
              <button onClick={() => onNavigateTab("Orders")}>Inspect</button>
            </div>
          ))}
        </section>
      </div>
      <section className="data-card orders-table">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Order operations</span>
            <h2>Recent orders</h2>
          </div>
          <button className="row-action" onClick={() => onNavigateTab("Orders")}>
            View all orders
          </button>
        </div>
        <AdminOrderTable />
      </section>
    </>
  );
}
