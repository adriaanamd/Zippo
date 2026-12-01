import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { calculateOrderTotals } from "@/lib/pricing/orderTotals";
import { buttonClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

type OrderSummaryCardProps = {
  gift: Gift;
  quantity?: number;
  action: string;
  onAction: () => void;
  deliveryFee?: number;
  serviceFee?: number;
  prepayFee?: number;
  disabled?: boolean;
};

export function OrderSummaryCard({
  gift,
  quantity = 1,
  action,
  onAction,
  deliveryFee: overrideDeliveryFee,
  serviceFee: overrideServiceFee,
  prepayFee = 0,
  disabled = false,
}: OrderSummaryCardProps) {
  const base = calculateOrderTotals(gift.price * quantity);
  const deliveryFee = overrideDeliveryFee ?? base.deliveryFee;
  const serviceFee = overrideServiceFee ?? base.serviceFee;
  const total = base.subtotal + deliveryFee + serviceFee + prepayFee;

  return (
    <aside className="sticky top-5 rounded-[14px] border border-line bg-white p-[26px] max-mobile:static">
      <h2 className="mb-[7px] text-[23px]">Order summary</h2>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Gift subtotal{quantity > 1 ? ` (×${quantity})` : ""}</span>
        <strong>{peso(base.subtotal)}</strong>
      </div>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Delivery estimate</span>
        <strong>{peso(deliveryFee)}</strong>
      </div>
      <div className="my-[15px] flex justify-between text-[11px]">
        <span>Service fee</span>
        <strong>{peso(serviceFee)}</strong>
      </div>
      {prepayFee > 0 && (
        <div className="my-[15px] flex justify-between text-[11px]">
          <span>Pre-pay stop fee</span>
          <strong>{peso(prepayFee)}</strong>
        </div>
      )}
      <hr className="border-0 border-t border-line" />
      <div className="my-[15px] flex items-center justify-between text-[15px]">
        <span>Exact cash due</span>
        <strong className="text-[23px] text-burgundy">{peso(total)}</strong>
      </div>
      <p className="text-[9px] leading-[1.5] text-muted">
        Final delivery quote is confirmed before placing the order.
      </p>
      <button className={buttonClass({ full: true })} disabled={disabled} onClick={onAction}>
        {action} <ArrowIcon />
      </button>
      <small className="mt-[13px] block text-center text-[9px] leading-[1.5] text-muted">
        Cash on delivery only. No online payment.
      </small>
    </aside>
  );
}
