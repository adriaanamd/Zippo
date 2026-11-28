import { VENDOR_PAYOUT_BARS } from "@/mock/vendor";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function PayoutSnapshot() {
  return (
    <section className="data-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">This week</span>
          <h2>Payout snapshot</h2>
        </div>
      </div>
      <div className="big-number">
        ₱18,650
        <small>Eligible after rider cash remittance</small>
      </div>
      <div className="mini-bars">
        {VENDOR_PAYOUT_BARS.map((n, i) => (
          <i style={{ height: `${n}%` }} key={i} />
        ))}
      </div>
      <div className="payout-note">
        <CheckIcon />
        <span>Next simulated statement: Friday</span>
      </div>
    </section>
  );
}
