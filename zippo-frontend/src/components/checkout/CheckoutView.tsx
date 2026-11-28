"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { PayerOptionId } from "@/types/order";
import { PAYER_OPTIONS } from "@/mock/orders";
import { useCart } from "@/providers/CartProvider";
import { EmptyState } from "@/components/ui/EmptyState";
import { OrderSummaryCard } from "@/components/ui/OrderSummaryCard";
import { PayerOptionCard } from "@/components/checkout/PayerOptionCard";
import { OrderConfirmation } from "@/components/checkout/OrderConfirmation";

export function CheckoutView() {
  const router = useRouter();
  const { cart } = useCart();
  const [payer, setPayer] = useState<PayerOptionId>("buyer-dropoff");
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  if (!cart) {
    return (
      <EmptyState
        title="Add a gift before checkout"
        copy="Your selected gift and shop will appear here."
        action="Browse gifts"
        onAction={() => router.push("/app/recommendations")}
      />
    );
  }

  if (submitted) return <OrderConfirmation gift={cart} />;

  const handleSubmit = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      setSubmitted(true);
    }, 900);
  };

  return (
    <div className="checkout-page">
      <div className="checkout-head">
        <span className="eyebrow">Cash on delivery</span>
        <h1>Delivery and payer details</h1>
        <p>No card, e-wallet, or bank payment. Choose who will hand the exact cash to the rider.</p>
      </div>
      <div className="checkout-layout">
        <section className="panel">
          <h2>Who will pay the rider?</h2>
          <div className="payer-options">
            {PAYER_OPTIONS.map((option) => (
              <PayerOptionCard
                key={option.id}
                id={option.id}
                selected={payer}
                onSelect={setPayer}
                title={option.title}
                copy={option.copy}
              />
            ))}
          </div>
          <h2 className="subheading">Contact and delivery</h2>
          <div className="form-grid">
            <label className="field-label">
              Verified mobile number
              <input defaultValue="+63 917 ••• 2048" />
            </label>
            <label className="field-label">
              Recipient name
              <input defaultValue="Alex Rivera" />
            </label>
            <label className="field-label full">
              Delivery instructions
              <input placeholder="Gate color, unit, landmark, or contact notes" />
            </label>
          </div>
          <label className="check-row">
            <input type="checkbox" defaultChecked /> I confirm the order details and agree to the
            COD terms.
          </label>
        </section>
        <OrderSummaryCard
          gift={cart}
          action={loading ? "Placing demo order…" : "Place COD order"}
          onAction={handleSubmit}
        />
      </div>
    </div>
  );
}
