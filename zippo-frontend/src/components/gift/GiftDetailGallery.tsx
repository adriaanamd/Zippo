"use client";

import type { Gift } from "@/types/gift";
import { resolveMediaUrl } from "@/lib/api/client";
import { useSavedGifts } from "@/providers/SavedGiftsProvider";
import { HeartIcon } from "@/components/icons/HeartIcon";

const TONE_BG: Record<string, string> = {
  cream: "bg-[#f2ece4]",
  cocoa: "bg-[#e7d8d0]",
  sage: "bg-[#e1e8df]",
  red: "bg-[#ecd7d9]",
  gold: "bg-[#efe4ca]",
  blush: "bg-[#f8e6e8]",
};

type GiftDetailGalleryProps = {
  gift: Gift;
};

/** Large product visual card with category/tier badges and wishlist toggle. */
export function GiftDetailGallery({ gift }: GiftDetailGalleryProps) {
  const { isSaved, toggleSave } = useSavedGifts();
  const saved = isSaved(gift.id);
  const toneClass = TONE_BG[gift.tone] ?? "bg-[#f8e6e8]";

  return (
    <div className="overflow-hidden rounded-[18px] border border-line bg-white shadow-[0_6px_24px_rgba(50,20,20,0.05)]">
      <div
        className={`relative grid h-[400px] place-items-center overflow-hidden max-mobile:h-[290px] ${toneClass}`}
      >
        {gift.imageUrl ? (
          <>
            <img
              src={resolveMediaUrl(gift.imageUrl) ?? gift.imageUrl}
              alt={gift.name}
              className="absolute inset-0 h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/25 via-transparent to-black/10" />
          </>
        ) : (
          <div className="relative h-[118px] w-[164px] rounded-[8px_8px_16px_16px] bg-burgundy shadow-[0_22px_36px_rgba(80,20,25,0.22)] before:absolute before:left-[74px] before:h-full before:w-4 before:bg-[#f6dfc8] before:content-[''] after:absolute after:-left-2 after:-top-[12px] after:h-4 after:w-[180px] after:rounded-[5px] after:bg-[#a9212e] after:content-['']">
            <span className="before:absolute before:-top-[50px] before:left-[34px] before:h-8 before:w-[52px] before:rotate-[20deg] before:rounded-[50%_50%_0_50%] before:border-[10px] before:border-[#f6dfc8] before:content-[''] after:absolute after:-top-[50px] after:left-[84px] after:h-8 after:w-[52px] after:-scale-x-100 after:rotate-[20deg] after:rounded-[50%_50%_0_50%] after:border-[10px] after:border-[#f6dfc8] after:content-['']" />
          </div>
        )}

        <div className="absolute left-4 top-4 flex flex-wrap gap-2">
          <span className="rounded-full bg-white/95 px-3 py-1.5 text-[10px] font-extrabold uppercase tracking-[0.08em] text-burgundy shadow-sm">
            {gift.category}
          </span>
          {gift.tier && (
            <span className="rounded-full bg-ink/75 px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.08em] text-white">
              {gift.tier}
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={() => toggleSave(gift)}
          aria-pressed={saved}
          aria-label={saved ? "Remove from saved gifts" : "Save gift for later"}
          className={`absolute right-4 top-4 inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[11px] font-bold shadow-sm transition ${
            saved
              ? "border-burgundy bg-burgundy text-white"
              : "border-line bg-white/95 text-ink hover:border-burgundy hover:text-burgundy"
          }`}
        >
          <HeartIcon filled={saved} />
          {saved ? "Saved" : "Save"}
        </button>
      </div>
    </div>
  );
}
