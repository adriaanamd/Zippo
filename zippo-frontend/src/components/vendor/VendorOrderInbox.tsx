"use client";

import { ORDERS } from "@/mock/orders";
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
  accepted: boolean;
  onAccept: () => void;
};

export function VendorOrderInbox({ accepted, onAccept }: VendorOrderInboxProps) {
  return (
    <section className={dataCardClass}>
      <div className={cardHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Order inbox</span>
          <h2 className="m-0 text-[23px]">Needs action</h2>
        </div>
        <span className={countBadgeClass}>{accepted ? 2 : 3}</span>
      </div>
      <div className="rounded-[10px] border border-[#eddfdc] bg-warm p-4">
        <div className="flex justify-between">
          <div>
            <StatusPill urgent>{accepted ? "Accepted" : "04:18 to respond"}</StatusPill>
            <h3 className="mb-1 mt-[9px] text-[13px]">ZP-240120 · Mini celebration cake</h3>
            <p className="m-0 text-[9px] text-muted">Pickup target 1:50 PM · Cash due ₱610</p>
          </div>
          <strong>₱520</strong>
        </div>
        <div className="mt-[15px] flex justify-end gap-2">
          <button className={buttonClass({ variant: "secondary", size: "compact" })}>
            Reject with reason
          </button>
          <button className={buttonClass({ size: "compact" })} onClick={onAccept}>
            {accepted ? "Start preparing" : "Accept order"}
          </button>
        </div>
      </div>
      {ORDERS.slice(0, 2).map((order) => (
        <div
          className={`${tableRowClass} grid-cols-[1fr_110px_100px] max-mobile:grid-cols-[1fr_auto]`}
          key={order.id}
        >
          <div className="flex flex-col">
            <strong>{order.id}</strong>
            <span className="mt-[3px] text-muted">{order.item}</span>
          </div>
          <span className="max-mobile:hidden">{order.window}</span>
          <StatusPill>{order.status}</StatusPill>
        </div>
      ))}
    </section>
  );
}
