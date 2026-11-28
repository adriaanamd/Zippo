import type { Gift } from "@/types/gift";
import { peso } from "@/lib/format/currency";
import { calculateOrderTotals } from "@/lib/pricing/orderTotals";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

type OrderSummaryCardProps = {
  gift: Gift;
  action: string;
  onAction: () => void;
};

export function OrderSummaryCard({ gift, action, onAction }: OrderSummaryCardProps) {
  const { subtotal, deliveryFee, serviceFee, total } = calculateOrderTotals(gift.price);

  return (
    <aside className="summary-card">
      <h2>Order summary</h2>
      <div>
        <span>Gift subtotal</span>
        <strong>{peso(subtotal)}</strong>
      </div>
      <div>
        <span>Delivery estimate</span>
        <strong>{peso(deliveryFee)}</strong>
      </div>
      <div>
        <span>Service fee</span>
        <strong>{peso(serviceFee)}</strong>
      </div>
      <hr />
      <div className="summary-total">
        <span>Exact cash due</span>
        <strong>{peso(total)}</strong>
      </div>
      <p>Final delivery quote is confirmed before placing the order.</p>
      <button className="button full" onClick={onAction}>
        {action} <ArrowIcon />
      </button>
      <small className="secure-note">Cash on delivery only. No online payment.</small>
    </aside>
  );
}
