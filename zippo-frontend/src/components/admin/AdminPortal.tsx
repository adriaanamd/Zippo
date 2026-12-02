"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ADMIN_TABS } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { EmptyState } from "@/components/ui/EmptyState";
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

export type AdminOrderDTO = {
  id: string;
  order_code: string;
  status: string;
  payer_mode: string;
  total_centavos: number;
  recipient_name: string;
  recipient_address: string;
  recipient_lat: number;
  recipient_lng: number;
  buyer_name: string;
  vendor_name: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  product_name: string;
  assigned_rider_id: string | null;
  window_start: string;
  window_end: string;
  late_risk: boolean;
  events: Array<{
    from_status: string | null;
    to_status: string;
    reason: string;
    created_at: string;
  }>;
};

export type AdminDocumentDTO = {
  id: string;
  doc_type: string;
  file_url: string;
  status: string;
};

export type AdminVendorDTO = {
  id: string;
  shop_name: string;
  category: string;
  area: string;
  address_line: string;
  lat: number;
  lng: number;
  product_count: number;
  approval_status: string;
  documents: AdminDocumentDTO[];
};

export type AdminRiderDTO = {
  id: string;
  full_name: string;
  vehicle_type: string;
  verification_status: string;
  online: boolean;
  active_jobs: number;
  cash_held_centavos: number;
  lat: number;
  lng: number;
  documents: AdminDocumentDTO[];
};

export type AdminZoneDTO = {
  id: string;
  name: string;
  base_fee_centavos: number;
  polygon: Array<[number, number]>;
  is_active: boolean;
};

export type AdminConfigVersionDTO = {
  version_tag: string;
  payload: Record<string, unknown>;
  actor_name: string;
  created_at: string;
};

export type AdminAuditLogDTO = {
  id: string;
  actor_name: string;
  action: string;
  target_type: string;
  target_id: string;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  created_at: string;
};

export type AdminOverviewPayload = {
  metrics: {
    total_orders: number;
    delivered_orders: number;
    on_time_rate: number;
    local_vendor_gmv_share: number;
    vendor_exposure_gini: number;
    recommendation_sessions: number;
    recommendation_conversion_rate: number;
    top_three_click_through_rate: number;
    median_time_to_order_seconds: number | null;
    budget_violations: number;
    rider_utilization: number;
    vendor_cancellation_rate: number;
    active_deliveries: number;
    cash_held_centavos: number;
    online_riders_count: number;
    vendor_exposure_distribution: Array<{
      vendor_name: string;
      impressions: number;
    }>;
  };
  orders: AdminOrderDTO[];
  vendors: AdminVendorDTO[];
  riders: AdminRiderDTO[];
  zones: AdminZoneDTO[];
  config_versions: AdminConfigVersionDTO[];
  audit_logs: AdminAuditLogDTO[];
};

export function AdminPortal() {
  const router = useRouter();
  const [tab, setTab] = useState("Overview");
  const [overview, setOverview] = useState<AdminOverviewPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<AdminOverviewPayload>("/v1/admin/overview");
      setOverview(data);
    } catch (err) {
      setError(
        err instanceof ApiClientError && (err.status === 401 || err.status === 403)
          ? "Sign in with an Operations Admin account to access the control console."
          : err instanceof ApiClientError
            ? err.message
            : "Unable to load operations overview.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    if (tab !== "Live dispatch") return;
    const intervalId = window.setInterval(() => void loadOverview(), 15_000);
    return () => window.clearInterval(intervalId);
  }, [loadOverview, tab]);

  const handleExportJson = () => {
    if (!overview) return;
    const blob = new Blob([JSON.stringify(overview, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "zippo-ops-overview.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading && !overview) {
    return (
      <PortalShell portal="ZIPPO Ops" nav={ADMIN_TABS} active={tab} onNav={setTab}>
        <p className="text-[12px] text-muted">Loading operations console…</p>
      </PortalShell>
    );
  }

  if (error || !overview) {
    return (
      <PortalShell portal="ZIPPO Ops" nav={ADMIN_TABS} active={tab} onNav={setTab}>
        <EmptyState
          title="Operations sign-in required"
          copy={error ?? "Sign in with an Operations account to inspect orders, dispatch, and cash."}
          action="Go to sign in"
          onAction={() => router.push("/login")}
        />
      </PortalShell>
    );
  }

  return (
    <PortalShell portal="ZIPPO Ops" nav={ADMIN_TABS} active={tab} onNav={setTab}>
      <div className="mb-7 flex items-start justify-between max-mobile:flex-col">
        <div>
          <span className={eyebrowClass()}>
            Live Ops · {overview.metrics.total_orders} orders · Gini{" "}
            {overview.metrics.vendor_exposure_gini}
          </span>
          <h1 className="mb-[7px] font-serif text-[34px] font-normal">{tab}</h1>
          <p className="text-[10px] text-muted">PostgreSQL-backed operations console · Asia/Manila</p>
        </div>
        <div className="flex gap-2 max-mobile:hidden">
          <button
            className={buttonClass({ variant: "secondary", size: "xs", className: "px-3" })}
            onClick={handleExportJson}
          >
            Export view
          </button>
          <button
            className={buttonClass({ size: "xs", className: "px-3" })}
            onClick={() => void loadOverview()}
          >
            Refresh data
          </button>
        </div>
      </div>
      {tab === "Overview" && <AdminOverviewTab overview={overview} onNavigateTab={setTab} />}
      {tab === "Live dispatch" && (
        <DispatchBoardTab overview={overview} onRefresh={loadOverview} />
      )}
      {tab === "Orders" && <AdminOrdersTab orders={overview.orders} onRefresh={loadOverview} />}
      {tab === "Vendors" && (
        <AdminVendorsTab vendors={overview.vendors} onRefresh={loadOverview} />
      )}
      {tab === "Riders" && <AdminRidersTab riders={overview.riders} onRefresh={loadOverview} />}
      {tab === "Customers" && <AdminCustomersTab />}
      {tab === "Cash & settlements" && <CashBoardTab />}
      {tab === "Intelligence" && <IntelligenceBoardTab />}
      {tab === "Service zones" && (
        <AdminZonesTab zones={overview.zones} onRefresh={loadOverview} />
      )}
      {tab === "Configuration" && (
        <AdminConfigurationTab versions={overview.config_versions} onRefresh={loadOverview} />
      )}
      {tab === "Notifications" && <AdminNotificationsTab />}
      {tab === "Audit logs" && <AdminAuditTab />}
    </PortalShell>
  );
}
