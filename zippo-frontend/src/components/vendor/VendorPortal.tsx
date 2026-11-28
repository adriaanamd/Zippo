"use client";

import { useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { VENDOR_TABS } from "@/mock/vendor";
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

  const stats: StatMetric[] = [
    { label: "New orders", value: accepted ? "2" : "3", note: "Needs attention" },
    { label: "Preparing", value: accepted ? "5" : "4", note: "In progress" },
    { label: "Ready", value: "2", note: "For rider pickup" },
    { label: "Today’s sales", value: "₱8,420", note: "12 accepted" },
  ];

  return (
    <PortalShell portal="Vendor Centre" nav={VENDOR_TABS} active={tab} onNav={setTab}>
      <div className="portal-heading">
        <div>
          <span className="eyebrow">Mila’s Bakehouse · Verified sample shop</span>
          <h1>{tab === "Overview" ? "Good afternoon, Mila" : tab}</h1>
          <p>
            {tab === "Overview"
              ? "Your store is accepting up to 4 more orders this hour."
              : `Manage your ${tab.toLowerCase()} and keep buyers updated.`}
          </p>
        </div>
        <button
          className={`store-toggle ${!storeOpen ? "closed" : ""}`}
          onClick={() => setStoreOpen(!storeOpen)}
        >
          <i /> {storeOpen ? "Store open" : "Store paused"}
        </button>
      </div>
      {tab === "Overview" && (
        <>
          <div className="stat-grid">
            {stats.map((stat) => (
              <StatCard key={stat.label} {...stat} />
            ))}
          </div>
          <div className="portal-grid">
            <VendorOrderInbox accepted={accepted} onAccept={() => setAccepted(true)} />
            <PayoutSnapshot />
          </div>
        </>
      )}
      {tab === "Orders" && (
        <VendorOrdersTab accepted={accepted} onAccept={() => setAccepted(true)} />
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
