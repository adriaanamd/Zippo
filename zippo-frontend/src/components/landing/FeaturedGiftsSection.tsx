"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import { apiFetch, mapBackendProduct, type BackendProduct } from "@/lib/api/client";
import { eyebrowClass, sectionHeadingClass } from "@/lib/styles/primitives";
import { GiftCard } from "@/components/ui/GiftCard";

export function FeaturedGiftsSection() {
  const router = useRouter();
  const [gifts, setGifts] = useState<Gift[]>([]);

  useEffect(() => {
    void apiFetch<BackendProduct[]>("/v1/products?budget_max_centavos=100000")
      .then((products) => setGifts(products.slice(0, 3).map(mapBackendProduct)))
      .catch(() => setGifts([]));
  }, []);

  return (
    <section className="bg-warm px-[max(32px,calc((100vw-1176px)/2))] py-[90px] max-mobile:px-5 max-mobile:py-[60px]">
      <div className={sectionHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Curated nearby</span>
          <h2 className="m-0 font-serif text-[38px] font-normal">Small gifts, big feeling</h2>
        </div>
        <p className="m-0 text-[12px] text-muted">Live catalog from local shops</p>
      </div>
      <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
        {gifts.map((gift) => (
          <GiftCard key={gift.id} gift={gift} onAdd={() => router.push("/app/recommendations")} />
        ))}
      </div>
    </section>
  );
}
