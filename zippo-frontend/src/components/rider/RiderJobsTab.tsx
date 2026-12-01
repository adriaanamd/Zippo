"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { RiderDashboardPayload } from "@/components/rider/RiderPortal";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";
import { RiderActiveQueue } from "@/components/rider/RiderActiveQueue";
import { RiderLiveMap } from "@/components/rider/RiderLiveMap";

type RiderJobsTabProps = {
  dashboard: RiderDashboardPayload;
  selectedOrderId: string | null;
  onSelectOrder: (orderId: string) => void;
  onRefresh: () => Promise<void>;
};

export function RiderJobsTab({
  dashboard,
  selectedOrderId,
  onSelectOrder,
  onRefresh,
}: RiderJobsTabProps) {
  const { showNotice } = useNotice();
  const [claimingId, setClaimingId] = useState<string | null>(null);

  const handleClaim = async (orderId: string) => {
    setClaimingId(orderId);
    try {
      await apiFetch(`/v1/rider/jobs/${orderId}/claim`, { method: "POST" });
      showNotice("Job claimed and assigned.");
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to claim order.");
    } finally {
      setClaimingId(null);
    }
  };

  return (
    <>
      <RiderLiveMap
        dashboard={dashboard}
        selectedOrderId={selectedOrderId}
        onRefresh={onRefresh}
      />
      <RiderActiveQueue
        dashboard={dashboard}
        selectedOrderId={selectedOrderId}
        onSelectOrder={onSelectOrder}
        onRefresh={onRefresh}
      />
      <section className={`${dataCardClass} mt-[15px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Ready for pickup</span>
            <h2 className="m-0 text-[23px]">Available orders</h2>
          </div>
          <StatusPill>{dashboard.available_orders.length} open</StatusPill>
        </div>
        {dashboard.available_orders.length === 0 ? (
          <p className="border-t border-line py-4 text-[10px] text-muted">
            No unassigned ready orders right now.
          </p>
        ) : (
          dashboard.available_orders.map((job) => (
            <div
              className="grid grid-cols-[10px_1fr_auto_auto] items-center gap-2.5 border-t border-line py-3.5"
              key={job.order_id}
            >
              <span className="h-2 w-2 rounded-full bg-burgundy" />
              <div className="flex flex-col text-[9px]">
                <strong>
                  {job.order_code} · {job.vendor_name} → {job.recipient_address}
                </strong>
                <small className="mt-1 text-[7px] text-muted">
                  Collect {peso(Math.round(job.total_centavos / 100))} · {job.payer_mode.replaceAll("_", " ")}
                </small>
              </div>
              <b>{peso(Math.round(job.delivery_fee_centavos / 100))}</b>
              <button
                className={buttonClass({ size: "xs" })}
                disabled={
                  claimingId === job.order_id ||
                  !dashboard.online ||
                  Boolean(dashboard.carry_cap_blocked)
                }
                onClick={() => void handleClaim(job.order_id)}
              >
                {claimingId === job.order_id
                  ? "Claiming…"
                  : dashboard.carry_cap_blocked
                    ? "Over cap"
                    : "Claim"}
              </button>
            </div>
          ))
        )}
      </section>
    </>
  );
}
