"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { PayerOptionId } from "@/types/order";
import { PAYER_OPTIONS } from "@/mock/orders";
import {
  ApiClientError,
  apiFetch,
  type BackendOrder,
  type DeliveryQuoteResponse,
} from "@/lib/api/client";
import { useAuth } from "@/providers/AuthProvider";
import { useCart } from "@/providers/CartProvider";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { useNotice } from "@/providers/NoticeProvider";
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

function mapPayerMode(id: PayerOptionId): "buyer_dropoff" | "buyer_prepay" | "recipient" {
  if (id === "prepay") return "buyer_prepay";
  if (id === "recipient") return "recipient";
  return "buyer_dropoff";
}

export function CheckoutView() {
  const router = useRouter();
  const { cart } = useCart();
  const { user } = useAuth();
  const { activeRequest, lastOrder, setLastOrder } = useGiftSession();
  const { showNotice } = useNotice();
  const [payer, setPayer] = useState<PayerOptionId>("buyer-dropoff");
  const [recipientName, setRecipientName] = useState("Alex Rivera");
  const [deliveryNotes, setDeliveryNotes] = useState("");
  const [giftMessage, setGiftMessage] = useState("");
  const [quote, setQuote] = useState<DeliveryQuoteResponse | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!cart) return;
    let active = true;
    async function fetchQuote() {
      try {
        const q = await apiFetch<DeliveryQuoteResponse>("/v1/delivery/quote", {
          method: "POST",
          body: JSON.stringify({
            vendor_lat: cart?.vendorLat ?? 14.835,
            vendor_lng: cart?.vendorLng ?? 120.283,
            dropoff_lat: 14.84,
            dropoff_lng: 120.287,
            prep_minutes: cart?.leadTimeMinutes ?? 30,
            window_start: activeRequest.windowStartIso,
            window_end: activeRequest.windowEndIso,
            ...(payer === "prepay" ? { prepay_lat: 14.832, prepay_lng: 120.281 } : {}),
          }),
        });
        if (active) setQuote(q);
      } catch {
        // Offline fallback
      }
    }
    void fetchQuote();
    return () => {
      active = false;
    };
  }, [activeRequest.windowEndIso, activeRequest.windowStartIso, cart, payer]);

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

  if (submitted) return <OrderConfirmation gift={cart} order={lastOrder} />;

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const idemKey = `web-${cart.id}-${Date.now()}`;
      const order = await apiFetch<BackendOrder>("/v1/orders", {
        method: "POST",
        headers: { "Idempotency-Key": idemKey },
        body: JSON.stringify({
          product_id: cart.id,
          quantity: 1,
          payer_mode: mapPayerMode(payer),
          delivery_fee_centavos: quote?.delivery_fee_centavos ?? 6000,
          window_start: activeRequest.windowStartIso,
          window_end: activeRequest.windowEndIso,
          recipient_name: recipientName,
          recipient_address: `18 Rizal Ave, ${activeRequest.area}, Olongapo City`,
          recipient_lat: 14.84,
          recipient_lng: 120.287,
          delivery_notes: deliveryNotes,
          is_surprise: payer !== "recipient",
          gift_message: giftMessage.slice(0, 300),
          budget_max_centavos: Math.round(activeRequest.budget * 100),
          recipient_accepted_cod: payer === "recipient",
        }),
      });
      setLastOrder(order);
      setSubmitted(true);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        showNotice("Please sign in first (e.g. demo Buyer) to submit a real COD order.");
        router.push("/login");
      } else {
        const msg = err instanceof ApiClientError ? err.message : "Backend offline; demo receipt.";
        showNotice(msg);
        setLastOrder(null);
        setSubmitted(true);
      }
    } finally {
      setLoading(false);
    }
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
          {quote && (
            <p className="mt-3 text-[10px] text-forest">
              M3 delivery quote: {quote.reason} ({quote.feasible_rider_count} riders eligible)
            </p>
          )}
          <h2 className="mb-[7px] mt-[30px] text-[17px]">Contact and delivery</h2>
          <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
            <label className={fieldLabelClass}>
              Verified mobile number
              <input
                className={fieldInputClass}
                defaultValue={user?.phone ?? "+63 917 ••• 2048"}
                readOnly
              />
            </label>
            <label className={fieldLabelClass}>
              Recipient name
              <input
                className={fieldInputClass}
                value={recipientName}
                onChange={(e) => setRecipientName(e.target.value)}
              />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Gift card message (max 300 chars)
              <input
                className={fieldInputClass}
                maxLength={300}
                value={giftMessage}
                onChange={(e) => setGiftMessage(e.target.value)}
                placeholder="Write a personal note for the recipient card"
              />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Delivery instructions
              <input
                className={fieldInputClass}
                value={deliveryNotes}
                onChange={(e) => setDeliveryNotes(e.target.value)}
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
          action={loading ? "Placing COD order…" : "Place COD order"}
          onAction={() => void handleSubmit()}
        />
      </div>
    </div>
  );
}
