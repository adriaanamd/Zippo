import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { calculateOrderTotals } from "@/lib/pricing/orderTotals";
import { buttonClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

type OrderSummaryCardProps = {
  gift: Gift;
  action: string;
  onAction: () => void;
};

export function OrderSummaryCard({ gift, action, onAction }: OrderSummaryCardProps) {
  const { subtotal, deliveryFee, serviceFee, total } = calculateOrderTotals(gift.price);

  return (
    <aside className="sticky top-5 rounded-[14px] border border-line bg-white p-[26px] max-mobile:static">
      <h2 className="mb-[7px] text-[23px]">Order summary</h2>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Gift subtotal</span>
        <strong>{peso(subtotal)}</strong>
      </div>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Delivery estimate</span>
        <strong>{peso(deliveryFee)}</strong>
      </div>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Service fee</span>
        <strong>{peso(serviceFee)}</strong>
      </div>
      <hr className="border-0 border-t border-line" />
      <div className="my-[15px] flex items-center justify-between text-[15px]">
        <span>Exact cash due</span>
        <strong className="text-[23px] text-burgundy">{peso(total)}</strong>
      </div>
      <p className="text-[9px] leading-[1.5] text-muted">
        Final delivery quote is confirmed before placing the order.
      </p>
      <button className={buttonClass({ full: true })} onClick={onAction}>
        {action} <ArrowIcon />
      </button>
      <small className="mt-[13px] block text-center text-[9px] leading-[1.5] text-muted">
        Cash on delivery only. No online payment.
      </small>
    </aside>
  );
}
