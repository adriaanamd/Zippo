"use client";

import { useRouter } from "next/navigation";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function HeroSection() {
  const router = useRouter();

  return (
    <section className="hero">
      <div className="hero-copy">
        <div className="eyebrow">Local gifting, made thoughtful</div>
        <h1>
          Find the perfect gift.
          <br />
          <em>We’ll handle the rest.</em>
        </h1>
        <p>
          Thoughtful gifts from local shops, matched to your budget and delivered right on time in
          Olongapo City.
        </p>
        <div className="hero-actions">
          <button className="button large" onClick={() => router.push("/app/gift")}>
            Find my gift <ArrowIcon />
          </button>
          <button
            className="button secondary large"
            onClick={() => router.push("/app/recommendations")}
          >
            Browse gifts
          </button>
        </div>
        <div className="trust-row">
          <span>
            <CheckIcon /> Budget-safe picks
          </span>
          <span>
            <CheckIcon /> Local shops
          </span>
          <span>
            <CheckIcon /> Cash on delivery
          </span>
        </div>
      </div>
      <div className="hero-image">
        <img
          src="/gift-editorial.png"
          alt="A curated gift box, flowers, chocolates and celebration cake"
        />
        <div className="floating-card">
          <span>Delivering in</span>
          <strong>Olongapo City</strong>
          <small>Scheduled delivery slots</small>
        </div>
      </div>
    </section>
  );
}
