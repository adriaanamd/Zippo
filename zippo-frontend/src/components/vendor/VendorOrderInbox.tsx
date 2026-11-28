"use client";

import { ORDERS } from "@/mock/orders";

type VendorOrderInboxProps = {
  accepted: boolean;
  onAccept: () => void;
};

export function VendorOrderInbox({ accepted, onAccept }: VendorOrderInboxProps) {
  return (
    <section className="data-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">Order inbox</span>
          <h2>Needs action</h2>
        </div>
        <span className="count-badge">{accepted ? 2 : 3}</span>
      </div>
      <div className="new-order">
        <div className="order-row">
          <div>
            <span className="status-pill urgent">{accepted ? "Accepted" : "04:18 to respond"}</span>
            <h3>ZP-240120 · Mini celebration cake</h3>
            <p>Pickup target 1:50 PM · Cash due ₱610</p>
          </div>
          <strong>₱520</strong>
        </div>
        <div className="order-actions">
          <button className="button secondary">Reject with reason</button>
          <button className="button" onClick={onAccept}>
            {accepted ? "Start preparing" : "Accept order"}
          </button>
        </div>
      </div>
      {ORDERS.slice(0, 2).map((order) => (
        <div className="table-row" key={order.id}>
          <div>
            <strong>{order.id}</strong>
            <span>{order.item}</span>
          </div>
          <span>{order.window}</span>
          <span className="status-pill">{order.status}</span>
        </div>
      ))}
    </section>
  );
}
