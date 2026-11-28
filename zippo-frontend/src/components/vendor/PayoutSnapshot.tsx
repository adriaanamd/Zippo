import { VENDOR_PAYOUT_BARS } from "@/mock/vendor";
import { cardHeadingClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function PayoutSnapshot() {
  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>This week</span>
          <h2 className="m-0 text-[23px]">Payout snapshot</h2>
        </div>
      </div>
      <div className="my-5 font-serif text-[35px] text-burgundy">
        ₱18,650
        <small className="mt-1 block font-sans text-[8px] text-muted">
          Eligible after rider cash remittance
        </small>
      </div>
      <div className="flex h-[120px] items-end gap-2 border-b border-line">
        {VENDOR_PAYOUT_BARS.map((n, i) => (
          <i
            className="flex-1 rounded-t-[4px] bg-[linear-gradient(var(--color-crimson),var(--color-burgundy))]"
            style={{ height: `${n}%` }}
            key={i}
          />
        ))}
      </div>
      <div className="mt-[15px] flex items-center gap-[7px] text-[8px] text-forest [&_svg]:w-3">
        <CheckIcon />
        <span>Next simulated statement: Friday</span>
      </div>
    </section>
  );
}
