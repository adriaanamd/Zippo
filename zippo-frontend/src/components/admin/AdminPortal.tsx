"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { ADMIN_TABS } from "@/mock/admin";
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

export function AdminPortal() {
  const [tab, setTab] = useState("Overview");
  const lateOrders = ORDERS.filter((o) => o.status !== "Delivered");

  return (
    <PortalShell portal="ZIPPO Ops" nav={ADMIN_TABS} active={tab} onNav={setTab}>
      <div className="mb-7 flex items-start justify-between max-mobile:flex-col">
        <div>
          <span className={eyebrowClass()}>Operations demo · Mock data</span>
          <h1 className="mb-[7px] font-serif text-[34px] font-normal">{tab}</h1>
          <p className="text-[10px] text-muted">Wednesday, Dec 3 · 1:42 PM Asia/Manila</p>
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
