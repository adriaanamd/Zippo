"use client";

import { useEffect, useState } from "react";
import { RIDER_TABS } from "@/mock/rider";
import { apiFetch } from "@/lib/api/client";
import { eyebrowClass } from "@/lib/styles/primitives";
import { PortalShell } from "@/components/layout/PortalShell";
import { RiderHomeTab } from "@/components/rider/RiderHomeTab";
import { RiderJobsTab } from "@/components/rider/RiderJobsTab";
import { RiderCashTab } from "@/components/rider/RiderCashTab";
import { RiderHistoryTab } from "@/components/rider/RiderHistoryTab";
import { RiderProfileTab } from "@/components/rider/RiderProfileTab";

type RiderDashboardPayload = {
  full_name: string;
  online: boolean;
  pending_offers: Array<{ id: string; order_id: string }>;
};

export function RiderPortal() {
  const [tab, setTab] = useState("Home");
  const [online, setOnline] = useState(true);
  const [riderName, setRiderName] = useState("Marco Dela Cruz");
  const [jobAccepted, setJobAccepted] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await apiFetch<RiderDashboardPayload>("/v1/rider/dashboard");
        if (active) {
          setRiderName(data.full_name);
          setOnline(data.online);
        }
      } catch {
        // Fallback when unauthenticated or offline
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const toggleShift = async () => {
    const next = !online;
    setOnline(next);
    try {
      await apiFetch("/v1/rider/shift", {
        method: "POST",
        body: JSON.stringify({ action: next ? "start" : "end" }),
      });
    } catch {
      // ignore offline error
    }
  };

  return (
    <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
      <div className="mx-auto max-w-[700px]">
        <div className="flex justify-between max-mobile:flex-col">
          <div>
            <span className={eyebrowClass()}>{riderName} · Verified rider</span>
            <h1 className="mb-[5px] font-serif text-[35px] font-normal">
              {tab === "Home" ? `Ready, ${riderName.split(" ")[0]}?` : tab}
            </h1>
            <p className="text-[10px] text-muted">
              {tab === "Home"
                ? online
                  ? "You’re online near East Bajac-Bajac."
                  : "Go online when you are ready for offers."
                : `Your ${tab.toLowerCase()} information and activity.`}
            </p>
          </div>
          {tab === "Home" && (
            <button
              className={`flex items-center gap-[7px] self-start rounded-full border px-3.5 py-2.5 text-[10px] font-bold max-mobile:mt-2.5 ${
                online
                  ? "border-[#c7dfd0] bg-[#eff8f2] text-forest"
                  : "border-[#ddd] bg-[#f2f2f2] text-muted"
              }`}
              onClick={() => void toggleShift()}
            >
              <i className={`h-2 w-2 rounded-full ${online ? "bg-forest" : "bg-[#999]"}`} />
              {online ? "Online" : "Offline"}
            </button>
          )}
        </div>
        {tab === "Home" && (
          <RiderHomeTab
            online={online}
            jobAccepted={jobAccepted}
            onAcceptJob={() => setJobAccepted(true)}
            onOpenCash={() => setTab("Cash")}
          />
        )}
        {tab === "Jobs" && (
          <RiderJobsTab jobAccepted={jobAccepted} onAcceptJob={() => setJobAccepted(true)} />
        )}
        {tab === "Cash" && <RiderCashTab />}
        {tab === "History" && <RiderHistoryTab />}
        {tab === "Profile" && <RiderProfileTab />}
      </div>
    </PortalShell>
  );
}
