"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { useCart } from "@/providers/CartProvider";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { useNotice } from "@/providers/NoticeProvider";
import { useSavedGifts } from "@/providers/SavedGiftsProvider";
import {
  buttonClass,
  checkRowClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  panelClass,
  plainLinkClass,
} from "@/lib/styles/primitives";
import { CartReplaceModal } from "@/components/ui/CartReplaceModal";
import { EmptyState } from "@/components/ui/EmptyState";
import { GiftVisual } from "@/components/ui/GiftVisual";
import { OrderSummaryCard } from "@/components/ui/OrderSummaryCard";
import { QuantityStepper } from "@/components/ui/QuantityStepper";

export function CartView() {
  const router = useRouter();
  const { cart, quantity, addToCart, updateQuantity, clearCart } = useCart();
  const { giftNote, hideSenderName, setGiftNote, setHideSenderName } = useGiftSession();
  const { showNotice } = useNotice();
  const { savedGifts, removeSaved } = useSavedGifts();
  const [pendingGift, setPendingGift] = useState<Gift | null>(null);

  const handleMoveSavedToCart = (gift: Gift) => {
    const res = addToCart(gift, 1);
    if (res.status === "conflict") {
      setPendingGift(gift);
      return;
    }
    removeSaved(gift.id);
  };

  const savedSection = savedGifts.length > 0 && (
    <section className="mt-10">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <span className={eyebrowClass()}>Saved for later</span>
          <h2 className="font-serif text-[28px] font-normal">Gifts you bookmarked</h2>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-4 max-mobile:grid-cols-1">
        {savedGifts.map((item) => (
          <div
            key={item.id}
            className={`${dataCardClass} flex items-center justify-between gap-4`}
          >
            <div className="flex min-w-0 items-center gap-3.5">
              <Link href={`/app/gifts/${item.id}`} className="w-20 shrink-0 no-underline">
                <GiftVisual tone={item.tone} imageUrl={item.imageUrl} variant="mini" />
              </Link>
              <div className="min-w-0">
                <span className="block text-[9px] font-extrabold uppercase text-burgundy">
                  {item.shop}
                </span>
                <Link
                  href={`/app/gifts/${item.id}`}
                  className="block truncate font-serif text-[18px] text-ink no-underline hover:text-burgundy"
                >
                  {item.name}
                </Link>
                <strong className="text-[13px] text-burgundy">{peso(item.price)}</strong>
              </div>
            </div>
            <div className="flex shrink-0 flex-col items-end gap-1.5">
              <button
                type="button"
                className={buttonClass({ variant: "secondary", size: "compact" })}
                onClick={() => handleMoveSavedToCart(item)}
              >
                Add to cart
              </button>
              <button
                type="button"
                className={`${plainLinkClass} py-0 text-[10px] text-muted`}
                onClick={() => removeSaved(item.id)}
              >
                Remove
              </button>
            </div>
          </div>
        ))}
      </div>
    </section>
  );

  if (!cart) {
    return (
      <div className="mx-auto max-w-[1060px] px-7 pb-[100px] max-mobile:px-[15px]">
        <EmptyState
          title="Your gift cart is empty"
          copy="Browse budget-safe gifts from local Olongapo shops and inspect details before adding to cart."
          action="Browse gifts"
          onAction={() => router.push("/app/recommendations")}
        />
        {savedSection}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mx-auto mb-9 max-w-[670px] text-center">
        <span className={eyebrowClass()}>One-shop cart</span>
        <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
          Your gift is almost ready
        </h1>
        <p className="text-[12px] leading-[1.7] text-muted">
          Orders contain items from one vendor to keep preparation and delivery reliable.
        </p>
      </div>
      <div className="grid grid-cols-[1fr_330px] items-start gap-[25px] max-mobile:grid-cols-1">
        <section className={panelClass}>
          <div className="grid grid-cols-[115px_1fr_auto] items-center gap-5 border-b border-line pb-7 max-mobile:grid-cols-[80px_1fr]">
            <Link href={`/app/gifts/${cart.id}`} className="block no-underline">
              <GiftVisual tone={cart.tone} imageUrl={cart.imageUrl} variant="mini" />
            </Link>
            <div>
              <span className="text-[9px] font-extrabold uppercase text-burgundy">{cart.shop}</span>
              <h2 className="my-[5px] text-[23px]">
                <Link href={`/app/gifts/${cart.id}`} className="text-inherit no-underline hover:text-burgundy">
                  {cart.name}
                </Link>
              </h2>
              <p className="m-0 text-[10px] text-muted">{cart.prep}</p>
              <div className="mt-3 flex flex-wrap items-center gap-4">
                <QuantityStepper
                  value={quantity}
                  max={cart.stockQty}
                  onChange={updateQuantity}
                />
                <Link
                  href={`/app/gifts/${cart.id}`}
                  className={`${plainLinkClass} py-0 text-[11px]`}
                >
                  View gift
                </Link>
                <button
                  type="button"
                  className={`${plainLinkClass} py-0 text-[11px]`}
                  onClick={() => router.push("/app/recommendations")}
                >
                  Change gift
                </button>
                <button
                  type="button"
                  className={`${plainLinkClass} py-0 text-[11px] text-muted`}
                  onClick={() => {
                    clearCart();
                    showNotice("Removed gift from your cart.");
                  }}
                >
                  Remove
                </button>
              </div>
            </div>
            <div className="text-right max-mobile:col-start-2 max-mobile:text-left">
              <strong className="block">{peso(cart.price * quantity)}</strong>
              {quantity > 1 && (
                <span className="text-[10px] text-muted">{peso(cart.price)} each</span>
              )}
            </div>
          </div>
          <label className={fieldLabelClass}>
            Gift note <small className="font-normal text-muted">Optional, max 300 characters</small>
            <textarea
              className={`${fieldInputClass} min-h-[100px]`}
              maxLength={300}
              value={giftNote}
              onChange={(e) => setGiftNote(e.target.value)}
              placeholder="Write a short message for the recipient..."
            />
          </label>
          <label className={checkRowClass}>
            <input
              type="checkbox"
              checked={hideSenderName}
              onChange={(e) => setHideSenderName(e.target.checked)}
            />{" "}
            Hide my name on the gift card
          </label>
        </section>
        <OrderSummaryCard
          gift={cart}
          quantity={quantity}
          action="Continue to COD checkout"
          onAction={() => router.push("/checkout")}
        />
      </div>

      {savedSection}

      {pendingGift && (
        <CartReplaceModal
          existingGift={cart}
          nextGift={pendingGift}
          actionLabel="Replace cart"
          onCancel={() => setPendingGift(null)}
          onConfirm={() => {
            addToCart(pendingGift, 1, { replace: true });
            removeSaved(pendingGift.id);
            setPendingGift(null);
          }}
        />
      )}
    </div>
  );
}
