"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { PayerOptionId } from "@/types/order";
import { PAYER_OPTIONS } from "@/mock/orders";
import { useCart } from "@/providers/CartProvider";
import {
  checkRowClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  panelClass,
} from "@/lib/styles/primitives";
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
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mx-auto mb-9 max-w-[670px] text-center">
        <span className={eyebrowClass()}>Cash on delivery</span>
        <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
          Delivery and payer details
        </h1>
        <p className="text-[12px] leading-[1.7] text-muted">
          No card, e-wallet, or bank payment. Choose who will hand the exact cash to the rider.
        </p>
      </div>
      <div className="grid grid-cols-[1fr_330px] items-start gap-[25px] max-mobile:grid-cols-1">
        <section className={panelClass}>
          <h2 className="mb-[7px] text-[23px]">Who will pay the rider?</h2>
          <div className="grid gap-[9px]">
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
          <h2 className="mb-[7px] mt-[30px] text-[17px]">Contact and delivery</h2>
          <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
            <label className={fieldLabelClass}>
              Verified mobile number
              <input className={fieldInputClass} defaultValue="+63 917 ••• 2048" />
            </label>
            <label className={fieldLabelClass}>
              Recipient name
              <input className={fieldInputClass} defaultValue="Alex Rivera" />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Delivery instructions
              <input
                className={fieldInputClass}
                placeholder="Gate color, unit, landmark, or contact notes"
              />
            </label>
          </div>
          <label className={checkRowClass}>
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
