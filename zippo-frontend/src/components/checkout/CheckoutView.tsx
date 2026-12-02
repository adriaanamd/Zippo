"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import type { PayerOptionId } from "@/types/order";
import { PAYER_OPTIONS } from "@/lib/constants/zippo";
import {
  ApiClientError,
  apiFetch,
  type BackendOrder,
  type DeliveryQuoteResponse,
  type UserAddress,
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
  plainLinkClass,
} from "@/lib/styles/primitives";
import { EmptyState } from "@/components/ui/EmptyState";
import { DeliveryMap, type GeoMapPin, type GeoMapRoute } from "@/components/ui/DeliveryMap";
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
  const { cart, quantity, clearCart } = useCart();
  const { user } = useAuth();
  const { activeRequest, giftNote, hideSenderName, lastOrder, setLastOrder } = useGiftSession();
  const { showNotice } = useNotice();
  const [orderedGift, setOrderedGift] = useState<Gift | null>(null);
  const [payer, setPayer] = useState<PayerOptionId>("buyer-dropoff");
  const [recipientName, setRecipientName] = useState("");
  const [recipientAddress, setRecipientAddress] = useState(
    () => activeRequest.address ?? `${activeRequest.area}, Olongapo City`,
  );
  const [dropoffCoords, setDropoffCoords] = useState<{ lat: number; lng: number }>({
    lat: 14.84,
    lng: 120.287,
  });
  const [prepayAddress, setPrepayAddress] = useState("Olongapo City Center");
  const [prepayCoords, setPrepayCoords] = useState<{ lat: number; lng: number }>({
    lat: 14.832,
    lng: 120.281,
  });
  const [deliveryNotes, setDeliveryNotes] = useState("");
  const [giftMessage, setGiftMessage] = useState(() => giftNote);
  const [isSurprise, setIsSurprise] = useState(false);
  const [recipientAcceptedCod, setRecipientAcceptedCod] = useState(false);
  const [termsAccepted, setTermsAccepted] = useState(true);
  const [quote, setQuote] = useState<DeliveryQuoteResponse | null>(null);
  const [quoteError, setQuoteError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!user) return;
    void apiFetch<UserAddress[]>("/v1/me/addresses")
      .then((addrs) => {
        if (addrs.length > 0 && !activeRequest.address) {
          const first = addrs[0];
          setRecipientAddress(`${first.street_line}, ${first.barangay}, Olongapo City`);
          setDropoffCoords({ lat: first.lat, lng: first.lng });
        }
      })
      .catch(() => {
        // User may not have saved addresses yet
      });
  }, [user, activeRequest.address]);

  useEffect(() => {
    if (!cart) return;
    let active = true;
    async function fetchQuote() {
      setQuoteError(null);
      try {
        const q = await apiFetch<DeliveryQuoteResponse>("/v1/delivery/quote", {
          method: "POST",
          body: JSON.stringify({
            vendor_lat: cart?.vendorLat ?? 14.835,
            vendor_lng: cart?.vendorLng ?? 120.283,
            dropoff_lat: dropoffCoords.lat,
            dropoff_lng: dropoffCoords.lng,
            prep_minutes: cart?.leadTimeMinutes ?? 30,
            window_start: activeRequest.windowStartIso,
            window_end: activeRequest.windowEndIso,
            ...(payer === "prepay"
              ? { prepay_lat: prepayCoords.lat, prepay_lng: prepayCoords.lng }
              : {}),
          }),
        });
        if (active) setQuote(q);
      } catch (err) {
        if (active) {
          setQuoteError(
            err instanceof ApiClientError ? err.message : "Unable to retrieve delivery quote.",
          );
        }
      }
    }
    void fetchQuote();
    return () => {
      active = false;
    };
  }, [
    activeRequest.windowEndIso,
    activeRequest.windowStartIso,
    cart,
    dropoffCoords.lat,
    dropoffCoords.lng,
    payer,
    prepayCoords.lat,
    prepayCoords.lng,
  ]);

  if (submitted && lastOrder && (orderedGift ?? cart)) {
    return <OrderConfirmation gift={(orderedGift ?? cart)!} order={lastOrder} />;
  }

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

  const handleSubmit = async () => {
    if (!recipientName.trim()) {
      showNotice("Please enter the recipient’s name.");
      return;
    }
    if (!recipientAddress.trim()) {
      showNotice("Please enter the recipient’s delivery address.");
      return;
    }
    if (!termsAccepted) {
      showNotice("Please confirm the order details and COD terms.");
      return;
    }
    setLoading(true);
    try {
      const idemKey = `web-${cart.id}-${Date.now()}`;
      const generatedPin = isSurprise ? undefined : String(Math.floor(1000 + Math.random() * 9000));
      const order = await apiFetch<BackendOrder>("/v1/orders", {
        method: "POST",
        headers: { "Idempotency-Key": idemKey },
        body: JSON.stringify({
          product_id: cart.id,
          ...(activeRequest.giftRequestId
            ? { gift_request_id: activeRequest.giftRequestId }
            : {}),
          quantity: Math.max(1, quantity),
          payer_mode: mapPayerMode(payer),
          delivery_fee_centavos: quote?.delivery_fee_centavos ?? 6000,
          window_start: activeRequest.windowStartIso,
          window_end: activeRequest.windowEndIso,
          recipient_name: recipientName.trim(),
          recipient_address: recipientAddress.trim(),
          recipient_lat: dropoffCoords.lat,
          recipient_lng: dropoffCoords.lng,
          ...(payer === "prepay"
            ? {
                prepay_address: prepayAddress.trim(),
                prepay_lat: prepayCoords.lat,
                prepay_lng: prepayCoords.lng,
              }
            : {}),
          delivery_notes: deliveryNotes.trim(),
          is_surprise: isSurprise,
          hide_sender_name: hideSenderName,
          gift_message: giftMessage.slice(0, 300),
          expected_recipient_code: generatedPin,
          budget_max_centavos: Math.round(activeRequest.budget * 100),
          recipient_accepted_cod: payer === "recipient" ? recipientAcceptedCod : false,
        }),
      });
      setOrderedGift(cart);
      setLastOrder(order);
      clearCart();
      setSubmitted(true);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 401) {
        showNotice("Please sign in first to submit a COD order.");
        router.push("/login");
      } else {
        const msg =
          err instanceof ApiClientError ? err.message : "Unable to place COD order right now.";
        showNotice(msg);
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
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-line bg-warm px-4 py-3 text-[11px]">
            <div>
              <span className="font-extrabold uppercase tracking-[0.08em] text-burgundy">
                {cart.shop}
              </span>
              <p className="mt-0.5 text-[13px] font-semibold text-ink">
                {cart.name} {quantity > 1 ? `×${quantity}` : ""}
              </p>
            </div>
            <div className="flex items-center gap-4">
              <Link href={`/app/gifts/${cart.id}`} className={`${plainLinkClass} py-0 text-[11px]`}>
                View gift
              </Link>
              <Link href="/cart" className={`${plainLinkClass} py-0 text-[11px]`}>
                Edit cart
              </Link>
            </div>
          </div>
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
          {payer === "recipient" && (
            <label className={checkRowClass}>
              <input
                type="checkbox"
                checked={recipientAcceptedCod}
                onChange={(e) => setRecipientAcceptedCod(e.target.checked)}
              />{" "}
              Recipient has already agreed to pay cash upon receipt.
            </label>
          )}
          {payer === "prepay" && (
            <div className="mt-3 rounded-[10px] border border-line bg-warm p-3">
              <label className={fieldLabelClass}>
                Your cash-pickup address (pre-pay stop)
                <input
                  className={fieldInputClass}
                  value={prepayAddress}
                  onChange={(e) => setPrepayAddress(e.target.value)}
                  placeholder="Where the rider should collect cash before vendor pickup"
                />
              </label>
              <span className="mt-2 block text-[9px] text-muted">
                Drag the P pin on the map below or leave at ({prepayCoords.lat.toFixed(4)},{" "}
                {prepayCoords.lng.toFixed(4)}).
              </span>
            </div>
          )}
          {quote && (
            <p className="mt-3 text-[10px] text-forest">
              M3 delivery quote: {quote.reason} ({quote.feasible_rider_count} riders eligible)
            </p>
          )}
          {quoteError && <p className="mt-3 text-[10px] text-burgundy">{quoteError}</p>}
          <h2 className="mb-[7px] mt-[30px] text-[17px]">Contact and delivery</h2>
          <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
            <label className={fieldLabelClass}>
              Verified mobile number
              <input
                className={fieldInputClass}
                value={user?.phone ?? (user ? "Not verified yet" : "Sign in required")}
                readOnly
              />
            </label>
            <label className={fieldLabelClass}>
              Recipient name
              <input
                className={fieldInputClass}
                value={recipientName}
                onChange={(e) => setRecipientName(e.target.value)}
                placeholder="Recipient full name"
              />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Delivery address
              <input
                className={fieldInputClass}
                value={recipientAddress}
                onChange={(e) => setRecipientAddress(e.target.value)}
                placeholder="Street, barangay, Olongapo City"
              />
            </label>
            <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              <span>
                Drop-off pin ({dropoffCoords.lat.toFixed(5)}, {dropoffCoords.lng.toFixed(5)})
              </span>
              <div className="mt-1.5">
                <DeliveryMap
                  variant="picker"
                  pins={[
                    ...(cart.vendorLat != null && cart.vendorLng != null
                      ? ([
                          {
                            label: "V",
                            title: cart.shop,
                            subtitle: "Pickup shop",
                            lat: cart.vendorLat,
                            lng: cart.vendorLng,
                            tone: "ochre",
                          },
                        ] satisfies GeoMapPin[])
                      : []),
                    ...(payer === "prepay"
                      ? ([
                          {
                            label: "P",
                            title: "Buyer pre-pay cash pickup",
                            subtitle: prepayAddress.trim() || "Drag pin to your cash pickup spot",
                            lat: prepayCoords.lat,
                            lng: prepayCoords.lng,
                            tone: "ink",
                            draggable: true,
                            onDragEnd: (lat, lng) => setPrepayCoords({ lat, lng }),
                          },
                        ] satisfies GeoMapPin[])
                      : []),
                    {
                      label: "D",
                      title: recipientName.trim() || "Recipient drop-off",
                      subtitle: recipientAddress.trim() || "Drag pin or click map",
                      lat: dropoffCoords.lat,
                      lng: dropoffCoords.lng,
                      tone: "burgundy",
                      draggable: true,
                      onDragEnd: (lat, lng) => setDropoffCoords({ lat, lng }),
                    },
                  ]}
                  routes={
                    cart.vendorLat != null && cart.vendorLng != null
                      ? ([
                          {
                            points: [
                              [cart.vendorLat, cart.vendorLng],
                              [dropoffCoords.lat, dropoffCoords.lng],
                            ],
                            tone: "burgundy",
                            label: "Estimated delivery route",
                          },
                        ] satisfies GeoMapRoute[])
                      : undefined
                  }
                  onMapClick={(lat, lng) => setDropoffCoords({ lat, lng })}
                  badge="Click map or drag D pin"
                />
              </div>
            </div>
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
            <input
              type="checkbox"
              checked={isSurprise}
              onChange={(e) => setIsSurprise(e.target.checked)}
            />{" "}
            Surprise gift (photo-only proof; skip 4-digit recipient PIN at the door).
          </label>
          <label className={checkRowClass}>
            <input
              type="checkbox"
              checked={termsAccepted}
              onChange={(e) => setTermsAccepted(e.target.checked)}
            />{" "}
            I confirm the order details and agree to the COD terms.
          </label>
        </section>
        <OrderSummaryCard
          gift={cart}
          quantity={quantity}
          deliveryFee={quote ? Math.round(quote.delivery_fee_centavos / 100) : undefined}
          serviceFee={quote ? Math.round(quote.service_fee_centavos / 100) : undefined}
          prepayFee={payer === "prepay" ? 35 : 0}
          disabled={loading}
          action={loading ? "Placing COD order…" : "Place COD order"}
          onAction={() => void handleSubmit()}
        />
      </div>
    </div>
  );
}
