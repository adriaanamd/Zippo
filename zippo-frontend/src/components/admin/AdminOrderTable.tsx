import type { AdminOrderDTO } from "@/components/admin/AdminPortal";
import { peso } from "@/lib/format/currency";
import { responsiveTableClass, tableHeadClass, tableRowClass } from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

const SIX_COLS = "grid-cols-[110px_1fr_1.2fr_1fr_1fr_80px] gap-2.5 max-mobile:min-w-[650px]";

function cashStateLabel(status: string): string {
  if (status === "cash_remitted") return "Remitted";
  if (status === "cash_collected") return "Collected";
  return "Uncollected";
}

export function AdminOrderTable({
  orders,
  onSelect,
}: {
  orders: AdminOrderDTO[];
  onSelect?: (id: string) => void;
}) {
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
      {orders.length === 0 ? (
        <p className="py-6 text-center text-[10px] text-muted">No orders recorded yet.</p>
      ) : (
        orders.map((order) => (
          <button
            className={`${tableRowClass} ${SIX_COLS} w-full border-0 bg-white text-left hover:bg-[#fffafa]`}
            onClick={() => onSelect?.(order.id)}
            key={order.id}
          >
            <strong>{order.order_code}</strong>
            <span>{order.buyer_name || order.recipient_name}</span>
            <span>{order.vendor_name || "—"}</span>
            <StatusPill>{order.status.replaceAll("_", " ")}</StatusPill>
            <span>{cashStateLabel(order.status)}</span>
            <strong>{peso(Math.round(order.total_centavos / 100))}</strong>
          </button>
        ))
      )}
    </div>
  );
}
