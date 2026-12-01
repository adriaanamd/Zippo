import Link from "next/link";
import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { eyebrowClass } from "@/lib/styles/primitives";
import { GiftVisual } from "@/components/ui/GiftVisual";

type ShopMoreGiftsSectionProps = {
  shopName: string;
  gifts: Gift[];
};

/** Shows other gifts from the same local vendor without adding anything to cart. */
export function ShopMoreGiftsSection({ shopName, gifts }: ShopMoreGiftsSectionProps) {
  if (gifts.length === 0) return null;

  return (
    <section>
      <div className="mb-6 flex items-end justify-between gap-4">
        <div>
          <span className={eyebrowClass()}>From the same shop</span>
          <h2 className="font-serif text-[30px] font-normal">More from {shopName}</h2>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-5 max-tablet:grid-cols-2 max-mobile:grid-cols-1">
        {gifts.slice(0, 3).map((item) => (
          <Link
            key={item.id}
            href={`/app/gifts/${item.id}`}
            className="group overflow-hidden rounded-[16px] border border-line bg-white no-underline text-inherit transition duration-200 hover:-translate-y-[3px] hover:shadow-[0_14px_30px_rgba(80,35,35,0.08)]"
          >
            <GiftVisual tone={item.tone} imageUrl={item.imageUrl} variant="thumb" />
            <div className="p-4">
              <h3 className="font-serif text-[20px] font-normal group-hover:text-burgundy">
                {item.name}
              </h3>
              <p className="mt-1 line-clamp-2 text-[11px] leading-[1.5] text-muted">
                {item.reason}
              </p>
              <div className="mt-3 flex items-center justify-between border-t border-line pt-2.5">
                <span className="text-[10px] text-muted">{item.prep}</span>
                <strong className="text-[15px] text-burgundy">{peso(item.price)}</strong>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
}
