"use client";

import Link from "next/link";
import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { textButtonClass } from "@/lib/styles/primitives";
import { useSavedGifts } from "@/providers/SavedGiftsProvider";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { HeartIcon } from "@/components/icons/HeartIcon";
import { GiftVisual } from "@/components/ui/GiftVisual";

type GiftCardProps = {
  gift: Gift;
  rank?: number;
  href?: string;
  onClick?: () => void;
};

/** Product summary card that links to the gift detail page and supports saving for later. */
export function GiftCard({ gift, rank, href, onClick }: GiftCardProps) {
  const { isSaved, toggleSave } = useSavedGifts();
  const saved = isSaved(gift.id);
  const detailHref = href ?? `/app/gifts/${gift.id}`;

  return (
    <article className="group relative min-w-0 overflow-hidden rounded-[16px] border border-line bg-white shadow-[0_4px_16px_rgba(50,20,20,0.035)] transition duration-200 hover:-translate-y-[3px] hover:shadow-[0_15px_35px_rgba(80,35,35,0.09)] max-mobile:min-w-[82vw] max-mobile:snap-center">
      <div className="relative">
        <Link
          href={detailHref}
          className="block no-underline"
          aria-label={`View ${gift.name}`}
          onClick={onClick}
        >
          <GiftVisual tone={gift.tone} imageUrl={gift.imageUrl} rank={rank} />
        </Link>
        <button
          type="button"
          onClick={() => toggleSave(gift)}
          aria-pressed={saved}
          aria-label={
            saved ? `Remove ${gift.name} from saved gifts` : `Save ${gift.name} for later`
          }
          className={`absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-full border shadow-sm transition ${
            saved
              ? "border-burgundy bg-burgundy text-white"
              : "border-line bg-white/95 text-ink hover:border-burgundy hover:text-burgundy"
          }`}
        >
          <HeartIcon filled={saved} />
        </button>
      </div>
      <div className="p-[21px]">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[10px] font-extrabold uppercase tracking-[0.1em] text-burgundy">
            {gift.shop}
          </span>
          {typeof gift.stockQty === "number" && gift.stockQty <= 5 && (
            <span className="text-[10px] font-bold text-ochre">
              {gift.stockQty === 0 ? "Out of stock" : `${gift.stockQty} left`}
            </span>
          )}
        </div>
        <h3 className="my-[7px] font-serif text-[23px] font-normal">
          <Link
            href={detailHref}
            className="text-inherit no-underline group-hover:text-burgundy"
            onClick={onClick}
          >
            {gift.name}
          </Link>
        </h3>
        <p className="min-h-[37px] text-[12px] leading-[1.5] text-muted">{gift.reason}</p>
        <div className="mt-4 flex items-center justify-between border-t border-line pt-3.5">
          <span className="text-[10px] text-muted">{gift.prep}</span>
          <strong className="text-[18px] text-burgundy">{peso(gift.price)}</strong>
        </div>
        <Link
          href={detailHref}
          className={`${textButtonClass} mt-[17px] text-[12px] no-underline`}
          onClick={onClick}
        >
          View gift <ArrowIcon />
        </Link>
      </div>
    </article>
  );
}
