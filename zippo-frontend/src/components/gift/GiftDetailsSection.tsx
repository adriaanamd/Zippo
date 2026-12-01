import type { Gift } from "@/types/gift";
import { dataCardClass, eyebrowClass } from "@/lib/styles/primitives";

type GiftDetailsSectionProps = {
  gift: Gift;
};

/** Displays full product description, gift metadata tags, and food/allergen notes (PRD FR-BUY-03). */
export function GiftDetailsSection({ gift }: GiftDetailsSectionProps) {
  const hasTags =
    (gift.occasionTags && gift.occasionTags.length > 0) ||
    (gift.recipientTags && gift.recipientTags.length > 0) ||
    (gift.styleTags && gift.styleTags.length > 0);

  return (
    <section className="grid grid-cols-[1.25fr_0.75fr] gap-6 max-tablet:grid-cols-1">
      <div className={dataCardClass}>
        <span className={eyebrowClass()}>About this gift</span>
        <h2 className="font-serif text-[26px] font-normal">Description & details</h2>
        <p className="mt-3 text-[13px] leading-[1.75] text-[#3d3d3d]">
          {gift.description?.trim() || gift.reason}
        </p>

        {hasTags && (
          <div className="mt-6 space-y-3 border-t border-line pt-5">
            {gift.occasionTags && gift.occasionTags.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="min-w-[88px] text-[11px] font-bold text-muted">Occasions</span>
                {gift.occasionTags.map((tag) => (
                  <span
                    key={`occ-${tag}`}
                    className="rounded-full border border-line bg-warm px-3 py-1 text-[10px] font-semibold text-ink"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
            {gift.recipientTags && gift.recipientTags.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="min-w-[88px] text-[11px] font-bold text-muted">Great for</span>
                {gift.recipientTags.map((tag) => (
                  <span
                    key={`rec-${tag}`}
                    className="rounded-full border border-line bg-warm px-3 py-1 text-[10px] font-semibold text-ink"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
            {gift.styleTags && gift.styleTags.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="min-w-[88px] text-[11px] font-bold text-muted">Style</span>
                {gift.styleTags.map((tag) => (
                  <span
                    key={`sty-${tag}`}
                    className="rounded-full border border-[#f2c9cd] bg-rose px-3 py-1 text-[10px] font-semibold text-burgundy"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="space-y-4">
        <div className={dataCardClass}>
          <span className={eyebrowClass()}>Specifications</span>
          <dl className="space-y-3 text-[12px]">
            <div className="flex justify-between gap-4 border-b border-line pb-2.5">
              <dt className="text-muted">Category</dt>
              <dd className="font-semibold text-ink">{gift.category}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-2.5">
              <dt className="text-muted">Prep lead time</dt>
              <dd className="font-semibold text-ink">{gift.prep}</dd>
            </div>
            {gift.tier && (
              <div className="flex justify-between gap-4 border-b border-line pb-2.5">
                <dt className="text-muted">Tier</dt>
                <dd className="font-semibold capitalize text-ink">{gift.tier}</dd>
              </div>
            )}
            {typeof gift.stockQty === "number" && (
              <div className="flex justify-between gap-4">
                <dt className="text-muted">Availability</dt>
                <dd className="font-semibold text-ink">
                  {gift.stockQty > 0 ? `${gift.stockQty} available` : "Out of stock"}
                </dd>
              </div>
            )}
          </dl>
        </div>

        {(gift.isFood || Boolean(gift.allergenInfo?.trim())) && (
          <div className="rounded-[12px] border border-[#ebd4b3] bg-[#fffaf2] p-[22px]">
            <span className="text-[10px] font-extrabold uppercase tracking-[0.14em] text-ochre">
              Food & allergen note
            </span>
            <p className="mt-2 text-[12px] leading-[1.6] text-[#4a371f]">
              {gift.allergenInfo?.trim() ||
                "Fresh food item prepared locally. Please verify recipient dietary restrictions before ordering."}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
