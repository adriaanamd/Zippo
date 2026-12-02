"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import type { Gift, GiftCategory } from "@/types/gift";
import { GIFT_CATEGORIES } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch, mapBackendProduct, type BackendProduct } from "@/lib/api/client";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { useSavedGifts } from "@/providers/SavedGiftsProvider";
import {
  buttonClass,
  eyebrowClass,
  plainLinkClass,
  searchInputClass,
  sectionHeadingClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { GiftCard } from "@/components/ui/GiftCard";

type SortMode = "recommended" | "price-asc" | "price-desc" | "prep-asc";

export function RecommendationsView() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { activeRequest, topPicks, submitGiftRequest } = useGiftSession();
  const { savedGifts } = useSavedGifts();

  const initialCategory = searchParams.get("category");
  const vendorParam = searchParams.get("vendor");

  const [category, setCategory] = useState<GiftCategory | "Saved">(
    initialCategory && GIFT_CATEGORIES.includes(initialCategory as GiftCategory)
      ? (initialCategory as GiftCategory)
      : "All",
  );
  const [vendorFilter, setVendorFilter] = useState<string | null>(vendorParam);
  const [searchQuery, setSearchQuery] = useState("");
  const [sortMode, setSortMode] = useState<SortMode>("recommended");
  const [catalog, setCatalog] = useState<Gift[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setVendorFilter(vendorParam);
  }, [vendorParam]);

  useEffect(() => {
    if (initialCategory && GIFT_CATEGORIES.includes(initialCategory as GiftCategory)) {
      setCategory(initialCategory as GiftCategory);
    }
  }, [initialCategory]);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const products = await apiFetch<BackendProduct[]>(
          `/v1/products?budget_max_centavos=${Math.round(activeRequest.budget * 100)}`,
        );
        if (active) {
          setCatalog(products.map(mapBackendProduct));
        }
        if (active && topPicks.length === 0) {
          await submitGiftRequest({
            occasion: activeRequest.occasion,
            relationship: activeRequest.relationship,
            budget: activeRequest.budget,
            area: activeRequest.area,
            slot: activeRequest.slot,
          });
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof ApiClientError
              ? err.message
              : "Unable to load recommendations from the ZIPPO API.",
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
  }, [
    activeRequest.area,
    activeRequest.budget,
    activeRequest.occasion,
    activeRequest.relationship,
    activeRequest.slot,
    submitGiftRequest,
    topPicks.length,
  ]);

  const curatedTop3 = topPicks.length > 0 ? topPicks : catalog.slice(0, 3);

  const vendorName = useMemo(() => {
    if (!vendorFilter) return null;
    return catalog.find((item) => item.vendorId === vendorFilter)?.shop ?? null;
  }, [catalog, vendorFilter]);

  const filtered = useMemo(() => {
    const source = category === "Saved" ? savedGifts : catalog;
    const query = searchQuery.trim().toLowerCase();

    const matched = source.filter((item) => {
      if (category !== "All" && category !== "Saved" && item.category !== category) {
        return false;
      }
      if (vendorFilter && item.vendorId !== vendorFilter) {
        return false;
      }
      if (query) {
        const hay = `${item.name} ${item.shop} ${item.reason} ${item.category}`.toLowerCase();
        if (!hay.includes(query)) return false;
      }
      return true;
    });

    if (sortMode === "price-asc") {
      return [...matched].sort((a, b) => a.price - b.price);
    }
    if (sortMode === "price-desc") {
      return [...matched].sort((a, b) => b.price - a.price);
    }
    if (sortMode === "prep-asc") {
      return [...matched].sort((a, b) => (a.leadTimeMinutes ?? 999) - (b.leadTimeMinutes ?? 999));
    }
    return matched;
  }, [catalog, category, savedGifts, searchQuery, sortMode, vendorFilter]);

  const resetFilters = () => {
    setCategory("All");
    setVendorFilter(null);
    setSearchQuery("");
    setSortMode("recommended");
    if (vendorParam || initialCategory) {
      router.replace("/app/recommendations");
    }
  };

  const trackRecommendationClick = (productId: string) => {
    if (!activeRequest.runId) return;
    void apiFetch<void>("/v1/recommendations/click", {
      method: "POST",
      body: JSON.stringify({ run_id: activeRequest.runId, product_id: productId }),
    }).catch(() => {
      // Recommendation navigation should continue if telemetry is temporarily unavailable.
    });
  };

  return (
    <div>
      <section className="flex items-end justify-between bg-burgundy px-[max(32px,calc((100vw-1176px)/2))] py-[70px] text-white max-mobile:flex-col max-mobile:items-start max-mobile:px-[22px] max-mobile:pb-[45px] max-mobile:pt-[55px]">
        <div>
          <span className={eyebrowClass(true)}>Your curated shortlist</span>
          <h1 className="mb-[17px] font-serif text-[52px] font-normal leading-[1.03] tracking-[-0.035em] max-mobile:text-[40px]">
            Three thoughtful picks
            <br />
            for a {activeRequest.relationship.toLowerCase()}
          </h1>
          <p className="text-[12px] text-[#f3cdd1]">
            {activeRequest.occasion} · Under ₱{activeRequest.budget} · {activeRequest.area}
          </p>
        </div>
        <button
          className={buttonClass({ variant: "white" })}
          onClick={() => router.push("/app/gift")}
        >
          Edit my request
        </button>
      </section>
      <div className="relative z-[1] mx-auto -mt-[18px] flex max-w-[1176px] items-center gap-3 rounded-[11px] bg-white px-5 py-4 shadow-[0_8px_28px_rgba(50,20,20,0.13)] max-mobile:m-0 max-mobile:rounded-none [&_svg]:text-forest">
        <CheckIcon />
        <div className="flex flex-col text-[11px]">
          <strong>Every pick respects your ₱{activeRequest.budget} product budget.</strong>
          <span className="mt-0.5 text-muted">
            {error
              ? error
              : loading
                ? "Filtering eligible gifts and ranking across local shops…"
                : "Click any gift to inspect full details, allergen notes, and shop info before adding to cart."}
          </span>
        </div>
      </div>
      <section className="mx-auto max-w-[1240px] px-8 py-[90px] max-mobile:px-5 max-mobile:py-[60px]">
        <div className={sectionHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Recommended for your moment</span>
            <h2 className="m-0 font-serif text-[38px] font-normal">Your best matches</h2>
          </div>
          <p className="m-0 text-[12px] text-muted">Ranked across diverse local Olongapo shops</p>
        </div>
        <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
          {curatedTop3.map((gift, i) => (
            <GiftCard
              gift={gift}
              key={gift.id}
              rank={i + 1}
              onClick={() => trackRecommendationClick(gift.id)}
            />
          ))}
        </div>
      </section>
      <section className="mx-auto max-w-[1240px] px-8 pb-[90px] pt-[35px] max-mobile:px-5 max-mobile:py-[60px]">
        <div className={sectionHeadingClass}>
          <div>
            <span className={eyebrowClass()}>More within budget</span>
            <h2 className="m-0 font-serif text-[38px] font-normal">Browse all eligible gifts</h2>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search gift or shop…"
              aria-label="Search gifts or shops"
              className={`${searchInputClass} text-[12px]`}
            />
            <select
              value={sortMode}
              onChange={(e) => setSortMode(e.target.value as SortMode)}
              aria-label="Sort gifts"
              className="rounded-[8px] border border-line bg-white px-3 py-2.5 text-[11px] font-semibold text-ink"
            >
              <option value="recommended">Sort: Recommended</option>
              <option value="price-asc">Price: Low to high</option>
              <option value="price-desc">Price: High to low</option>
              <option value="prep-asc">Fastest prep</option>
            </select>
          </div>
        </div>

        <div className="mb-5 flex flex-wrap items-center gap-2">
          {GIFT_CATEGORIES.map((item) => (
            <button
              className={`rounded-full border px-[15px] py-[9px] text-[10px] font-bold ${
                category === item ? "border-burgundy bg-rose text-burgundy" : "border-line bg-white"
              }`}
              onClick={() => setCategory(item)}
              key={item}
            >
              {item}
            </button>
          ))}
          <button
            className={`rounded-full border px-[15px] py-[9px] text-[10px] font-bold ${
              category === "Saved"
                ? "border-burgundy bg-rose text-burgundy"
                : "border-line bg-white"
            }`}
            onClick={() => setCategory("Saved")}
          >
            Saved ({savedGifts.length})
          </button>
        </div>

        {vendorFilter && (
          <div className="mb-6 flex items-center justify-between rounded-[10px] border border-line bg-warm px-4 py-2.5 text-[11px]">
            <span>
              Filtering by shop: <strong>{vendorName ?? "Selected shop"}</strong>
            </span>
            <button
              type="button"
              className={`${plainLinkClass} py-0 text-[11px]`}
              onClick={() => {
                setVendorFilter(null);
                router.replace("/app/recommendations");
              }}
            >
              Show all shops
            </button>
          </div>
        )}

        {filtered.length === 0 ? (
          <div className="rounded-[14px] border border-line bg-white p-10 text-center">
            <p className="text-[13px] text-muted">
              {category === "Saved"
                ? "You haven't saved any gifts yet. Tap the heart icon on any gift to save it for later."
                : "No gifts match your current filters."}
            </p>
            <button
              type="button"
              onClick={resetFilters}
              className={`${plainLinkClass} mt-2 text-[12px]`}
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
            {filtered.map((gift) => (
              <GiftCard gift={gift} key={gift.id} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
