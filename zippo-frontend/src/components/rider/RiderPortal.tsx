"use client";

import { useState } from "react";
import { RIDER_TABS } from "@/mock/rider";
import { PortalShell } from "@/components/layout/PortalShell";
import { RiderHomeTab } from "@/components/rider/RiderHomeTab";
import { RiderJobsTab } from "@/components/rider/RiderJobsTab";
import { RiderCashTab } from "@/components/rider/RiderCashTab";
import { RiderHistoryTab } from "@/components/rider/RiderHistoryTab";
import { RiderProfileTab } from "@/components/rider/RiderProfileTab";

export function RiderPortal() {
  const [tab, setTab] = useState("Home");
  const [online, setOnline] = useState(true);
  const [jobAccepted, setJobAccepted] = useState(false);

  return (
    <PortalShell portal="Rider" nav={RIDER_TABS} mobile active={tab} onNav={setTab}>
      <div className="rider-wrap">
        <div className="rider-head">
          <div>
            <span className="eyebrow">Marco Dela Cruz · Verified rider</span>
            <h1>{tab === "Home" ? "Ready, Marco?" : tab}</h1>
            <p>
              {tab === "Home"
                ? online
                  ? "You’re online near East Bajac-Bajac."
                  : "Go online when you are ready for offers."
                : `Your ${tab.toLowerCase()} information and demo activity.`}
            </p>
          </div>
          {tab === "Home" && (
            <button
              className={`online-toggle ${online ? "on" : ""}`}
              onClick={() => setOnline(!online)}
            >
              <i />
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
