import type { VendorPayoutSummaryDTO } from "@/components/vendor/VendorPortal";
import { peso } from "@/lib/format/currency";
import { cardHeadingClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function PayoutSnapshot({ summary }: { summary: VendorPayoutSummaryDTO | null }) {
  const eligible = summary ? Math.round(summary.eligible_centavos / 100) : 0;
  const daily = summary?.daily_totals_centavos ?? [0, 0, 0, 0, 0, 0, 0];
  const maxVal = Math.max(1, ...daily);
  const latestPayout = summary?.payouts[0] ?? null;

  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Settlements</span>
          <h2 className="m-0 text-[23px]">Payout snapshot</h2>
        </div>
      </div>
      <div className="my-5 font-serif text-[35px] text-burgundy">
        {peso(eligible)}
        <small className="mt-1 block font-sans text-[8px] text-muted">
          Eligible after rider cash collection ({((summary?.commission_bps ?? 1200) / 100).toFixed(0)}
          % commission)
        </small>
      </div>
      <div className="flex h-[120px] items-end gap-2 border-b border-line">
        {daily.map((val, i) => {
          const pct = val > 0 ? Math.max(12, Math.round((val / maxVal) * 100)) : 6;
          return (
            <i
              className="flex-1 rounded-t-[4px] bg-[linear-gradient(var(--color-crimson),var(--color-burgundy))]"
              style={{ height: `${pct}%`, opacity: val > 0 ? 1 : 0.2 }}
              title={`${peso(Math.round(val / 100))}`}
              key={i}
            />
          );
        })}
      </div>
      <div className="mt-[15px] flex items-center gap-[7px] text-[8px] text-forest [&_svg]:w-3">
        <CheckIcon />
        <span>
          {latestPayout
            ? `Latest statement: ${latestPayout.period_label} (${latestPayout.status})`
            : `${summary?.total_orders ?? 0} total vendor orders recorded`}
        </span>
      </div>
    </section>
  );
}
