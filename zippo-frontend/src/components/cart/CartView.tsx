"use client";

import { useRouter } from "next/navigation";
import { peso } from "@/lib/format/currency";
import { useCart } from "@/providers/CartProvider";
import { EmptyState } from "@/components/ui/EmptyState";
import { OrderSummaryCard } from "@/components/ui/OrderSummaryCard";

export function CartView() {
  const router = useRouter();
  const { cart } = useCart();

  if (!cart) {
    return (
      <EmptyState
        title="Your gift cart is empty"
        copy="Browse budget-safe gifts from sample local shops."
        action="Browse gifts"
        onAction={() => router.push("/app/recommendations")}
      />
    );
  }

  return (
    <div className="checkout-page">
      <div className="checkout-head">
        <span className="eyebrow">One-shop cart</span>
        <h1>Your gift is almost ready</h1>
        <p>R1 orders contain items from one vendor to keep preparation and delivery reliable.</p>
      </div>
      <div className="checkout-layout">
        <section className="panel">
          <div className="cart-item">
            <div className={`mini-visual ${cart.tone}`}>
              <div className="gift-shape">
                <span />
              </div>
            </div>
            <div>
              <span>{cart.shop}</span>
              <h2>{cart.name}</h2>
              <p>{cart.prep}</p>
              <button className="plain-link" onClick={() => router.push("/app/recommendations")}>
                Change gift
              </button>
            </div>
            <strong>{peso(cart.price)}</strong>
          </div>
          <label className="field-label">
            Gift note <small>Optional, max 300 characters</small>
            <textarea maxLength={300} placeholder="Write a short message for the recipient..." />
          </label>
          <label className="check-row">
            <input type="checkbox" /> Hide my name on the gift card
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
