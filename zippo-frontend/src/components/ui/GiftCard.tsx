import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { textButtonClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { GiftVisual } from "@/components/ui/GiftVisual";

type GiftCardProps = {
  gift: Gift;
  onAdd?: (gift: Gift) => void;
  rank?: number;
};

export function GiftCard({ gift, onAdd, rank }: GiftCardProps) {
  return (
    <article className="min-w-0 overflow-hidden rounded-[16px] border border-line bg-white shadow-[0_4px_16px_rgba(50,20,20,0.035)] transition duration-200 hover:-translate-y-[3px] hover:shadow-[0_15px_35px_rgba(80,35,35,0.09)] max-mobile:min-w-[82vw] max-mobile:snap-center">
      <GiftVisual tone={gift.tone} imageUrl={gift.imageUrl} rank={rank} />
      <div className="p-[21px]">
        <div className="text-[10px] font-extrabold uppercase tracking-[0.1em] text-burgundy">
          {gift.shop}
        </div>
        <h3 className="my-[7px] font-serif text-[23px] font-normal">{gift.name}</h3>
        <p className="min-h-[37px] text-[12px] leading-[1.5] text-muted">{gift.reason}</p>
        <div className="mt-4 flex items-center justify-between border-t border-line pt-3.5">
          <span className="text-[10px] text-muted">{gift.prep}</span>
          <strong className="text-[18px] text-burgundy">{peso(gift.price)}</strong>
        </div>
        <button
          className={`${textButtonClass} mt-[17px] text-[12px]`}
          onClick={() => onAdd?.(gift)}
        >
          View gift <ArrowIcon />
        </button>
      </div>
    </article>
  );
}
