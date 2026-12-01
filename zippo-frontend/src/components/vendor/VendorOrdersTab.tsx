"use client";

import { useState } from "react";
import type { BackendOrder } from "@/lib/api/client";
import type { VendorProfileDTO } from "@/components/vendor/VendorPortal";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  responsiveTableClass,
  rowActionClass,
  searchInputClass,
  segmentedButtonClass,
  segmentedGroupClass,
  tableHeadClass,
  tableRowClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";
import { VendorTrackingMap } from "@/components/vendor/VendorTrackingMap";

const ORDER_FILTERS = ["All", "New", "Preparing", "Ready", "Completed"] as const;
const VENDOR_COLS = "min-w-[660px] grid-cols-[1.5fr_1fr_0.6fr_0.8fr_0.7fr]";

function matchesFilter(status: string, filter: string): boolean {
  if (filter === "All") return true;
  if (filter === "New") return status === "awaiting_vendor";
  if (filter === "Preparing") return status === "accepted" || status === "preparing";
  if (filter === "Ready") return status === "ready";
  if (filter === "Completed") {
    return (
      status === "delivered" || status === "cash_collected" || status === "cash_remitted"
    );
  }
  return true;
}

function nextTargetStatus(current: string): { status: string; label: string } | null {
  switch (current) {
    case "awaiting_vendor":
      return { status: "accepted", label: "Accept" };
    case "accepted":
      return { status: "preparing", label: "Start preparing" };
    case "preparing":
      return { status: "ready", label: "Mark ready" };
    default:
      return null;
  }
}

type VendorOrdersTabProps = {
  vendor: VendorProfileDTO;
  orders: BackendOrder[];
  onTransition: (orderId: string, status: string, reason?: string) => Promise<void>;
};

export function VendorOrdersTab({ vendor, orders, onTransition }: VendorOrdersTabProps) {
  const { showNotice } = useNotice();
  const [filter, setFilter] = useState<string>("All");
  const [query, setQuery] = useState("");
  const [selectedOrder, setSelectedOrder] = useState<BackendOrder | null>(null);
  const [busy, setBusy] = useState(false);

  const filtered = orders.filter((row) => {
    if (!matchesFilter(row.status, filter)) return false;
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return (
      row.order_code.toLowerCase().includes(q) ||
      (row.product_name ?? "").toLowerCase().includes(q) ||
      row.recipient_name.toLowerCase().includes(q)
    );
  });

  const handleAdvance = async (order: BackendOrder) => {
    const next = nextTargetStatus(order.status);
    if (!next) return;
    setBusy(true);
    try {
      await onTransition(order.id, next.status, `Vendor marked ${next.status}`);
      showNotice(`${order.order_code} moved to ${next.status.replaceAll("_", " ")}.`);
      setSelectedOrder(null);
    } catch (err) {
      showNotice(err instanceof Error ? err.message : "Failed to update order status.");
    } finally {
      setBusy(false);
    }
  };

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
        <input
          className={searchInputClass}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search order reference…"
        />
      </div>
      <section className={dataCardClass}>
        <div className={responsiveTableClass}>
          <div className={`${tableHeadClass} ${VENDOR_COLS}`}>
            <span>Order</span>
            <span>Delivery</span>
            <span>Total</span>
            <span>Status</span>
            <span>Action</span>
          </div>
          {filtered.length === 0 ? (
            <p className="py-6 text-center text-[10px] text-muted">
              No matching orders in this view.
            </p>
          ) : (
            filtered.map((row) => {
              const next = nextTargetStatus(row.status);
              return (
                <div className={`${tableRowClass} ${VENDOR_COLS}`} key={row.id}>
                  <div className="flex flex-col">
                    <strong>{row.order_code}</strong>
                    <span className="mt-[3px] text-muted">
                      {row.product_name || row.recipient_name}
                    </span>
                  </div>
                  <span>
                    {new Date(row.window_start).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </span>
                  <strong>{peso(Math.round(row.total_php))}</strong>
                  <StatusPill urgent={row.status === "awaiting_vendor"}>
                    {row.status.replaceAll("_", " ")}
                  </StatusPill>
                  <button
                    className={rowActionClass}
                    onClick={() => setSelectedOrder(row)}
                  >
                    {next ? next.label : "Inspect"}
                  </button>
                </div>
              );
            })
          )}
        </div>
      </section>
      <VendorTrackingMap
        vendor={vendor}
        orders={orders}
        focusedOrderId={selectedOrder?.id ?? null}
      />
      {selectedOrder && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>Update fulfillment</span>
            <h2 className="font-serif text-[30px] font-normal">{selectedOrder.order_code}</h2>
            <p className="text-[11px] text-muted">
              {selectedOrder.product_name || "Gift order"} · For {selectedOrder.recipient_name} ·{" "}
              Current status: {selectedOrder.status.replaceAll("_", " ")}
            </p>
            {selectedOrder.recipient_address && (
              <p className="mt-1 text-[10px] text-muted">
                Drop-off: {selectedOrder.recipient_address}
              </p>
            )}
            {selectedOrder.assigned_rider_name && (
              <p className="mt-1 text-[10px] text-forest">
                Rider: {selectedOrder.assigned_rider_name}
                {selectedOrder.rider_lat != null && selectedOrder.rider_lng != null
                  ? ` (${selectedOrder.rider_lat.toFixed(4)}, ${selectedOrder.rider_lng.toFixed(4)})`
                  : " (GPS pending)"}
              </p>
            )}
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => setSelectedOrder(null)}
            >
              Close
            </button>
            {nextTargetStatus(selectedOrder.status) && (
              <button
                className={buttonClass()}
                disabled={busy}
                onClick={() => void handleAdvance(selectedOrder)}
              >
                {nextTargetStatus(selectedOrder.status)?.label}
              </button>
            )}
          </div>
        </div>
      )}
    </>
  );
}
