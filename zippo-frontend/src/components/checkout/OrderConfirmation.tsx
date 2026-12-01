"use client";

import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import type { BackendOrder } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { buttonClass, eyebrowClass, plainLinkClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function OrderConfirmation({
  gift,
  order,
}: {
  gift: Gift;
  order: BackendOrder;
}) {
  const router = useRouter();
  const cashDue = Math.round(order.total_php);

  return (
    <div className="mx-auto my-[70px] max-w-[680px] px-[30px] py-10 text-center">
      <span className="mx-auto mb-[25px] grid h-[65px] w-[65px] place-items-center rounded-full bg-burgundy text-white [&_svg]:h-7 [&_svg]:w-7">
        <CheckIcon />
      </span>
      <span className={eyebrowClass()}>COD order placed</span>
      <h1 className="mb-2 font-serif text-[42px] font-normal">Thoughtfulness, scheduled.</h1>
      <p className="mx-auto max-w-[540px] leading-[1.7] text-muted">
        Your order is awaiting acceptance from {order.vendor_name || gift.shop}. We’ll keep
        fulfillment and cash status separate.
      </p>
      <div className="my-[30px] grid grid-cols-2 rounded-[14px] border border-line bg-white text-left">
        <div className="border-b border-line p-[18px] odd:border-r odd:border-line">
          <span className="mb-[5px] block text-[9px] text-muted">Order reference</span>
          <strong className="block">{order.order_code}</strong>
        </div>
        <div className="border-b border-line p-[18px] odd:border-r odd:border-line">
          <span className="mb-[5px] block text-[9px] text-muted">Status</span>
          <strong className="block">{order.status.replaceAll("_", " ")}</strong>
        </div>
        <div className="border-b border-line p-[18px] odd:border-r odd:border-line">
          <span className="mb-[5px] block text-[9px] text-muted">Cash due</span>
          <strong className="block">{peso(cashDue)}</strong>
        </div>
        <div className="border-b border-line p-[18px] odd:border-r odd:border-line">
          <span className="mb-[5px] block text-[9px] text-muted">Payer</span>
          <strong className="block">{order.payer_mode.replaceAll("_", " ")}</strong>
        </div>
        {order.recipient_pin && (
          <div className="col-span-2 border-t border-line bg-warm p-[18px]">
            <span className="mb-[5px] block text-[9px] text-muted">
              4-digit delivery confirmation PIN
            </span>
            <strong className="font-mono text-[18px] tracking-[0.2em] text-burgundy">
              {order.recipient_pin}
            </strong>
            <small className="mt-1 block text-[9px] text-muted">
              Share this PIN with the recipient for handoff verification.
            </small>
          </div>
        )}
      </div>
      <button className={buttonClass()} onClick={() => router.push("/app/orders")}>
        Track my order <ArrowIcon />
      </button>
      <button
        className={`${plainLinkClass} mx-auto my-[15px] block`}
        onClick={() => router.push("/")}
      >
        Return home
      </button>
    </div>
  );
}
