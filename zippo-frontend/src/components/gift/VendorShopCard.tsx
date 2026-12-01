"use client";

import Link from "next/link";
import type { BackendVendor } from "@/lib/api/client";
import { buttonClass, dataCardClass } from "@/lib/styles/primitives";

type VendorShopCardProps = {
  shopName: string;
  vendor: BackendVendor | null;
};

/** Shopee-style shop profile strip showing local vendor details and reliability. */
export function VendorShopCard({ shopName, vendor }: VendorShopCardProps) {
  const displayName = vendor?.shop_name || shopName;
  const initials = displayName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
  const reliabilityPct = vendor ? `${Math.round(vendor.reliability_score * 100)}%` : "Verified";

  return (
    <section className={dataCardClass}>
      <div className="flex flex-wrap items-center justify-between gap-5">
        <div className="flex items-center gap-4">
          <div className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-rose font-serif text-[20px] text-burgundy">
            {initials || "Z"}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-serif text-[22px] font-normal">{displayName}</h2>
              {vendor?.is_local !== false && (
                <span className="rounded-full bg-[#eaf5ef] px-2.5 py-0.5 text-[10px] font-bold text-forest">
                  Local Olongapo shop
                </span>
              )}
            </div>
            <p className="mt-1 text-[12px] text-muted">
              {vendor
                ? `${vendor.area} · ${vendor.address_line}`
                : "Local partner vendor in Olongapo City"}
            </p>
            {vendor?.description && (
              <p className="mt-1.5 max-w-[600px] text-[12px] leading-[1.55] text-[#4c4c4c]">
                {vendor.description}
              </p>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-6">
          <div className="flex gap-5 text-[11px]">
            <div>
              <span className="block text-muted">Reliability</span>
              <strong className="text-[14px] text-ink">{reliabilityPct}</strong>
            </div>
            {vendor && (
              <div>
                <span className="block text-muted">Prep capacity</span>
                <strong className="text-[14px] text-ink">{vendor.hourly_capacity}/hr</strong>
              </div>
            )}
          </div>
          <Link
            href={
              vendor
                ? `/app/recommendations?vendor=${encodeURIComponent(vendor.id)}`
                : "/app/recommendations"
            }
            className={`${buttonClass({ variant: "secondary", size: "small" })} no-underline`}
          >
            Browse shop gifts
          </Link>
        </div>
      </div>
    </section>
  );
}
