"use client";

import type { Gift } from "@/types/gift";
import { buttonClass, plainLinkClass } from "@/lib/styles/primitives";

type CartReplaceModalProps = {
  existingGift: Gift;
  nextGift: Gift;
  actionLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
  onViewCart?: () => void;
};

/** Prompts the buyer before replacing their current one-shop cart selection. */
export function CartReplaceModal({
  existingGift,
  nextGift,
  actionLabel = "Replace cart",
  onConfirm,
  onCancel,
  onViewCart,
}: CartReplaceModalProps) {
  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-[#1f0b0b66] px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="replace-cart-title"
    >
      <div className="w-full max-w-[440px] rounded-[16px] border border-line bg-white p-7 shadow-[0_24px_60px_rgba(30,10,10,0.24)]">
        <span className="text-[10px] font-extrabold uppercase tracking-[0.14em] text-burgundy">
          One-shop cart
        </span>
        <h2
          id="replace-cart-title"
          className="mt-1.5 font-serif text-[28px] font-normal leading-tight"
        >
          Start a new cart with this gift?
        </h2>
        <p className="mt-2.5 text-[12px] leading-[1.6] text-muted">
          ZIPPO delivers from one local shop per order so prep and rider timing stay reliable. Your
          cart currently has <strong>{existingGift.name}</strong> ({existingGift.shop}).
        </p>
        <p className="mt-2 text-[12px] leading-[1.6] text-muted">
          Replacing it will switch your cart to <strong>{nextGift.name}</strong> ({nextGift.shop}).
        </p>
        <div className="mt-6 flex flex-wrap items-center justify-end gap-2.5">
          {onViewCart && (
            <button
              type="button"
              className={`${plainLinkClass} mr-auto text-[11px]`}
              onClick={onViewCart}
            >
              View current cart
            </button>
          )}
          <button
            type="button"
            className={buttonClass({ variant: "secondary", size: "small" })}
            onClick={onCancel}
          >
            Keep current
          </button>
          <button type="button" className={buttonClass({ size: "small" })} onClick={onConfirm}>
            {actionLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
