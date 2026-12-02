"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { StatMetric } from "@/types/vendor";
import { VENDOR_TABS } from "@/lib/constants/zippo";
import {
  ApiClientError,
  apiFetch,
  type ApiUser,
  type BackendOrder,
  type BackendProduct,
} from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { EmptyState } from "@/components/ui/EmptyState";
import { StatCard } from "@/components/ui/StatCard";
import { VendorOrderInbox } from "@/components/vendor/VendorOrderInbox";
import { PayoutSnapshot } from "@/components/vendor/PayoutSnapshot";
import { VendorOrdersTab } from "@/components/vendor/VendorOrdersTab";
import { VendorProductsTab } from "@/components/vendor/VendorProductsTab";
import { VendorStoreTab } from "@/components/vendor/VendorStoreTab";
import { VendorPayoutsTab } from "@/components/vendor/VendorPayoutsTab";
import { VendorAnalyticsTab } from "@/components/vendor/VendorAnalyticsTab";
import { VendorOnboardingTab } from "@/components/vendor/VendorOnboardingTab";
import { VendorSettingsTab } from "@/components/vendor/VendorSettingsTab";
import { VendorShopSetup } from "@/components/vendor/VendorShopSetup";
import { VendorTrackingMap } from "@/components/vendor/VendorTrackingMap";

export type VendorHoursDTO = {
  weekday: number;
  open_time: string;
  close_time: string;
  is_closed: boolean;
};

export type VendorProfileDTO = {
  id: string;
  shop_name: string;
  description: string;
  area: string;
  address_line: string;
  lat: number;
  lng: number;
  hourly_capacity: number;
  is_local: boolean;
  is_open: boolean;
  logo_url: string | null;
  approval_status: string;
  reliability_score: number;
  payout_method: string;
  payout_account_name: string;
  payout_account_number: string;
  payout_cadence: string;
  hours: VendorHoursDTO[];
};

export type VendorDocumentDTO = {
  id: string;
  doc_type: string;
  file_url: string;
  status: string;
};

export type VendorPayoutSummaryDTO = {
  eligible_centavos: number;
  pending_remittance_centavos: number;
  commission_centavos: number;
  commission_bps: number;
  total_orders: number;
  daily_totals_centavos: number[];
  payouts: Array<{
    id: string;
    period_label: string;
    gross_centavos: number;
    commission_centavos: number;
    net_centavos: number;
    status: string;
    transfer_reference?: string;
    paid_at?: string | null;
    created_at: string;
  }>;
  per_order_breakdown?: Array<{
    order_id: string;
    order_code: string;
    status: string;
    gross_centavos: number;
    commission_centavos: number;
    net_centavos: number;
    payout_id: string | null;
    settlement_state: string;
    created_at: string;
  }>;
};

export function VendorPortal() {
  const router = useRouter();
  const [tab, setTab] = useState("Overview");
  const [vendor, setVendor] = useState<VendorProfileDTO | null>(null);
  const [togglingStore, setTogglingStore] = useState(false);
  const [orders, setOrders] = useState<BackendOrder[]>([]);
  const [products, setProducts] = useState<BackendProduct[]>([]);
  const [documents, setDocuments] = useState<VendorDocumentDTO[]>([]);
  const [payoutSummary, setPayoutSummary] = useState<VendorPayoutSummaryDTO | null>(null);
  const [me, setMe] = useState<ApiUser | null>(null);
  const [needsShopSetup, setNeedsShopSetup] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadVendorData = useCallback(async (silent = false) => {
    if (!silent) {
      setLoading(true);
      setError(null);
    }
    try {
      const meRes = await apiFetch<ApiUser>("/v1/me");
      setMe(meRes);
      try {
        const [profileRes, ordersRes, productsRes, docsRes, payoutsRes] = await Promise.all([
          apiFetch<VendorProfileDTO>("/v1/vendor/profile"),
          apiFetch<BackendOrder[]>("/v1/vendor/orders"),
          apiFetch<BackendProduct[]>("/v1/vendor/products"),
          apiFetch<VendorDocumentDTO[]>("/v1/vendor/documents"),
          apiFetch<VendorPayoutSummaryDTO>("/v1/vendor/payouts/summary"),
        ]);
        setVendor(profileRes);
        setOrders(ordersRes);
        setProducts(productsRes);
        setDocuments(docsRes);
        setPayoutSummary(payoutsRes);
        setNeedsShopSetup(false);
      } catch (profileErr) {
        if (
          profileErr instanceof ApiClientError &&
          profileErr.status === 403 &&
          meRes.roles.includes("vendor_owner")
        ) {
          setVendor(null);
          setNeedsShopSetup(true);
        } else {
          throw profileErr;
        }
      }
    } catch (err) {
      if (!silent) {
        setNeedsShopSetup(false);
        setError(
          err instanceof ApiClientError && (err.status === 401 || err.status === 403)
            ? "Sign in with a Vendor account to manage your shop, products, and orders."
            : err instanceof ApiClientError
              ? err.message
              : "Unable to load vendor workspace.",
        );
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadVendorData();
  }, [loadVendorData]);

  useEffect(() => {
    const id = window.setInterval(() => {
      void loadVendorData(true);
    }, 6000);
    return () => window.clearInterval(id);
  }, [loadVendorData]);

  const handleTransitionOrder = async (orderId: string, status: string, reason = "") => {
    await apiFetch(`/v1/vendor/orders/${orderId}`, {
      method: "PATCH",
      body: JSON.stringify({ status, reason }),
    });
    await loadVendorData();
  };

  const handleToggleStore = async () => {
    if (!vendor || togglingStore) return;
    setTogglingStore(true);
    try {
      const updated = await apiFetch<VendorProfileDTO>("/v1/vendor/profile", {
        method: "PATCH",
        body: JSON.stringify({ is_open: !vendor.is_open }),
      });
      setVendor(updated);
    } finally {
      setTogglingStore(false);
    }
  };

  if (loading && !vendor && !needsShopSetup) {
    return (
      <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active={tab} onNav={setTab}>
        <p className="text-[12px] text-muted">Loading vendor workspace…</p>
      </PortalShell>
    );
  }

  if (needsShopSetup && me) {
    return (
      <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active="Onboarding" onNav={setTab}>
        <VendorShopSetup onCreated={loadVendorData} />
      </PortalShell>
    );
  }

  if (error || !vendor) {
    return (
      <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active={tab} onNav={setTab}>
        <EmptyState
          title="Vendor sign-in required"
          copy={error ?? "Sign in with your vendor account to access the Vendor Centre."}
          action="Go to sign in"
          onAction={() => router.push("/login")}
        />
      </PortalShell>
    );
  }

  const awaitingCount = orders.filter((o) => o.status === "awaiting_vendor").length;
  const preparingCount = orders.filter(
    (o) => o.status === "accepted" || o.status === "preparing",
  ).length;
  const readyCount = orders.filter((o) => o.status === "ready").length;
  const activeSalesCentavos = orders
    .filter((o) => o.status !== "cancelled")
    .reduce((sum, o) => sum + o.subtotal_centavos, 0);

  const stats: StatMetric[] = [
    { label: "New orders", value: String(awaitingCount), note: "Needs attention" },
    { label: "Preparing", value: String(preparingCount), note: "In progress" },
    { label: "Ready", value: String(readyCount), note: "For rider pickup" },
    {
      label: "Order volume",
      value: peso(Math.round(activeSalesCentavos / 100)),
      note: `${orders.filter((o) => o.status !== "cancelled").length} active/completed`,
    },
  ];

  return (
    <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active={tab} onNav={setTab}>
      <div className="mb-7 flex items-start justify-between max-mobile:flex-col">
        <div>
          <span className={eyebrowClass()}>
            {vendor.shop_name} · {vendor.approval_status.replaceAll("_", " ")}
          </span>
          <h1 className="mb-[7px] font-serif text-[34px] font-normal">
            {tab === "Overview" ? `Welcome, ${vendor.shop_name}` : tab}
          </h1>
          <p className="text-[10px] text-muted">
            {tab === "Overview"
              ? `Hourly capacity: ${vendor.hourly_capacity} orders/hour · ${vendor.area}`
              : `Manage your ${tab.toLowerCase()} and keep buyers updated.`}
          </p>
        </div>
        <button
          className={`flex items-center gap-[7px] rounded-full border px-3.5 py-2.5 text-[10px] font-bold max-mobile:mt-2.5 ${
            vendor.is_open
              ? "border-[#c7dfd0] bg-[#eff8f2] text-forest"
              : "border-[#ddd] bg-[#f2f2f2] text-[#6d6d6d]"
          }`}
          disabled={togglingStore}
          onClick={() => void handleToggleStore()}
        >
          <i className={`h-2 w-2 rounded-full ${vendor.is_open ? "bg-forest" : "bg-[#888]"}`} />{" "}
          {vendor.is_open ? "Store open" : "Store paused"}
        </button>
      </div>
      {tab === "Overview" && (
        <>
          <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
            {stats.map((stat) => (
              <StatCard key={stat.label} {...stat} />
            ))}
          </div>
          <div className="grid grid-cols-[1.5fr_1fr] gap-[18px] max-tablet:grid-cols-1 max-mobile:grid-cols-1">
            <VendorOrderInbox orders={orders} onTransition={handleTransitionOrder} />
            <PayoutSnapshot summary={payoutSummary} />
          </div>
          <VendorTrackingMap vendor={vendor} orders={orders} />
        </>
      )}
      {tab === "Orders" && (
        <VendorOrdersTab
          vendor={vendor}
          orders={orders}
          onTransition={handleTransitionOrder}
          onRefresh={loadVendorData}
        />
      )}
      {tab === "Products" && (
        <VendorProductsTab products={products} onRefresh={loadVendorData} />
      )}
      {tab === "Store" && (
        <VendorStoreTab
          vendor={vendor}
          documents={documents}
          storeOpen={vendor.is_open}
          onToggleStore={() => void handleToggleStore()}
          onSaved={loadVendorData}
        />
      )}
      {tab === "Payouts" && <VendorPayoutsTab summary={payoutSummary} />}
      {tab === "Analytics" && <VendorAnalyticsTab />}
      {tab === "Onboarding" && (
        <VendorOnboardingTab
          vendor={vendor}
          documents={documents}
          productCount={products.length}
          onRefresh={loadVendorData}
        />
      )}
      {tab === "Settings" && <VendorSettingsTab me={me} />}
    </PortalShell>
  );
}
