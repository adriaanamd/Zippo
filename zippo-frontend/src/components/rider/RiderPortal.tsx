"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { RIDER_TABS } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { flushRiderOfflineQueue, readOfflineQueue } from "@/lib/storage/riderOfflineQueue";
import { useAuth } from "@/providers/AuthProvider";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { EmptyState } from "@/components/ui/EmptyState";
import { RiderHomeTab } from "@/components/rider/RiderHomeTab";
import { RiderJobsTab } from "@/components/rider/RiderJobsTab";
import { RiderCashTab } from "@/components/rider/RiderCashTab";
import { RiderHistoryTab } from "@/components/rider/RiderHistoryTab";
import { RiderProfileTab } from "@/components/rider/RiderProfileTab";

export type RiderOrderSummaryFields = {
  order_code: string;
  order_status: string;
  product_name?: string;
  quantity?: number;
  is_food?: boolean;
  is_surprise?: boolean;
  hide_sender_name?: boolean;
  delivery_notes?: string;
  buyer_phone?: string | null;
  vendor_phone?: string | null;
  vendor_name: string;
  vendor_area: string;
  vendor_address: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  recipient_name: string;
  recipient_address: string;
  recipient_lat: number | null;
  recipient_lng: number | null;
  prepay_address?: string;
  prepay_lat?: number | null;
  prepay_lng?: number | null;
  prepay_collected?: boolean;
  window_start: string | null;
  window_end: string | null;
  delivery_fee_centavos: number;
  total_centavos: number;
  collectible_centavos?: number;
  fee_waived_estimate?: boolean;
  is_late_risk?: boolean;
  payer_mode: string;
};

export type RiderOfferDTO = RiderOrderSummaryFields & {
  id: string;
  order_id: string;
  status: string;
  expires_at: string;
};

export type RiderAssignmentDTO = RiderOrderSummaryFields & {
  id: string;
  order_id: string;
  status: string;
};

export type RiderAvailableOrderDTO = RiderOrderSummaryFields & {
  order_id: string;
};

export type RiderCompletedJobDTO = {
  id: string;
  order_id: string;
  completed_at: string | null;
  order_code: string;
  vendor_name: string;
  recipient_address: string;
  delivery_fee_centavos: number;
};

export type RiderDashboardPayload = {
  rider_id: string;
  full_name: string;
  verification_status: string;
  online: boolean;
  current_location: {
    lat: number;
    lng: number;
    recorded_at: string;
  } | null;
  jobs_today: number;
  earnings_today_centavos: number;
  cash_held_centavos: number;
  carry_cap_centavos: number;
  carry_cap_blocked?: boolean;
  pending_offers: RiderOfferDTO[];
  active_assignments: RiderAssignmentDTO[];
  available_orders: RiderAvailableOrderDTO[];
  completed_jobs: RiderCompletedJobDTO[];
};

export function RiderPortal() {
  const router = useRouter();
  const { user } = useAuth();
  const { showNotice } = useNotice();
  const [tab, setTab] = useState("Home");
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null);
  const [dashboard, setDashboard] = useState<RiderDashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const [onboardName, setOnboardName] = useState(user?.full_name ?? "");
  const [onboardVehicle, setOnboardVehicle] = useState("motorcycle");
  const [onboardCapacity, setOnboardCapacity] = useState(4);
  const [onboardSaving, setOnboardSaving] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [queuedCount, setQueuedCount] = useState(0);

  const loadDashboard = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true);
        setError(null);
      }
      try {
        const data = await apiFetch<RiderDashboardPayload>("/v1/rider/dashboard");
        setDashboard(data);
        setNeedsOnboarding(false);
      } catch (err) {
        if (!silent) {
          if (
            err instanceof ApiClientError &&
            err.status === 403 &&
            err.message.toLowerCase().includes("no rider profile")
          ) {
            setNeedsOnboarding(true);
            setOnboardName((prev) => prev || user?.full_name || "");
          } else {
            setError(
              err instanceof ApiClientError && (err.status === 401 || err.status === 403)
                ? "Sign in with a Rider account to manage shifts, offers, and COD cash."
                : err instanceof ApiClientError
                  ? err.message
                  : "Unable to load rider dashboard.",
            );
          }
        }
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [user?.full_name],
  );

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if ("serviceWorker" in navigator) {
      void navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    setIsOffline(!navigator.onLine);
    setQueuedCount(readOfflineQueue().length);

    const handleOnline = () => {
      setIsOffline(false);
      void flushRiderOfflineQueue().then((flushed) => {
        setQueuedCount(readOfflineQueue().length);
        if (flushed > 0) {
          showNotice(`Synced ${flushed} offline update(s).`);
          void loadDashboard(true);
        }
      });
    };
    const handleOffline = () => setIsOffline(true);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, [loadDashboard, showNotice]);

  useEffect(() => {
    const id = window.setInterval(() => {
      setQueuedCount(readOfflineQueue().length);
      if (typeof navigator !== "undefined" && !navigator.onLine) return;
      void loadDashboard(true);
    }, 6000);
    return () => window.clearInterval(id);
  }, [loadDashboard]);

  const toggleShift = async () => {
    if (!dashboard) return;
    const action = dashboard.online ? "end" : "start";
    try {
      await apiFetch("/v1/rider/shift", {
        method: "POST",
        body: JSON.stringify({ action }),
      });
      await loadDashboard();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to update shift.");
    }
  };

  const handleCreateRiderProfile = async () => {
    if (!onboardName.trim()) {
      showNotice("Enter your full name.");
      return;
    }
    setOnboardSaving(true);
    try {
      await apiFetch("/v1/rider/profile", {
        method: "POST",
        body: JSON.stringify({
          full_name: onboardName.trim(),
          vehicle_type: onboardVehicle,
          capacity_units: onboardCapacity,
        }),
      });
      showNotice("Rider profile created! Upload your documents in Profile for verification.");
      setTab("Profile");
      await loadDashboard();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to register rider profile.");
    } finally {
      setOnboardSaving(false);
    }
  };

  if (loading && !dashboard && !needsOnboarding) {
    return (
      <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
        <div className="mx-auto max-w-[700px]">
          <p className="text-[12px] text-muted">Loading rider workspace…</p>
        </div>
      </PortalShell>
    );
  }

  if (needsOnboarding) {
    return (
      <PortalShell portal="Rider" nav={RIDER_TABS} mobile active="Profile" onNav={setTab}>
        <div className="mx-auto max-w-[700px]">
          <section className={dataCardClass}>
            <span className={eyebrowClass()}>Rider onboarding</span>
            <h1 className="mb-2 font-serif text-[32px] font-normal">Complete your rider profile</h1>
            <p className="mb-4 text-[11px] text-muted">
              Register your vehicle details first, then upload your license, ID, and OR/CR for ops
              approval.
            </p>
            <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
              <label className={fieldLabelClass}>
                Full name
                <input
                  className={fieldInputClass}
                  value={onboardName}
                  onChange={(e) => setOnboardName(e.target.value)}
                  placeholder="Kuya Bong"
                />
              </label>
              <label className={fieldLabelClass}>
                Vehicle type
                <select
                  className={fieldInputClass}
                  value={onboardVehicle}
                  onChange={(e) => setOnboardVehicle(e.target.value)}
                >
                  <option value="motorcycle">Motorcycle</option>
                  <option value="ebike">E-bike</option>
                  <option value="bicycle">Bicycle</option>
                  <option value="car">Sedan / MPV</option>
                </select>
              </label>
              <label className={fieldLabelClass}>
                Parcel capacity units
                <input
                  className={fieldInputClass}
                  type="number"
                  min={1}
                  max={20}
                  value={onboardCapacity}
                  onChange={(e) => setOnboardCapacity(Number(e.target.value))}
                />
              </label>
            </div>
            <button
              className={buttonClass({ className: "mt-5" })}
              disabled={onboardSaving}
              onClick={() => void handleCreateRiderProfile()}
            >
              {onboardSaving ? "Creating profile…" : "Create rider profile"}
            </button>
          </section>
        </div>
      </PortalShell>
    );
  }

  if (error || !dashboard) {
    return (
      <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
        <div className="mx-auto max-w-[700px]">
          <EmptyState
            title="Rider sign-in required"
            copy={error ?? "Sign in with your rider account to view deliveries."}
            action="Go to sign in"
            onAction={() => router.push("/login")}
          />
        </div>
      </PortalShell>
    );
  }

  return (
    <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
      <div className="mx-auto max-w-[700px]">
        {(isOffline || queuedCount > 0) && (
          <div className="mb-4 rounded-[10px] border border-[#eed8af] bg-[#fff9ee] px-3.5 py-2.5 text-[10px] text-[#754a04]">
            {isOffline
              ? "Offline mode — location pings will queue locally and sync automatically once connected."
              : `${queuedCount} queued offline update(s) waiting to sync…`}
          </div>
        )}
        <div className="flex justify-between max-mobile:flex-col">
          <div>
            <span className={eyebrowClass()}>
              {dashboard.full_name} · {dashboard.verification_status.replaceAll("_", " ")}
            </span>
            <h1 className="mb-[5px] font-serif text-[35px] font-normal">
              {tab === "Home" ? `Ready, ${dashboard.full_name.split(" ")[0]}?` : tab}
            </h1>
            <p className="text-[10px] text-muted">
              {tab === "Home"
                ? dashboard.online
                  ? "You’re online and eligible for Olongapo dispatch offers."
                  : "Go online when you are ready for offers."
                : `Your ${tab.toLowerCase()} information and activity.`}
            </p>
          </div>
          {tab === "Home" && (
            <button
              className={`flex items-center gap-[7px] self-start rounded-full border px-3.5 py-2.5 text-[10px] font-bold max-mobile:mt-2.5 ${
                dashboard.online
                  ? "border-[#c7dfd0] bg-[#eff8f2] text-forest"
                  : "border-[#ddd] bg-[#f2f2f2] text-muted"
              }`}
              disabled={!dashboard.online && dashboard.verification_status !== "verified"}
              onClick={() => void toggleShift()}
            >
              <i
                className={`h-2 w-2 rounded-full ${dashboard.online ? "bg-forest" : "bg-[#999]"}`}
              />
              {dashboard.online ? "Online" : "Offline"}
            </button>
          )}
        </div>
        {tab === "Home" && (
          <RiderHomeTab
            dashboard={dashboard}
            selectedOrderId={selectedOrderId}
            onSelectOrder={setSelectedOrderId}
            onRefresh={loadDashboard}
            onOpenCash={() => setTab("Cash")}
            onOpenProfile={() => setTab("Profile")}
          />
        )}
        {tab === "Jobs" && (
          <RiderJobsTab
            dashboard={dashboard}
            selectedOrderId={selectedOrderId}
            onSelectOrder={setSelectedOrderId}
            onRefresh={loadDashboard}
          />
        )}
        {tab === "Cash" && <RiderCashTab onRefreshDashboard={loadDashboard} />}
        {tab === "History" && <RiderHistoryTab completedJobs={dashboard.completed_jobs} />}
        {tab === "Profile" && <RiderProfileTab onRefreshDashboard={loadDashboard} />}
      </div>
    </PortalShell>
  );
}
