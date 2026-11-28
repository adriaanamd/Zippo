"use client";

import { useEffect, useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { VENDOR_TABS } from "@/mock/vendor";
import { apiFetch, type BackendOrder } from "@/lib/api/client";
import { eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { StatCard } from "@/components/ui/StatCard";
import { VendorOrderInbox } from "@/components/vendor/VendorOrderInbox";
import { PayoutSnapshot } from "@/components/vendor/PayoutSnapshot";
import { VendorOrdersTab } from "@/components/vendor/VendorOrdersTab";
import { VendorProductsTab } from "@/components/vendor/VendorProductsTab";
import { VendorStoreTab } from "@/components/vendor/VendorStoreTab";
import { VendorPayoutsTab } from "@/components/vendor/VendorPayoutsTab";
import { VendorOnboardingTab } from "@/components/vendor/VendorOnboardingTab";
import { VendorSettingsTab } from "@/components/vendor/VendorSettingsTab";

export function VendorPortal() {
  const [tab, setTab] = useState("Overview");
  const [accepted, setAccepted] = useState(false);
  const [storeOpen, setStoreOpen] = useState(true);
  const [productAdded, setProductAdded] = useState(false);
  const [shopName, setShopName] = useState("Mila’s Bakehouse");
  const [liveOrders, setLiveOrders] = useState<BackendOrder[]>([]);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [profile, orders] = await Promise.all([
          apiFetch<{ shop_name: string }>("/v1/vendor/profile"),
          apiFetch<BackendOrder[]>("/v1/vendor/orders"),
        ]);
        if (active) {
          setShopName(profile.shop_name);
          setLiveOrders(orders);
        }
      } catch {
        // Fallback to sample vendor portal state when unauthenticated or offline
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const handleAcceptFirst = async () => {
    setAccepted(true);
    const awaiting = liveOrders.find((o) => o.status === "awaiting_vendor");
    if (!awaiting) return;
    try {
      await apiFetch(`/v1/vendor/orders/${awaiting.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "accepted", reason: "Accepted in vendor portal" }),
      });
    } catch {
      // ignore offline error
    }
  };

  const newCount = liveOrders.length
    ? String(liveOrders.filter((o) => o.status === "awaiting_vendor").length)
    : accepted
      ? "2"
      : "3";

  const stats: StatMetric[] = [
    { label: "New orders", value: newCount, note: "Needs attention" },
    { label: "Preparing", value: accepted ? "5" : "4", note: "In progress" },
    { label: "Ready", value: "2", note: "For rider pickup" },
    { label: "Today’s sales", value: "₱8,420", note: "12 accepted" },
  ];

  return (
    <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active={tab} onNav={setTab}>
      <div className="mb-7 flex items-start justify-between max-mobile:flex-col">
        <div>
          <span className={eyebrowClass()}>{shopName} · Verified shop</span>
          <h1 className="mb-[7px] font-serif text-[34px] font-normal">
            {tab === "Overview" ? `Good afternoon, ${shopName.split(" ")[0]}` : tab}
          </h1>
          <p className="text-[10px] text-muted">
            {tab === "Overview"
              ? "Your store is accepting up to 4 more orders this hour."
              : `Manage your ${tab.toLowerCase()} and keep buyers updated.`}
          </p>
        </div>
        <button
          className={`flex items-center gap-[7px] rounded-full border px-3.5 py-2.5 text-[10px] font-bold max-mobile:mt-2.5 ${
            storeOpen
              ? "border-[#c7dfd0] bg-[#eff8f2] text-forest"
              : "border-[#ddd] bg-[#f2f2f2] text-[#6d6d6d]"
          }`}
          onClick={() => setStoreOpen(!storeOpen)}
        >
          <i className={`h-2 w-2 rounded-full ${storeOpen ? "bg-forest" : "bg-[#888]"}`} />{" "}
          {storeOpen ? "Store open" : "Store paused"}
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
            <VendorOrderInbox accepted={accepted} onAccept={() => void handleAcceptFirst()} />
            <PayoutSnapshot />
          </div>
        </>
      )}
      {tab === "Orders" && (
        <VendorOrdersTab accepted={accepted} onAccept={() => void handleAcceptFirst()} />
      )}
      {tab === "Products" && (
        <VendorProductsTab added={productAdded} onSaveProduct={() => setProductAdded(true)} />
      )}
      {tab === "Store" && (
        <VendorStoreTab storeOpen={storeOpen} onToggleStore={() => setStoreOpen(!storeOpen)} />
      )}
      {tab === "Payouts" && <VendorPayoutsTab />}
      {tab === "Onboarding" && <VendorOnboardingTab />}
      {tab === "Settings" && <VendorSettingsTab />}
    </PortalShell>
  );
}
