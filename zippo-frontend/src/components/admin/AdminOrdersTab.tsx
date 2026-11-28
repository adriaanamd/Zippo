"use client";

import { useState } from "react";
import { ORDERS } from "@/mock/orders";
import { peso } from "@/lib/format/currency";
import {
  buttonClass,
  dataCardClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  searchInputClass,
  segmentedButtonClass,
  segmentedGroupClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { AdminOrderTable } from "@/components/admin/AdminOrderTable";

const ORDER_FILTERS = ["All", "Active", "Late risk", "Delivered", "Cancelled"] as const;

export function AdminOrdersTab() {
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("All");
  const order = ORDERS.find((item) => item.id === selected);

  return (
    <>
      <div className={workspaceToolbarClass}>
        <div className={segmentedGroupClass}>
          {ORDER_FILTERS.map((item) => (
            <button
              className={segmentedButtonClass(filter === item)}
              onClick={() => setFilter(item)}
              key={item}
            >
              {item}
            </button>
          ))}
        </div>
        <input className={searchInputClass} placeholder="Search order, buyer, vendor…" />
      </div>
      <section className={dataCardClass}>
        <AdminOrderTable onSelect={setSelected} />
      </section>
      {order && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>Order detail</span>
            <h2 className="font-serif text-[30px] font-normal">{order.id}</h2>
            <div className="mb-7 mt-5 grid grid-cols-2 gap-[9px]">
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Buyer</small>
                <strong className="text-[10px]">{order.buyer}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Vendor</small>
                <strong className="text-[10px]">{order.vendor}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Fulfillment</small>
                <strong className="text-[10px]">{order.status}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Cash</small>
                <strong className="text-[10px]">{order.cash}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Window</small>
                <strong className="text-[10px]">{order.window}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Exact total</small>
                <strong className="text-[10px]">{peso(order.total)}</strong>
              </span>
            </div>
            <h3>Immutable event history</h3>
            <div>
              <p className="m-0 flex items-center gap-2 border-b border-line py-2.5 text-[9px]">
                <i className="h-[7px] w-[7px] rounded-full bg-burgundy" />
                1:08 PM · Vendor accepted order
              </p>
              <p className="m-0 flex items-center gap-2 border-b border-line py-2.5 text-[9px]">
                <i className="h-[7px] w-[7px] rounded-full bg-burgundy" />
                1:12 PM · Preparation started
              </p>
              <p className="m-0 flex items-center gap-2 border-b border-line py-2.5 text-[9px]">
                <i className="h-[7px] w-[7px] rounded-full bg-burgundy" />
                1:24 PM · Dispatch feasibility checked
              </p>
            </div>
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => setSelected(null)}
            >
              Close
            </button>
            <button className={buttonClass()}>Add support note</button>
          </div>
        </div>
      )}
    </>
  );
}
