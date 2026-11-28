"use client";

import { useRouter } from "next/navigation";
import { LANDING_OCCASIONS } from "@/mock/gifts";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

export function OccasionsSection() {
  const router = useRouter();

  return (
    <section className="occasion-section" id="gifts">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Start with the moment</span>
          <h2>What are we celebrating?</h2>
        </div>
        <button className="text-button" onClick={() => router.push("/app/gift")}>
          See all occasions <ArrowIcon />
        </button>
      </div>
      <div className="occasion-grid">
        {LANDING_OCCASIONS.map((item, index) => (
          <button onClick={() => router.push("/app/gift")} className="occasion-card" key={item}>
            <span className={`occasion-art art-${index + 1}`}>
              <i />
            </span>
            <strong>{item}</strong>
            <small>Find a thoughtful match</small>
          </button>
        ))}
      </div>
    </section>
  );
}
