"use client";

import { useState } from "react";
import type { BackendOrder } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  cardHeadingClass,
  countBadgeClass,
  dataCardClass,
  eyebrowClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type VendorOrderInboxProps = {
  orders: BackendOrder[];
  onTransition: (orderId: string, status: string, reason?: string) => Promise<void>;
};

export function VendorOrderInbox({ orders, onTransition }: VendorOrderInboxProps) {
  const { showNotice } = useNotice();
  const [busyId, setBusyId] = useState<string | null>(null);
  const awaiting = orders.filter((o) => o.status === "awaiting_vendor");
  const featured = awaiting[0] ?? null;

  const runAction = async (orderId: string, status: string, reason: string) => {
    setBusyId(orderId);
    try {
      await onTransition(orderId, status, reason);
      showNotice(`Order updated to ${status.replaceAll("_", " ")}.`);
    } catch (err) {
      showNotice(err instanceof Error ? err.message : "Failed to update order.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Order inbox</span>
          <h2 className="m-0 text-[23px]">Needs action</h2>
        </div>
        <span className={countBadgeClass}>{awaiting.length}</span>
      </div>
      {featured ? (
        <div className="rounded-[10px] border border-[#eddfdc] bg-warm p-4">
          <div className="flex justify-between">
            <div>
              <StatusPill urgent>Awaiting acceptance</StatusPill>
              <h3 className="mb-1 mt-[9px] text-[13px]">
                {featured.order_code} · {featured.product_name || featured.recipient_name}
              </h3>
              <p className="m-0 text-[9px] text-muted">
                Window {new Date(featured.window_start).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}
                {" · "}Cash due {peso(Math.round(featured.total_php))}
              </p>
            </div>
            <strong>{peso(Math.round(featured.subtotal_centavos / 100))}</strong>
          </div>
          <div className="mt-[15px] flex justify-end gap-2">
            <button
              className={buttonClass({ variant: "secondary", size: "compact" })}
              disabled={busyId === featured.id}
              onClick={() => void runAction(featured.id, "cancelled", "Rejected by vendor")}
            >
              Reject with reason
            </button>
            <button
              className={buttonClass({ size: "compact" })}
              disabled={busyId === featured.id}
              onClick={() => void runAction(featured.id, "accepted", "Accepted in vendor portal")}
            >
              Accept order
            </button>
          </div>
        </div>
      ) : (
        <p className="rounded-[10px] border border-dashed border-line p-4 text-[10px] text-muted">
          No orders awaiting acceptance right now.
        </p>
      )}
      {orders.slice(0, 4).map((order) => (
        <div
          className={`${tableRowClass} grid-cols-[1fr_110px_100px] max-mobile:grid-cols-[1fr_auto]`}
          key={order.id}
        >
          <div className="flex flex-col">
            <strong>{order.order_code}</strong>
            <span className="mt-[3px] text-muted">
              {order.product_name || order.recipient_name}
            </span>
          </div>
          <span className="max-mobile:hidden">
            {new Date(order.window_start).toLocaleTimeString([], {
              hour: "numeric",
              minute: "2-digit",
            })}
          </span>
          <StatusPill>{order.status.replaceAll("_", " ")}</StatusPill>
        </div>
      ))}
    </section>
  );
}
