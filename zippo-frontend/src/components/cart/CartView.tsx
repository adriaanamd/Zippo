"use client";

import { useRouter } from "next/navigation";
import { peso } from "@/lib/format/currency";
import { useCart } from "@/providers/CartProvider";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import {
  checkRowClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  panelClass,
  plainLinkClass,
} from "@/lib/styles/primitives";
import { EmptyState } from "@/components/ui/EmptyState";
import { GiftVisual } from "@/components/ui/GiftVisual";
import { OrderSummaryCard } from "@/components/ui/OrderSummaryCard";

export function CartView() {
  const router = useRouter();
  const { cart } = useCart();
  const { giftNote, hideSenderName, setGiftNote, setHideSenderName } = useGiftSession();

  if (!cart) {
    return (
      <EmptyState
        title="Your gift cart is empty"
        copy="Browse budget-safe gifts from local Olongapo shops."
        action="Browse gifts"
        onAction={() => router.push("/app/recommendations")}
      />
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
            <GiftVisual tone={cart.tone} variant="mini" />
            <div>
              <span className="text-[9px] font-extrabold uppercase text-burgundy">{cart.shop}</span>
              <h2 className="my-[5px] text-[23px]">{cart.name}</h2>
              <p className="m-0 text-[10px] text-muted">{cart.prep}</p>
              <button
                className={plainLinkClass}
                onClick={() => router.push("/app/recommendations")}
              >
                Change gift
              </button>
            </div>
            <strong className="max-mobile:col-start-2">{peso(cart.price)}</strong>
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
          action="Continue to COD checkout"
          onAction={() => router.push("/checkout")}
        />
      </div>
    </div>
  );
}
