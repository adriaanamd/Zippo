import { RIDER_HISTORY_JOBS } from "@/mock/rider";
import {
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  rowActionClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function RiderHistoryTab() {
  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Past 30 days</span>
          <h2 className="m-0 text-[23px]">Completed jobs</h2>
        </div>
        <button className={rowActionClass}>Filter</button>
      </div>
      {RIDER_HISTORY_JOBS.map((item) => (
        <div
          className="grid grid-cols-[32px_1fr_auto] items-center gap-3 border-t border-line py-[15px]"
          key={item.orderId}
        >
          <span className="grid h-[30px] w-[30px] place-items-center rounded-full bg-[#edf8f1] text-forest [&_svg]:w-[13px]">
            <CheckIcon />
          </span>
          <div className="flex flex-col text-[9px]">
            <strong>{item.orderId}</strong>
            <p className="my-[3px] text-[8px] text-[#444]">{item.route}</p>
            <small className="text-[7px] text-muted">{item.timestamp}</small>
          </div>
          <b>{item.pay}</b>
        </div>
      ))}
    </section>
  );
}
