"use client";

import { useRouter } from "next/navigation";
import { GIFTS } from "@/mock/gifts";
import { GiftCard } from "@/components/ui/GiftCard";

export function FeaturedGiftsSection() {
  const router = useRouter();

  return (
    <section className="featured-section">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Curated nearby</span>
          <h2>Small gifts, big feeling</h2>
        </div>
        <p>Sample catalog from fictional local shops</p>
      </div>
      <div className="gift-grid">
        {GIFTS.slice(0, 3).map((gift) => (
          <GiftCard key={gift.id} gift={gift} onAdd={() => router.push("/app/recommendations")} />
        ))}
      </div>
    </section>
  );
}
