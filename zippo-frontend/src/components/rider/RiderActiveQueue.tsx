"use client";

import type { RiderAssignmentDTO, RiderDashboardPayload } from "@/components/rider/RiderPortal";
import { ActiveRiderJobCard } from "@/components/rider/ActiveRiderJobCard";
import { JobOfferCard } from "@/components/rider/JobOfferCard";

type RiderActiveQueueProps = {
  dashboard: RiderDashboardPayload;
  selectedOrderId: string | null;
  onSelectOrder: (orderId: string) => void;
  onRefresh: () => Promise<void>;
};

export function RiderActiveQueue({
  dashboard,
  selectedOrderId,
  onSelectOrder,
  onRefresh,
}: RiderActiveQueueProps) {
  const activeList = dashboard.active_assignments;
  const activeAssignment: RiderAssignmentDTO | null =
    activeList.find((a) => a.order_id === selectedOrderId) ?? activeList[0] ?? null;

  return (
    <>
      {activeList.length > 1 && (
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="text-[9px] font-bold uppercase tracking-[0.08em] text-muted">
            Active jobs ({activeList.length}):
          </span>
          {activeList.map((a) => {
            const active = a.order_id === activeAssignment?.order_id;
            return (
              <button
                key={a.id}
                type="button"
                onClick={() => onSelectOrder(a.order_id)}
                className={`rounded-full border px-3 py-1.5 text-[10px] font-bold ${
                  active ? "border-burgundy bg-rose text-burgundy" : "border-line bg-white text-ink"
                }`}
              >
                {a.order_code} · {a.vendor_name}
              </button>
            );
          })}
        </div>
      )}
      {activeAssignment && (
        <ActiveRiderJobCard
          key={activeAssignment.order_id}
          assignment={activeAssignment}
          onRefresh={onRefresh}
        />
      )}
      {dashboard.online &&
        dashboard.pending_offers.map((offer) => (
          <div className={activeAssignment ? "mt-4" : ""} key={offer.id}>
            <JobOfferCard offer={offer} onRefresh={onRefresh} />
          </div>
        ))}
    </>
  );
}
