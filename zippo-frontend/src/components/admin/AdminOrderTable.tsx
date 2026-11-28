import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";

export function AdminOrderTable({ onSelect }: { onSelect?: (id: string) => void }) {
  return (
    <div className="responsive-table">
      <div className="table-head six">
        <span>Order</span>
        <span>Buyer</span>
        <span>Vendor</span>
        <span>Fulfillment</span>
        <span>Cash</span>
        <span>Total</span>
      </div>
      {ORDERS.map((order) => (
        <button
          className="table-row six clickable"
          onClick={() => onSelect?.(order.id)}
          key={order.id}
        >
          <strong>{order.id}</strong>
          <span>{order.buyer}</span>
          <span>{order.vendor}</span>
          <span className="status-pill">{order.status}</span>
          <span>{order.cash}</span>
          <strong>{peso(order.total)}</strong>
        </button>
      ))}
    </div>
  );
}
