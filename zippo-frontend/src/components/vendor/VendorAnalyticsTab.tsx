"use client";

import { useEffect, useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";

type VendorAnalyticsDTO = {
  total_impressions: number;
  recommendation_appearances: number;
  recommendation_clicks: number;
  click_through_rate: number;
  total_orders: number;
  completed_orders: number;
  cancelled_orders: number;
  conversion_rate: number;
  total_gmv_centavos: number;
  reliability_score: number;
  products: Array<{
    id: string;
    name: string;
    category_name: string;
    impressions: number;
    rec_appearances: number;
    rec_clicks: number;
    orders_count: number;
    revenue_centavos: number;
    stock_qty: number;
  }>;
};

const ANALYTICS_COLS = "min-w-[660px] grid-cols-[1.5fr_0.7fr_0.7fr_0.7fr_0.8fr_0.7fr]";

export function VendorAnalyticsTab() {
  const [data, setData] = useState<VendorAnalyticsDTO | null>(null);

  useEffect(() => {
    void apiFetch<VendorAnalyticsDTO>("/v1/vendor/analytics")
      .then(setData)
      .catch(() => {});
  }, []);

  if (!data) {
    return <p className="text-[11px] text-muted">Loading shop analytics…</p>;
  }

  const stats: StatMetric[] = [
    {
      label: "Rec impressions",
      value: String(data.total_impressions),
      note: `${data.recommendation_appearances} curated picks`,
    },
    {
      label: "Pick clicks",
      value: String(data.recommendation_clicks),
      note: `${(data.click_through_rate * 100).toFixed(1)}% CTR`,
    },
    {
      label: "Conversion",
      value: `${(data.conversion_rate * 100).toFixed(1)}%`,
      note: `${data.completed_orders} delivered / ${data.cancelled_orders} cancelled`,
    },
    {
      label: "Catalog GMV",
      value: peso(Math.round(data.total_gmv_centavos / 100)),
      note: `Reliability ${data.reliability_score.toFixed(2)}`,
    },
  ];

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
            <span className={eyebrowClass()}>Catalog performance</span>
            <h2 className="m-0 text-[23px]">Views, recommendations & conversion</h2>
          </div>
          <StatusPill>{data.products.length} products</StatusPill>
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${ANALYTICS_COLS}`}>
            <span>Product</span>
            <span>Views</span>
            <span>Clicks</span>
            <span>Orders</span>
            <span>Revenue</span>
            <span>Stock</span>
          </div>
          {data.products.length === 0 ? (
            <p className="py-6 text-center text-[10px] text-muted">No catalog items yet.</p>
          ) : (
            data.products.map((row) => (
              <div className={`${tableRowClass} ${ANALYTICS_COLS}`} key={row.id}>
                <div className="flex flex-col">
                  <strong>{row.name}</strong>
                  <small className="text-[7px] text-muted">{row.category_name}</small>
                </div>
                <span>{row.impressions}</span>
                <span>{row.rec_clicks}</span>
                <span>{row.orders_count}</span>
                <strong>{peso(Math.round(row.revenue_centavos / 100))}</strong>
                <StatusPill urgent={row.stock_qty === 0}>{row.stock_qty} left</StatusPill>
              </div>
            ))
          )}
        </div>
      </section>
    </>
  );
}
