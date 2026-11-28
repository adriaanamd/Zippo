"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { ADMIN_TABS } from "@/mock/admin";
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
      <div className="admin-head">
        <div>
          <span className="eyebrow">Operations demo · Mock data</span>
          <h1>{tab}</h1>
          <p>Wednesday, Dec 3 · 1:42 PM Asia/Manila</p>
        </div>
        <div className="admin-actions">
          <button className="button secondary">Export view</button>
          <button className="button">Create ops note</button>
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
