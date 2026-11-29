"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, type CatalogSummary } from "@/lib/api/client";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { Brand } from "@/components/ui/Brand";

export function LocalImpactSection() {
  const router = useRouter();
  const [vendorCount, setVendorCount] = useState<number | null>(null);

  useEffect(() => {
    void apiFetch<CatalogSummary>("/v1/catalog/summary")
      .then((res) => setVendorCount(res.vendor_count))
      .catch(() => setVendorCount(null));
  }, []);

  return (
    <section
      className="mx-auto grid max-w-[1240px] grid-cols-[1fr_430px] items-center gap-[90px] px-8 py-[100px] max-tablet:grid-cols-1 max-mobile:gap-[35px] max-mobile:px-[22px] max-mobile:py-[65px]"
      id="local"
    >
      <div>
        <span className={eyebrowClass()}>Made for the city</span>
        <h2 className="mb-[13px] font-serif text-[52px] font-normal tracking-[-0.035em] max-mobile:text-[41px]">
          Good gifts. Local hands.
        </h2>
        <p className="max-w-[600px] leading-[1.7] text-muted">
          ZIPPO helps neighborhood makers and shops meet thoughtful buyers while keeping delivery
          expectations clear.
        </p>
        <div className="mt-[35px] flex gap-10 max-mobile:gap-5">
          <span className="flex flex-col text-[10px] text-muted">
            <strong className="font-serif text-[31px] font-normal text-burgundy">
              {vendorCount ?? "—"}
            </strong>{" "}
            local shops
          </span>
          <span className="flex flex-col text-[10px] text-muted">
            <strong className="font-serif text-[31px] font-normal text-burgundy">3</strong> curated
            picks
          </span>
          <span className="flex flex-col text-[10px] text-muted">
            <strong className="font-serif text-[31px] font-normal text-burgundy">1</strong> easy
            checkout
          </span>
        </div>
      </div>
      <div className="flex min-h-[260px] flex-col items-start justify-between rounded-[18px] bg-burgundy p-[42px] text-white shadow-[20px_20px_0_var(--color-rose)] max-tablet:max-w-[500px] max-mobile:p-[30px] max-mobile:shadow-[10px_10px_0_var(--color-rose)]">
        <Brand light />
        <p className="my-[25px] font-serif text-[27px] text-white">Grow with ZIPPO.</p>
        <div className="flex flex-col items-start gap-4">
          <button
            className={buttonClass({ variant: "white" })}
            onClick={() => router.push("/vendor/dashboard")}
          >
            Open Vendor Centre
          </button>
          <button
            className="inline-flex items-center gap-2 border-0 bg-transparent p-0 text-[11px] font-bold text-white"
            onClick={() => router.push("/rider/dashboard")}
          >
            Go to Rider Portal <ArrowIcon />
          </button>
        </div>
      </div>
    </section>
  );
}
