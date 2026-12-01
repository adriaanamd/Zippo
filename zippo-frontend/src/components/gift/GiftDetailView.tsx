"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import {
  ApiClientError,
  apiFetch,
  mapBackendProduct,
  type BackendProduct,
  type BackendVendor,
} from "@/lib/api/client";
import { EmptyState } from "@/components/ui/EmptyState";
import { GiftDetailGallery } from "@/components/gift/GiftDetailGallery";
import { GiftDetailsSection } from "@/components/gift/GiftDetailsSection";
import { GiftPurchasePanel } from "@/components/gift/GiftPurchasePanel";
import { ShopMoreGiftsSection } from "@/components/gift/ShopMoreGiftsSection";
import { VendorShopCard } from "@/components/gift/VendorShopCard";

type GiftDetailViewProps = {
  productId: string;
};

/** Full product detail page (PDP) for inspecting a gift before deciding to add or buy. */
export function GiftDetailView({ productId }: GiftDetailViewProps) {
  const router = useRouter();
  const [gift, setGift] = useState<Gift | null>(null);
  const [vendor, setVendor] = useState<BackendVendor | null>(null);
  const [moreFromShop, setMoreFromShop] = useState<Gift[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      setVendor(null);
      setMoreFromShop([]);
      try {
        const prod = await apiFetch<BackendProduct>(
          `/v1/products/${encodeURIComponent(productId)}`,
        );
        if (!active) return;
        const mapped = mapBackendProduct(prod);
        setGift(mapped);

        const [vendorRes, shopProductsRes] = await Promise.allSettled([
          apiFetch<BackendVendor>(`/v1/vendors/${encodeURIComponent(prod.vendor_id)}`),
          apiFetch<BackendProduct[]>(
            `/v1/products?vendor_id=${encodeURIComponent(prod.vendor_id)}`,
          ),
        ]);
        if (!active) return;

        if (vendorRes.status === "fulfilled") {
          setVendor(vendorRes.value);
          if (!mapped.shop || mapped.shop === "Local Olongapo Shop") {
            setGift((prev) => (prev ? { ...prev, shop: vendorRes.value.shop_name } : prev));
          }
        }
        if (shopProductsRes.status === "fulfilled") {
          setMoreFromShop(
            shopProductsRes.value.filter((p) => p.id !== prod.id).map(mapBackendProduct),
          );
        }
      } catch (err) {
        if (active) {
          setGift(null);
          setError(
            err instanceof ApiClientError
              ? err.message
              : "We couldn't find this gift in the catalog.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [productId]);

  if (loading) {
    return (
      <div className="mx-auto max-w-[1160px] px-7 pb-[100px] pt-[46px] max-mobile:px-4">
        <div className="mb-6 h-4 w-56 animate-pulse rounded bg-[#eee8e7]" />
        <div className="grid grid-cols-[0.95fr_1.05fr] gap-8 max-tablet:grid-cols-1">
          <div className="h-[400px] animate-pulse rounded-[18px] bg-[#eee8e7]" />
          <div className="h-[400px] animate-pulse rounded-[18px] bg-[#eee8e7]" />
        </div>
      </div>
    );
  }

  if (error || !gift) {
    return (
      <EmptyState
        title="Gift not found"
        copy={error ?? "This gift may have been removed or is temporarily unavailable."}
        action="Browse gifts"
        onAction={() => router.push("/app/recommendations")}
      />
    );
  }

  return (
    <div className="mx-auto max-w-[1160px] space-y-8 px-7 pb-[100px] pt-[38px] max-mobile:px-4 max-mobile:pb-[80px] max-mobile:pt-[26px]">
      <nav
        aria-label="Breadcrumb"
        className="flex flex-wrap items-center gap-2 text-[11px] text-muted"
      >
        <Link
          href="/app/recommendations"
          className="font-semibold text-burgundy no-underline hover:underline"
        >
          Gifts
        </Link>
        <span aria-hidden="true">/</span>
        <Link
          href={`/app/recommendations?category=${encodeURIComponent(gift.category)}`}
          className="font-semibold text-muted no-underline hover:text-burgundy hover:underline"
        >
          {gift.category}
        </Link>
        <span aria-hidden="true">/</span>
        <span className="truncate font-semibold text-ink">{gift.name}</span>
      </nav>

      <div className="grid grid-cols-[0.95fr_1.05fr] items-start gap-8 max-tablet:grid-cols-1">
        <GiftDetailGallery gift={gift} />
        <GiftPurchasePanel gift={gift} vendorArea={vendor?.area} />
      </div>

      <VendorShopCard shopName={gift.shop} vendor={vendor} />

      <GiftDetailsSection gift={gift} />

      <ShopMoreGiftsSection shopName={vendor?.shop_name ?? gift.shop} gifts={moreFromShop} />
    </div>
  );
}
