import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";
import { responsiveTableClass, tableHeadClass, tableRowClass } from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

const SIX_COLS = "grid-cols-[110px_1fr_1.2fr_1fr_1fr_80px] gap-2.5 max-mobile:min-w-[650px]";

export function AdminOrderTable({ onSelect }: { onSelect?: (id: string) => void }) {
  return (
    <div className={responsiveTableClass}>
      <div className={`${tableHeadClass} ${SIX_COLS}`}>
        <span>Order</span>
        <span>Buyer</span>
        <span>Vendor</span>
        <span>Fulfillment</span>
        <span>Cash</span>
        <span>Total</span>
      </div>
      {ORDERS.map((order) => (
        <button
          className={`${tableRowClass} ${SIX_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
          onClick={() => onSelect?.(order.id)}
          key={order.id}
        >
          <strong>{order.id}</strong>
          <span>{order.buyer}</span>
          <span>{order.vendor}</span>
          <StatusPill>{order.status}</StatusPill>
          <span>{order.cash}</span>
          <strong>{peso(order.total)}</strong>
        </button>
      ))}
    </div>
  );
}
