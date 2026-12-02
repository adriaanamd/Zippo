import type { StatMetric } from "@/types/vendor";
import type { AdminOverviewPayload } from "@/components/admin/AdminPortal";
import { peso } from "@/lib/format/currency";
import {
  cardHeadingActionClass,
  cardHeadingClass,
  countBadgeClass,
  dataCardClass,
  eyebrowClass,
  rowActionClass,
} from "@/lib/styles/primitives";
import { DeliveryMap, type GeoMapPin } from "@/components/ui/DeliveryMap";
import { StatCard } from "@/components/ui/StatCard";
import { AdminOrderTable } from "@/components/admin/AdminOrderTable";

type AdminOverviewTabProps = {
  overview: AdminOverviewPayload;
  onNavigateTab: (tab: string) => void;
};

export function AdminOverviewTab({ overview, onNavigateTab }: AdminOverviewTabProps) {
  const { metrics, orders, riders, vendors, zones } = overview;
  const activeOrders = orders.filter(
    (o) => !["delivered", "cash_collected", "cash_remitted", "cancelled"].includes(o.status),
  );

  const stats: StatMetric[] = [
    { label: "Total orders", value: String(metrics.total_orders), note: `${metrics.delivered_orders} delivered` },
    {
      label: "Active deliveries",
      value: String(metrics.active_deliveries),
      note: `${activeOrders.filter((o) => o.status === "needs_dispatch").length} need dispatch`,
    },
    {
      label: "On-time rate",
      value: `${(metrics.on_time_rate * 100).toFixed(1)}%`,
      note: `Local GMV ${(metrics.local_vendor_gmv_share * 100).toFixed(0)}%`,
    },
    {
      label: "Cash held",
      value: peso(Math.round(metrics.cash_held_centavos / 100)),
      note: `${metrics.online_riders_count} rider(s) online`,
    },
  ];

  const timeToOrder = metrics.median_time_to_order_seconds;
  const performanceStats: StatMetric[] = [
    {
      label: "Recommendation conversion",
      value: `${(metrics.recommendation_conversion_rate * 100).toFixed(1)}%`,
      note: `${metrics.recommendation_sessions} recommendation session(s)`,
    },
    {
      label: "Top-three click-through",
      value: `${(metrics.top_three_click_through_rate * 100).toFixed(1)}%`,
      note: "Sessions with a click on a top-three pick",
    },
    {
      label: "Median time to order",
      value:
        timeToOrder === null
          ? "—"
          : timeToOrder < 60
            ? `${Math.round(timeToOrder)} sec`
            : `${(timeToOrder / 60).toFixed(1)} min`,
      note: "Form start to first attributed order",
    },
    {
      label: "Budget violations",
      value: String(metrics.budget_violations),
      note: "Recommended products above budget",
    },
    {
      label: "Rider utilization",
      value: `${(metrics.rider_utilization * 100).toFixed(1)}%`,
      note: "Delivery minutes / online shift minutes",
    },
    {
      label: "Vendor-caused cancellation",
      value: `${(metrics.vendor_cancellation_rate * 100).toFixed(1)}%`,
      note: "Vendor cancellations / placed orders",
    },
  ];

  const pins: GeoMapPin[] = [
    ...riders
      .filter((r) => r.online)
      .map((r, idx) => ({
        label: `R${idx + 1}`,
        title: `${r.full_name} (Online)`,
        lat: r.lat,
        lng: r.lng,
        tone: "forest" as const,
      })),
    ...vendors.slice(0, 6).map((v) => ({
      label: "V",
      title: `${v.shop_name} (${v.area})`,
      lat: v.lat,
      lng: v.lng,
      tone: "ochre" as const,
    })),
    ...activeOrders.slice(0, 4).map((o) => ({
      label: "D",
      title: `${o.order_code} → ${o.recipient_address}`,
      lat: o.recipient_lat,
      lng: o.recipient_lng,
      tone: "burgundy" as const,
    })),
  ];

  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {stats.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <section className={`${dataCardClass} mb-[18px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Success metrics · all recorded data</span>
            <h2 className="m-0 text-[23px]">Marketplace performance</h2>
          </div>
        </div>
        <div className="grid grid-cols-3 gap-[13px] max-tablet:grid-cols-2 max-mobile:grid-cols-1">
          {performanceStats.map((stat) => (
            <StatCard key={stat.label} compact {...stat} />
          ))}
        </div>
      </section>
      <div className="grid grid-cols-[1.35fr_1fr] gap-[18px] max-tablet:grid-cols-1 max-mobile:grid-cols-1">
        <section className={dataCardClass}>
          <div className={cardHeadingClass}>
            <div>
              <span className={eyebrowClass()}>Live network</span>
              <h2 className="m-0 text-[23px]">Delivery activity</h2>
            </div>
            <button
              className={cardHeadingActionClass}
              onClick={() => onNavigateTab("Live dispatch")}
            >
              Open dispatch
            </button>
          </div>
          <DeliveryMap
            variant="admin"
            zones={zones.map((z) => ({ name: z.name, polygon: z.polygon }))}
            pins={pins}
            badge={`${metrics.online_riders_count} online rider(s) · ${vendors.length} vendors`}
          />
        </section>
        <section className={dataCardClass}>
          <div className={cardHeadingClass}>
            <div>
              <span className={eyebrowClass()}>Needs attention</span>
              <h2 className="m-0 text-[23px]">Active order queue</h2>
            </div>
            <span className={countBadgeClass}>{activeOrders.length}</span>
          </div>
          {activeOrders.length === 0 ? (
            <p className="py-4 text-[10px] text-muted">No active orders in the queue.</p>
          ) : (
            activeOrders.slice(0, 4).map((order, i) => (
              <div
                className="grid grid-cols-[9px_1fr_auto] items-center gap-2.5 border-b border-line py-3"
                key={order.id}
              >
                <i
                  className={`h-[7px] w-[7px] rounded-full ${
                    order.status === "needs_dispatch" || i === 0 ? "bg-crimson" : "bg-ochre"
                  }`}
                />
                <div className="flex flex-col text-[9px]">
                  <strong>
                    {order.order_code} · {order.status.replaceAll("_", " ")}
                  </strong>
                  <span className="mt-[3px] text-muted">
                    {order.vendor_name || "Vendor"} ·{" "}
                    {new Date(order.window_start).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </span>
                </div>
                <button className={cardHeadingActionClass} onClick={() => onNavigateTab("Orders")}>
                  Inspect
                </button>
              </div>
            ))
          )}
        </section>
      </div>
      <section className={`${dataCardClass} mt-[18px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Fairness guardrail</span>
            <h2 className="m-0 text-[23px]">Vendor recommendation exposure</h2>
          </div>
          <span className="text-[9px] text-muted">
            Gini {metrics.vendor_exposure_gini.toFixed(3)}
          </span>
        </div>
        {metrics.vendor_exposure_distribution.length === 0 ? (
          <p className="py-3 text-[10px] text-muted">No approved vendor impressions recorded yet.</p>
        ) : (
          <div className="grid gap-3">
            {metrics.vendor_exposure_distribution.slice(0, 8).map((vendor) => {
              const maxImpressions = Math.max(
                ...metrics.vendor_exposure_distribution.map((item) => item.impressions),
                1,
              );
              const width = Math.round((vendor.impressions / maxImpressions) * 100);
              return (
                <div className="grid grid-cols-[minmax(100px,0.7fr)_2fr_45px] items-center gap-3 text-[9px]" key={vendor.vendor_name}>
                  <span className="truncate">{vendor.vendor_name}</span>
                  <span className="h-2 overflow-hidden rounded-full bg-warm">
                    <span className="block h-full rounded-full bg-burgundy" style={{ width: `${width}%` }} />
                  </span>
                  <strong className="text-right">{vendor.impressions}</strong>
                </div>
              );
            })}
          </div>
        )}
      </section>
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
        <AdminOrderTable orders={orders.slice(0, 8)} />
      </section>
    </>
  );
}
