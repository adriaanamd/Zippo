"use client";

import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { calculateOrderTotals } from "@/lib/pricing/orderTotals";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function OrderConfirmation({ gift }: { gift: Gift }) {
  const router = useRouter();
  const { total } = calculateOrderTotals(gift.price);

  return (
    <div className="confirmation">
      <span className="success-mark">
        <CheckIcon />
      </span>
      <span className="eyebrow">Demo order placed</span>
      <h1>Thoughtfulness, scheduled.</h1>
      <p>
        Your simulated order is awaiting acceptance from {gift.shop}. We’ll keep fulfillment and
        cash status separate.
      </p>
      <div className="confirmation-card">
        <div>
          <span>Order reference</span>
          <strong>ZP-240119</strong>
        </div>
        <div>
          <span>Estimated window</span>
          <strong>2:00–3:00 PM</strong>
        </div>
        <div>
          <span>Cash due</span>
          <strong>{peso(total)}</strong>
        </div>
        <div>
          <span>Payer</span>
          <strong>Buyer at drop-off</strong>
        </div>
      </div>
      <button className="button" onClick={() => router.push("/app/orders")}>
        Track my demo order <ArrowIcon />
      </button>
      <button className="plain-link" onClick={() => router.push("/")}>
        Return home
      </button>
    </div>
  );
}
