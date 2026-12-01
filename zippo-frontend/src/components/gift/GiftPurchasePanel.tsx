"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { DELIVERY_FEE, SERVICE_FEE } from "@/lib/pricing/orderTotals";
import { useCart } from "@/providers/CartProvider";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { useSavedGifts } from "@/providers/SavedGiftsProvider";
import { buttonClass, panelClass, plainLinkClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { HeartIcon } from "@/components/icons/HeartIcon";
import { CartReplaceModal } from "@/components/ui/CartReplaceModal";
import { QuantityStepper } from "@/components/ui/QuantityStepper";

type PendingCartAction = {
  mode: "cart" | "buy";
  existingGift: Gift;
};

type GiftPurchasePanelProps = {
  gift: Gift;
  vendorArea?: string;
};

/** Shopee-style product purchase box with quantity, Add to Cart, Buy Now, and Save controls. */
export function GiftPurchasePanel({ gift, vendorArea }: GiftPurchasePanelProps) {
  const router = useRouter();
  const { cart, quantity: cartQuantity, addToCart, buyNow } = useCart();
  const { activeRequest } = useGiftSession();
  const { isSaved, toggleSave } = useSavedGifts();
  const [selectedQty, setSelectedQty] = useState(1);
  const [justAdded, setJustAdded] = useState(false);
  const [pendingAction, setPendingAction] = useState<PendingCartAction | null>(null);

  const saved = isSaved(gift.id);
  const inCart = cart?.id === gift.id;
  const stockKnown = typeof gift.stockQty === "number";
  const isOutOfStock = gift.isActive === false || (stockKnown && gift.stockQty === 0);
  const isLowStock = stockKnown && (gift.stockQty ?? 0) > 0 && (gift.stockQty ?? 0) <= 5;

  const handleAddToCart = () => {
    const res = addToCart(gift, selectedQty);
    if (res.status === "conflict") {
      setPendingAction({ mode: "cart", existingGift: res.existing });
      return;
    }
    setJustAdded(true);
  };

  const handleBuyNow = () => {
    const res = buyNow(gift, selectedQty);
    if (res.status === "conflict") {
      setPendingAction({ mode: "buy", existingGift: res.existing });
    }
  };

  const handleConfirmReplace = () => {
    if (!pendingAction) return;
    if (pendingAction.mode === "buy") {
      buyNow(gift, selectedQty, { replace: true });
    } else {
      addToCart(gift, selectedQty, { replace: true });
      setJustAdded(true);
    }
    setPendingAction(null);
  };

  return (
    <>
      <section className={panelClass}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-[11px] font-extrabold uppercase tracking-[0.12em] text-burgundy">
            {gift.shop}
            {vendorArea ? ` · ${vendorArea}` : ""}
          </span>
          <span
            className={`rounded-full px-2.5 py-1 text-[10px] font-bold ${
              isOutOfStock
                ? "bg-[#fde8ea] text-crimson"
                : isLowStock
                  ? "bg-[#fef4e3] text-ochre"
                  : "bg-[#eaf5ef] text-forest"
            }`}
          >
            {isOutOfStock
              ? "Unavailable"
              : stockKnown
                ? isLowStock
                  ? `Only ${gift.stockQty} left`
                  : `${gift.stockQty} in stock`
                : "Available"}
          </span>
        </div>

        <h1 className="mt-2 font-serif text-[38px] font-normal leading-[1.08] tracking-[-0.02em] max-mobile:text-[30px]">
          {gift.name}
        </h1>
        <p className="mt-2.5 text-[13px] leading-[1.65] text-muted">{gift.reason}</p>

        <div className="mt-5 flex flex-wrap items-baseline justify-between gap-3 rounded-[12px] border border-line bg-warm px-4 py-3.5">
          <div>
            <span className="block text-[10px] font-bold uppercase tracking-[0.08em] text-muted">
              Gift price
            </span>
            <strong className="font-serif text-[32px] font-normal text-burgundy">
              {peso(gift.price)}
            </strong>
          </div>
          <div className="text-right">
            <span className="block text-[11px] font-semibold text-ink">{gift.prep}</span>
            <span className="text-[10px] text-muted">Prepared fresh to order</span>
          </div>
        </div>

        <div className="mt-4 space-y-2 rounded-[12px] border border-line bg-white p-4 text-[11px]">
          <div className="flex items-start justify-between gap-3">
            <div>
              <strong className="block text-ink">Scheduled local delivery</strong>
              <span className="text-muted">
                {activeRequest.slot} · {activeRequest.area}, Olongapo City
              </span>
            </div>
            <button
              type="button"
              className={`${plainLinkClass} shrink-0 py-0 text-[11px]`}
              onClick={() => router.push("/app/gift")}
            >
              Change slot
            </button>
          </div>
          <div className="border-t border-line pt-2 text-muted">
            <strong className="text-ink">Cash on delivery only</strong> · Delivery est.{" "}
            {peso(DELIVERY_FEE)} + {peso(SERVICE_FEE)} service fee confirmed at checkout.
          </div>
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="text-[12px] font-bold text-ink">Quantity</span>
            <QuantityStepper
              value={selectedQty}
              max={gift.stockQty}
              disabled={isOutOfStock}
              onChange={setSelectedQty}
            />
          </div>
          {selectedQty > 1 && (
            <span className="text-[12px] text-muted">
              Subtotal: <strong className="text-ink">{peso(gift.price * selectedQty)}</strong>
            </span>
          )}
        </div>

        {inCart && (
          <div className="mt-4 flex items-center justify-between rounded-[10px] border border-[#f2c9cd] bg-rose px-3.5 py-2.5 text-[11px]">
            <span className="flex items-center gap-1.5 font-semibold text-burgundy">
              <CheckIcon /> Already in your cart (×{cartQuantity})
            </span>
            <button
              type="button"
              className={`${plainLinkClass} py-0 text-[11px]`}
              onClick={() => router.push("/cart")}
            >
              View cart →
            </button>
          </div>
        )}

        <div className="mt-6 grid grid-cols-2 gap-3 max-mobile:grid-cols-1">
          <button
            type="button"
            disabled={isOutOfStock}
            className={buttonClass({ variant: "secondary", size: "large", full: true })}
            onClick={handleAddToCart}
          >
            {justAdded ? "Added to cart" : "Add to cart"}
          </button>
          <button
            type="button"
            disabled={isOutOfStock}
            className={buttonClass({ variant: "primary", size: "large", full: true })}
            onClick={handleBuyNow}
          >
            Buy now <ArrowIcon />
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => toggleSave(gift)}
            className="inline-flex items-center gap-1.5 border-0 bg-transparent p-1 text-[11px] font-semibold text-muted hover:text-burgundy"
          >
            <HeartIcon filled={saved} />
            {saved ? "Saved for later" : "Not ready yet? Save for later"}
          </button>
          {(justAdded || inCart) && (
            <button
              type="button"
              onClick={() => router.push("/cart")}
              className={`${plainLinkClass} text-[11px]`}
            >
              Proceed to cart ({cartQuantity}) →
            </button>
          )}
        </div>
      </section>

      {pendingAction && (
        <CartReplaceModal
          existingGift={pendingAction.existingGift}
          nextGift={gift}
          actionLabel={pendingAction.mode === "buy" ? "Replace & buy now" : "Replace & add to cart"}
          onCancel={() => setPendingAction(null)}
          onConfirm={handleConfirmReplace}
          onViewCart={() => {
            setPendingAction(null);
            router.push("/cart");
          }}
        />
      )}
    </>
  );
}
