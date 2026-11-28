"use client";

import { useRouter } from "next/navigation";
import { GIFTS } from "@/mock/gifts";
import { eyebrowClass, sectionHeadingClass } from "@/lib/styles/primitives";
import { GiftCard } from "@/components/ui/GiftCard";

export function FeaturedGiftsSection() {
  const router = useRouter();

  return (
    <section className="bg-warm px-[max(32px,calc((100vw-1176px)/2))] py-[90px] max-mobile:px-5 max-mobile:py-[60px]">
      <div className={sectionHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Curated nearby</span>
          <h2 className="m-0 font-serif text-[38px] font-normal">Small gifts, big feeling</h2>
        </div>
        <p className="m-0 text-[12px] text-muted">Sample catalog from fictional local shops</p>
      </div>
      <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
        {GIFTS.slice(0, 3).map((gift) => (
          <GiftCard key={gift.id} gift={gift} onAdd={() => router.push("/app/recommendations")} />
        ))}
      </div>
    </section>
  );
}
