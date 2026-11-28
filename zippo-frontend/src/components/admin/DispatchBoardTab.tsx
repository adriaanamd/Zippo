import { ORDERS } from "@/mock/orders";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
} from "@/lib/styles/primitives";
import { MockMap } from "@/components/ui/MockMap";
import { StatusPill } from "@/components/ui/StatusPill";

const DISPATCH_PINS = ["R", "R", "V", "D", "R", "V"] as const;

export function DispatchBoardTab() {
  return (
    <div className="grid grid-cols-[1.55fr_0.75fr] gap-[18px] max-tablet:grid-cols-1">
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Olongapo service zone</span>
            <h2 className="m-0 text-[23px]">Dispatch map</h2>
          </div>
          <StatusPill>12 riders online</StatusPill>
        </div>
        <MockMap
          variant="dispatch"
          showThirdRoad
          badge="Mock GPS · Not live tracking"
          pins={DISPATCH_PINS.map((pin, i) => ({
            label: pin,
            style: { left: `${12 + i * 14}%`, top: `${20 + (i % 3) * 24}%` },
          }))}
        />
      </section>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Assignment queue</span>
        <h2 className="mb-[7px] text-[23px]">Unassigned & late-risk</h2>
        {ORDERS.slice(0, 3).map((order, i) => (
          <div className="border-t border-line py-4" key={order.id}>
            <StatusPill urgent={i === 0}>{i === 0 ? "9 min slack" : "Needs rider"}</StatusPill>
            <strong className="mt-2 block">{order.id}</strong>
            <p className="mb-3 text-[9px] text-muted">
              {order.vendor} → {order.window}
            </p>
            <button className={buttonClass({ full: true, size: "xs" })}>
              {i === 0 ? "Reassign rider" : "Offer to rider"}
            </button>
          </div>
        ))}
      </section>
    </div>
  );
}
