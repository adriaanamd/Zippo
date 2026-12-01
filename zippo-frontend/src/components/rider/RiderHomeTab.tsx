import type { RiderDashboardPayload } from "@/components/rider/RiderPortal";
import { peso } from "@/lib/format/currency";
import { RiderActiveQueue } from "@/components/rider/RiderActiveQueue";
import { RiderLiveMap } from "@/components/rider/RiderLiveMap";

type RiderHomeTabProps = {
  dashboard: RiderDashboardPayload;
  selectedOrderId: string | null;
  onSelectOrder: (orderId: string) => void;
  onRefresh: () => Promise<void>;
  onOpenCash: () => void;
  onOpenProfile?: () => void;
};

export function RiderHomeTab({
  dashboard,
  selectedOrderId,
  onSelectOrder,
  onRefresh,
  onOpenCash,
  onOpenProfile,
}: RiderHomeTabProps) {
  const hasActiveOrOffer =
    dashboard.active_assignments.length > 0 ||
    (dashboard.online && dashboard.pending_offers.length > 0);
  const cashHeld = Math.round(dashboard.cash_held_centavos / 100);
  const carryCap = Math.round(dashboard.carry_cap_centavos / 100);
  const earningsToday = Math.round(dashboard.earnings_today_centavos / 100);

  return (
    <>
      <div className="my-5 grid grid-cols-3 rounded-[12px] border border-line bg-white">
        <div className="flex flex-col border-r border-line p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Jobs today</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">
            {dashboard.jobs_today}
          </strong>
        </div>
        <div className="flex flex-col border-r border-line p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Earnings today</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">
            {peso(earningsToday)}
          </strong>
        </div>
        <div className="flex flex-col p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Cash held</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">{peso(cashHeld)}</strong>
          <small className="text-[8px] text-muted">{peso(carryCap)} carry cap</small>
        </div>
      </div>
      <RiderLiveMap dashboard={dashboard} selectedOrderId={selectedOrderId} onRefresh={onRefresh} />
      {dashboard.carry_cap_blocked && (
        <div className="my-4 flex items-center justify-between gap-3 rounded-[10px] border border-[#ebc2c6] bg-rose p-3.5 text-[10px] text-burgundy">
          <span>
            <strong>
              Carry cap reached ({peso(cashHeld)} / {peso(carryCap)}):
            </strong>{" "}
            New job offers and claims are paused until you submit cash remittance.
          </span>
          <button
            type="button"
            onClick={onOpenCash}
            className="shrink-0 border-0 bg-transparent text-[10px] font-bold text-burgundy underline"
          >
            Remit now
          </button>
        </div>
      )}
      {dashboard.verification_status !== "verified" && (
        <div className="my-4 flex items-center justify-between gap-3 rounded-[10px] border border-[#eed8af] bg-[#fff9ee] p-3.5 text-[10px] text-[#754a04]">
          <span>
            <strong>
              Verification status: {dashboard.verification_status.replaceAll("_", " ")}
            </strong>
            {" — "}
            {dashboard.verification_status === "suspended"
              ? "Your rider account is suspended. Contact ZIPPO operations."
              : "Upload your valid ID, driver's license, and OR/CR to go online."}
          </span>
          {onOpenProfile && (
            <button
              type="button"
              onClick={onOpenProfile}
              className="shrink-0 border-0 bg-transparent text-[10px] font-bold text-burgundy"
            >
              Open Profile
            </button>
          )}
        </div>
      )}
      {!dashboard.online && (
        <section className="my-5 rounded-[12px] border border-dashed border-[#d4ccca] bg-white p-[26px] text-center">
          <strong>You’re currently offline</strong>
          <p className="my-[7px] text-[9px] text-muted">
            Go online to receive job offers. Active jobs and cash records remain available.
          </p>
        </section>
      )}
      {hasActiveOrOffer ? (
        <RiderActiveQueue
          dashboard={dashboard}
          selectedOrderId={selectedOrderId}
          onSelectOrder={onSelectOrder}
          onRefresh={onRefresh}
        />
      ) : (
        <section className="my-5 rounded-[12px] border border-dashed border-[#d4ccca] bg-white p-[26px] text-center">
          <strong>No active dispatch offers</strong>
          <p className="my-[7px] text-[9px] text-muted">
            {dashboard.available_orders.length > 0
              ? `${dashboard.available_orders.length} ready order(s) available in the Jobs tab.`
              : "New delivery offers will appear here when vendors mark orders ready."}
          </p>
        </section>
      )}
      <div className="mt-[15px] flex items-center justify-between rounded-[10px] border border-[#eed8af] bg-[#fff9ee] p-[15px]">
        <div className="flex flex-col text-[9px]">
          <span className="mb-[3px] text-muted">End-of-shift cash</span>
          <strong>{peso(cashHeld)} pending remittance</strong>
        </div>
        <button
          className="border-0 bg-transparent text-[9px] font-bold text-burgundy"
          onClick={onOpenCash}
        >
          View cash ledger
        </button>
      </div>
    </>
  );
}
