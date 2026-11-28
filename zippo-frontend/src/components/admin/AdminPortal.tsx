"use client";

import { useEffect, useState } from "react";
import { ORDERS } from "@/mock/orders";
import { ADMIN_TABS } from "@/mock/admin";
import { apiFetch } from "@/lib/api/client";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { AdminOverviewTab } from "@/components/admin/AdminOverviewTab";
import { DispatchBoardTab } from "@/components/admin/DispatchBoardTab";
import { AdminOrdersTab } from "@/components/admin/AdminOrdersTab";
import { AdminVendorsTab } from "@/components/admin/AdminVendorsTab";
import { AdminRidersTab } from "@/components/admin/AdminRidersTab";
import { AdminCustomersTab } from "@/components/admin/AdminCustomersTab";
import { CashBoardTab } from "@/components/admin/CashBoardTab";
import { IntelligenceBoardTab } from "@/components/admin/IntelligenceBoardTab";
import { AdminZonesTab } from "@/components/admin/AdminZonesTab";
import { AdminConfigurationTab } from "@/components/admin/AdminConfigurationTab";
import { AdminNotificationsTab } from "@/components/admin/AdminNotificationsTab";
import { AdminAuditTab } from "@/components/admin/AdminAuditTab";

type AdminOverviewPayload = {
  metrics: {
    total_orders: number;
    on_time_rate: number;
    vendor_exposure_gini: number;
  };
};

export function AdminPortal() {
  const [tab, setTab] = useState("Overview");
  const [liveSummary, setLiveSummary] = useState<string>("Operations · Live API wired");
  const lateOrders = ORDERS.filter((o) => o.status !== "Delivered");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const overview = await apiFetch<AdminOverviewPayload>("/v1/admin/overview");
        if (active) {
          setLiveSummary(
            `Live Ops · ${overview.metrics.total_orders} orders · Gini ${overview.metrics.vendor_exposure_gini}`,
          );
        }
      } catch {
        // Fallback subtitle when unauthenticated or offline
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <PortalShell portal="ZIPPO Ops" nav={ADMIN_TABS} active={tab} onNav={setTab}>
      <div className="mb-7 flex items-start justify-between max-mobile:flex-col">
        <div>
          <span className={eyebrowClass()}>{liveSummary}</span>
          <h1 className="mb-[7px] font-serif text-[34px] font-normal">{tab}</h1>
          <p className="text-[10px] text-muted">Live FastAPI ops console · Asia/Manila</p>
        </div>
        <div className="flex gap-2 max-mobile:hidden">
          <button className={buttonClass({ variant: "secondary", size: "xs", className: "px-3" })}>
            Export view
          </button>
          <button className={buttonClass({ size: "xs", className: "px-3" })}>
            Create ops note
          </button>
        </div>
      </div>
      {tab === "Overview" && <AdminOverviewTab lateOrders={lateOrders} onNavigateTab={setTab} />}
      {tab === "Live dispatch" && <DispatchBoardTab />}
      {tab === "Orders" && <AdminOrdersTab />}
      {tab === "Vendors" && <AdminVendorsTab />}
      {tab === "Riders" && <AdminRidersTab />}
      {tab === "Customers" && <AdminCustomersTab />}
      {tab === "Cash & settlements" && <CashBoardTab />}
      {tab === "Intelligence" && <IntelligenceBoardTab />}
      {tab === "Service zones" && <AdminZonesTab />}
      {tab === "Configuration" && <AdminConfigurationTab />}
      {tab === "Notifications" && <AdminNotificationsTab />}
      {tab === "Audit logs" && <AdminAuditTab />}
    </PortalShell>
  );
}
