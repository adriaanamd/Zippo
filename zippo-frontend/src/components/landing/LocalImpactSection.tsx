"use client";

import { useRouter } from "next/navigation";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { Brand } from "@/components/ui/Brand";

export function LocalImpactSection() {
  const router = useRouter();

  return (
    <section className="local-section" id="local">
      <div>
        <span className="eyebrow">Made for the city</span>
        <h2>Good gifts. Local hands.</h2>
        <p>
          ZIPPO helps neighborhood makers and shops meet thoughtful buyers while keeping delivery
          expectations clear.
        </p>
        <div className="local-stats">
          <span>
            <strong>10</strong> sample shops
          </span>
          <span>
            <strong>3</strong> curated picks
          </span>
          <span>
            <strong>1</strong> easy checkout
          </span>
        </div>
      </div>
      <div className="local-card">
        <Brand light />
        <p>Grow with ZIPPO.</p>
        <div className="partner-actions">
          <button className="button white" onClick={() => router.push("/vendor/dashboard")}>
            Open Vendor Centre
          </button>
          <button className="partner-link" onClick={() => router.push("/rider/dashboard")}>
            Go to Rider Portal <ArrowIcon />
          </button>
        </div>
      </div>
    </section>
  );
}
