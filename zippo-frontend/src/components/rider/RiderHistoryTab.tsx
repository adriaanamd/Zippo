import { peso } from "@/lib/format/currency";
import type { RiderCompletedJobDTO } from "@/components/rider/RiderPortal";
import { cardHeadingClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function RiderHistoryTab({ completedJobs }: { completedJobs: RiderCompletedJobDTO[] }) {
  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Completed</span>
          <h2 className="m-0 text-[23px]">Delivery history ({completedJobs.length})</h2>
        </div>
      </div>
      {completedJobs.length === 0 ? (
        <p className="border-t border-line py-4 text-[10px] text-muted">
          No completed deliveries yet.
        </p>
      ) : (
        completedJobs.map((item) => (
          <div
            className="grid grid-cols-[32px_1fr_auto] items-center gap-3 border-t border-line py-[15px]"
            key={item.id}
          >
            <span className="grid h-[30px] w-[30px] place-items-center rounded-full bg-[#edf8f1] text-forest [&_svg]:w-[13px]">
              <CheckIcon />
            </span>
            <div className="flex flex-col text-[9px]">
              <strong>{item.order_code}</strong>
              <p className="my-[3px] text-[8px] text-[#444]">
                {item.vendor_name} → {item.recipient_address}
              </p>
              <small className="text-[7px] text-muted">
                {item.completed_at ? new Date(item.completed_at).toLocaleString() : "Completed"}
              </small>
            </div>
            <b>{peso(Math.round(item.delivery_fee_centavos / 100))}</b>
          </div>
        ))
      )}
    </section>
  );
}
