"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { RIDER_TABS } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import { eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { EmptyState } from "@/components/ui/EmptyState";
import { RiderHomeTab } from "@/components/rider/RiderHomeTab";
import { RiderJobsTab } from "@/components/rider/RiderJobsTab";
import { RiderCashTab } from "@/components/rider/RiderCashTab";
import { RiderHistoryTab } from "@/components/rider/RiderHistoryTab";
import { RiderProfileTab } from "@/components/rider/RiderProfileTab";

export type RiderOfferDTO = {
  id: string;
  order_id: string;
  status: string;
  expires_at: string;
  order_code: string;
  order_status: string;
  vendor_name: string;
  vendor_area: string;
  vendor_address: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  recipient_name: string;
  recipient_address: string;
  recipient_lat: number | null;
  recipient_lng: number | null;
  window_start: string | null;
  window_end: string | null;
  delivery_fee_centavos: number;
  total_centavos: number;
  payer_mode: string;
};

export type RiderAssignmentDTO = {
  id: string;
  order_id: string;
  status: string;
  order_code: string;
  order_status: string;
  vendor_name: string;
  vendor_area: string;
  vendor_address: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  recipient_name: string;
  recipient_address: string;
  recipient_lat: number | null;
  recipient_lng: number | null;
  window_start: string | null;
  window_end: string | null;
  delivery_fee_centavos: number;
  total_centavos: number;
  payer_mode: string;
};

export type RiderAvailableOrderDTO = {
  order_id: string;
  order_code: string;
  order_status: string;
  vendor_name: string;
  vendor_area: string;
  vendor_address: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  recipient_name: string;
  recipient_address: string;
  recipient_lat: number | null;
  recipient_lng: number | null;
  window_start: string | null;
  window_end: string | null;
  delivery_fee_centavos: number;
  total_centavos: number;
  payer_mode: string;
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
  pending_offers: RiderOfferDTO[];
  active_assignments: RiderAssignmentDTO[];
  available_orders: RiderAvailableOrderDTO[];
  completed_jobs: RiderCompletedJobDTO[];
};

export function RiderPortal() {
  const router = useRouter();
  const { showNotice } = useNotice();
  const [tab, setTab] = useState("Home");
  const [dashboard, setDashboard] = useState<RiderDashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async (silent = false) => {
    if (!silent) {
      setLoading(true);
      setError(null);
    }
    try {
      const data = await apiFetch<RiderDashboardPayload>("/v1/rider/dashboard");
      setDashboard(data);
    } catch (err) {
      if (!silent) {
        setError(
          err instanceof ApiClientError && (err.status === 401 || err.status === 403)
            ? "Sign in with a Rider account to manage shifts, offers, and COD cash."
            : err instanceof ApiClientError
              ? err.message
              : "Unable to load rider dashboard.",
        );
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    const id = window.setInterval(() => {
      void loadDashboard(true);
    }, 8000);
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

  if (loading && !dashboard) {
    return (
      <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
        <div className="mx-auto max-w-[700px]">
          <p className="text-[12px] text-muted">Loading rider workspace…</p>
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
              onClick={() => void toggleShift()}
            >
              <i className={`h-2 w-2 rounded-full ${dashboard.online ? "bg-forest" : "bg-[#999]"}`} />
              {dashboard.online ? "Online" : "Offline"}
            </button>
          )}
        </div>
        {tab === "Home" && (
          <RiderHomeTab
            dashboard={dashboard}
            onRefresh={loadDashboard}
            onOpenCash={() => setTab("Cash")}
          />
        )}
        {tab === "Jobs" && <RiderJobsTab dashboard={dashboard} onRefresh={loadDashboard} />}
        {tab === "Cash" && <RiderCashTab onRefreshDashboard={loadDashboard} />}
        {tab === "History" && <RiderHistoryTab completedJobs={dashboard.completed_jobs} />}
        {tab === "Profile" && <RiderProfileTab onRefreshDashboard={loadDashboard} />}
      </div>
    </PortalShell>
  );
}
