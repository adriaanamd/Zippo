import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

type GiftCardProps = {
  gift: Gift;
  onAdd?: (gift: Gift) => void;
  rank?: number;
};

export function GiftCard({ gift, onAdd, rank }: GiftCardProps) {
  return (
    <article className="gift-card">
      <div className={`gift-visual ${gift.tone}`}>
        {rank && <span className="rank">Pick {rank}</span>}
        <div className="gift-shape">
          <span />
        </div>
      </div>
      <div className="gift-body">
        <div className="shop-label">{gift.shop}</div>
        <h3>{gift.name}</h3>
        <p className="reason">{gift.reason}</p>
        <div className="gift-meta">
          <span>{gift.prep}</span>
          <strong>{peso(gift.price)}</strong>
        </div>
        <button className="text-button" onClick={() => onAdd?.(gift)}>
          View gift <ArrowIcon />
        </button>
      </div>
    </article>
  );
}
