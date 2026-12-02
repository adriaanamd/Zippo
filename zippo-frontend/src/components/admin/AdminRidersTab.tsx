"use client";

import { useState } from "react";
import type { StatMetric } from "@/types/vendor";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminRiderDTO } from "@/components/admin/AdminPortal";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  responsiveTableClass,
  searchInputClass,
  tableHeadClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatCard } from "@/components/ui/StatCard";
import { StatusPill } from "@/components/ui/StatusPill";
import { ReviewDrawer } from "@/components/admin/ReviewDrawer";

const RIDER_REVIEW_COLS = "min-w-[720px] grid-cols-[1.2fr_0.8fr_0.8fr_0.8fr_0.9fr_0.5fr]";

export function AdminRidersTab({
  riders,
  onRefresh,
}: {
  riders: AdminRiderDTO[];
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);

  const onlineCount = riders.filter((r) => r.online).length;
  const activeCount = riders.filter((r) => r.active_jobs > 0).length;
  const pendingCount = riders.filter((r) => r.verification_status !== "verified").length;
  const capAlertCount = riders.filter((r) => r.cash_held_centavos >= 450_000).length;

  const stats: StatMetric[] = [
    { label: "Online now", value: String(onlineCount), note: `${riders.length} total registered` },
    { label: "On delivery", value: String(activeCount), note: "Active assignments" },
    { label: "Pending review", value: String(pendingCount), note: "Awaiting verification" },
    { label: "Cash-limit alerts", value: String(capAlertCount), note: "Near ₱5,000 cap" },
  ];

  const filtered = riders.filter(
    (r) => !query.trim() || r.full_name.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const selected = riders.find((r) => r.id === selectedId) ?? null;

  const handleApprove = async (reason: string) => {
    if (!selected) return;
    setBusy(true);
    try {
      await apiFetch(`/v1/admin/riders/${selected.id}/verify`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      showNotice(`${selected.full_name} verified.`);
      setSelectedId(null);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to verify rider.");
    } finally {
      setBusy(false);
    }
  };

  const handleSuspend = async (reason: string) => {
    if (!selected) return;
    setBusy(true);
    try {
      await apiFetch(`/v1/admin/riders/${selected.id}/suspend`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      showNotice(`${selected.full_name} suspended.`);
      setSelectedId(null);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to suspend rider.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="mb-[18px] grid grid-cols-4 gap-[13px] max-mobile:grid-cols-2">
        {stats.map((stat) => (
          <StatCard key={stat.label} compact {...stat} />
        ))}
      </div>
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Fleet</span>
            <h2 className="m-0 text-[23px]">Rider availability</h2>
          </div>
          <input
            className={searchInputClass}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search rider…"
          />
        </div>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${RIDER_REVIEW_COLS}`}>
            <span>Rider</span>
            <span>Shift</span>
            <span>Jobs</span>
            <span>Cash held</span>
            <span>Verification</span>
            <span />
          </div>
          {filtered.map((rider) => (
            <button
              className={`${tableRowClass} ${RIDER_REVIEW_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
              onClick={() => setSelectedId(rider.id)}
              key={rider.id}
            >
              <strong>{rider.full_name}</strong>
              <span>{rider.online ? "Online" : "Offline"}</span>
              <span>{rider.active_jobs} active</span>
              <strong>{peso(Math.round(rider.cash_held_centavos / 100))}</strong>
              <StatusPill urgent={rider.verification_status !== "verified"}>
                {rider.verification_status.replaceAll("_", " ")}
              </StatusPill>
              <b>Inspect</b>
            </button>
          ))}
        </div>
      </section>
      {selected && (
        <ReviewDrawer
          type="rider"
          name={selected.full_name}
          status={selected.verification_status}
          documents={selected.documents}
          busy={busy}
          onClose={() => setSelectedId(null)}
          onApprove={(reason) => void handleApprove(reason)}
          onSuspend={handleSuspend}
        />
      )}
    </>
  );
}
