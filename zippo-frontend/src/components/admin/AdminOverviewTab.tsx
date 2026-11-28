import type { Order } from "@/types/order";
import type { StatMetric } from "@/types/vendor";
import {
  cardHeadingActionClass,
  cardHeadingClass,
  countBadgeClass,
  dataCardClass,
  eyebrowClass,
  rowActionClass,
} from "@/lib/styles/primitives";
import { MockMap } from "@/components/ui/MockMap";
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
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {OVERVIEW_STATS.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <div className="grid grid-cols-[1.35fr_1fr] gap-[18px] max-tablet:grid-cols-1 max-mobile:grid-cols-1">
        <section className={dataCardClass}>
          <div className={cardHeadingClass}>
            <div>
              <span className={eyebrowClass()}>Mock network</span>
              <h2 className="m-0 text-[23px]">Delivery activity</h2>
            </div>
            <button
              className={cardHeadingActionClass}
              onClick={() => onNavigateTab("Live dispatch")}
            >
              Open dispatch
            </button>
          </div>
          <MockMap
            variant="admin"
            showThirdRoad
            badge="Simulated locations"
            pins={MAP_PINS.map((pin, i) => ({
              label: pin,
              style: { left: `${22 + i * 18}%`, top: `${25 + (i % 2) * 35}%` },
            }))}
          />
        </section>
        <section className={dataCardClass}>
          <div className={cardHeadingClass}>
            <div>
              <span className={eyebrowClass()}>Needs attention</span>
              <h2 className="m-0 text-[23px]">Late-risk queue</h2>
            </div>
            <span className={countBadgeClass}>2</span>
          </div>
          {lateOrders.slice(0, 3).map((order, i) => (
            <div
              className="grid grid-cols-[9px_1fr_auto] items-center gap-2.5 border-b border-line py-3"
              key={order.id}
            >
              <i
                className={`h-[7px] w-[7px] rounded-full ${i === 0 ? "bg-crimson" : "bg-ochre"}`}
              />
              <div className="flex flex-col text-[9px]">
                <strong>
                  {order.id} · {order.status}
                </strong>
                <span className="mt-[3px] text-muted">
                  {order.vendor} · {order.window}
                </span>
              </div>
              <button className={cardHeadingActionClass} onClick={() => onNavigateTab("Orders")}>
                Inspect
              </button>
            </div>
          ))}
        </section>
      </div>
      <section className={`${dataCardClass} mt-[18px] max-mobile:overflow-x-auto`}>
        <div className={`${cardHeadingClass} items-center`}>
          <div>
            <span className={eyebrowClass()}>Order operations</span>
            <h2 className="m-0 text-[23px]">Recent orders</h2>
          </div>
          <button className={rowActionClass} onClick={() => onNavigateTab("Orders")}>
            View all orders
          </button>
        </div>
        <AdminOrderTable />
      </section>
    </>
  );
}
