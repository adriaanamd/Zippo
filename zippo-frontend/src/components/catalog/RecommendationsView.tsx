"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Gift, GiftCategory } from "@/types/gift";
import { GIFT_CATEGORIES } from "@/lib/constants/zippo";
import { ApiClientError, apiFetch, mapBackendProduct, type BackendProduct } from "@/lib/api/client";
import { useCart } from "@/providers/CartProvider";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { buttonClass, eyebrowClass, sectionHeadingClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { GiftCard } from "@/components/ui/GiftCard";

export function RecommendationsView() {
  const router = useRouter();
  const { addToCart } = useCart();
  const { activeRequest, topPicks, submitGiftRequest } = useGiftSession();
  const [category, setCategory] = useState<GiftCategory>("All");
  const [catalog, setCatalog] = useState<Gift[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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
  const filtered =
    category === "All" ? catalog : catalog.filter((g) => g.category === category);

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
                : "Live M1 filter + M2 fairness ranking from ZIPPO API."}
          </span>
        </div>
      </div>
      <section className="mx-auto max-w-[1240px] px-8 py-[90px] max-mobile:px-5 max-mobile:py-[60px]">
        <div className={sectionHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Recommended for your moment</span>
            <h2 className="m-0 font-serif text-[38px] font-normal">Your best matches</h2>
          </div>
          <p className="m-0 text-[12px] text-muted">
            Ranked across diverse local Olongapo shops
          </p>
        </div>
        <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
          {curatedTop3.map((gift, i) => (
            <GiftCard gift={gift} key={gift.id} rank={i + 1} onAdd={addToCart} />
          ))}
        </div>
      </section>
      <section className="mx-auto max-w-[1240px] px-8 pb-[90px] pt-[35px] max-mobile:px-5 max-mobile:py-[60px]">
        <div className={sectionHeadingClass}>
          <div>
            <span className={eyebrowClass()}>More within budget</span>
            <h2 className="m-0 font-serif text-[38px] font-normal">Browse all eligible gifts</h2>
          </div>
        </div>
        <div className="mb-7 flex flex-wrap gap-2">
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
        </div>
        <div className="grid grid-cols-3 gap-[22px] max-mobile:flex max-mobile:snap-x max-mobile:snap-mandatory max-mobile:overflow-x-auto max-mobile:pb-2.5">
          {filtered.map((gift) => (
            <GiftCard gift={gift} key={gift.id} onAdd={addToCart} />
          ))}
        </div>
      </section>
    </div>
  );
}
