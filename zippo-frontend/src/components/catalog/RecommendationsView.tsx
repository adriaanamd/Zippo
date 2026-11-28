"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { GiftCategory } from "@/types/gift";
import { GIFTS, GIFT_CATEGORIES } from "@/mock/gifts";
import { useCart } from "@/providers/CartProvider";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { GiftCard } from "@/components/ui/GiftCard";

export function RecommendationsView() {
  const router = useRouter();
  const { addToCart } = useCart();
  const [category, setCategory] = useState<GiftCategory>("All");
  const filtered = category === "All" ? GIFTS : GIFTS.filter((g) => g.category === category);

  return (
    <div className="catalog-page">
      <section className="results-hero">
        <div>
          <span className="eyebrow light">Your curated shortlist</span>
          <h1>
            Three thoughtful picks
            <br />
            for a close friend
          </h1>
          <p>Birthday · Under ₱700 · Olongapo City</p>
        </div>
        <button className="button white" onClick={() => router.push("/app/gift")}>
          Edit my request
        </button>
      </section>
      <div className="results-note">
        <CheckIcon />
        <div>
          <strong>Every pick respects your ₱700 product budget.</strong>
          <span>
            Estimated fees are shown before checkout. Availability and delivery quotes are
            simulated.
          </span>
        </div>
      </div>
      <section className="recommend-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Recommended for your moment</span>
            <h2>Your best matches</h2>
          </div>
          <p>Available from different sample local shops</p>
        </div>
        <div className="gift-grid">
          {GIFTS.slice(0, 3).map((gift, i) => (
            <GiftCard gift={gift} key={gift.id} rank={i + 1} onAdd={addToCart} />
          ))}
        </div>
      </section>
      <section className="browse-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">More within budget</span>
            <h2>Browse all eligible gifts</h2>
          </div>
        </div>
        <div className="filter-row">
          {GIFT_CATEGORIES.map((item) => (
            <button
              className={category === item ? "selected" : ""}
              onClick={() => setCategory(item)}
              key={item}
            >
              {item}
            </button>
          ))}
        </div>
        <div className="gift-grid compact">
          {filtered.map((gift) => (
            <GiftCard gift={gift} key={gift.id} onAdd={addToCart} />
          ))}
        </div>
      </section>
    </div>
  );
}
