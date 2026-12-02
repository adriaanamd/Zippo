"use client";

import { useState } from "react";
import { apiFetch, type BackendOrder } from "@/lib/api/client";
import type { VendorProfileDTO } from "@/components/vendor/VendorPortal";
import { peso } from "@/lib/format/currency";
import { VENDOR_COPY, type VendorLocale } from "@/lib/i18n/vendor";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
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
  locale?: VendorLocale;
  onTransition: (orderId: string, status: string, reason?: string) => Promise<void>;
  onRefresh?: () => Promise<void>;
};

export function VendorOrdersTab({
  vendor,
  orders,
  locale = "en",
  onTransition,
  onRefresh,
}: VendorOrdersTabProps) {
  const { showNotice } = useNotice();
  const t = VENDOR_COPY[locale].orders;
  const [filter, setFilter] = useState<string>("All");
  const [query, setQuery] = useState("");
  const [selectedOrder, setSelectedOrder] = useState<BackendOrder | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [delayMinutes, setDelayMinutes] = useState(15);
  const [delayReason, setDelayReason] = useState("");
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

  const handleReject = async (order: BackendOrder) => {
    if (!rejectReason.trim()) {
      showNotice("Enter a reason before cancelling or rejecting.");
      return;
    }
    setBusy(true);
    try {
      await onTransition(order.id, "cancelled", rejectReason.trim());
      showNotice(`${order.order_code} cancelled.`);
      setRejectReason("");
      setSelectedOrder(null);
    } catch (err) {
      showNotice(err instanceof Error ? err.message : "Failed to cancel order.");
    } finally {
      setBusy(false);
    }
  };

  const handleReportDelay = async (order: BackendOrder) => {
    if (!delayReason.trim()) {
      showNotice("Enter a short reason for the prep delay.");
      return;
    }
    setBusy(true);
    try {
      await apiFetch(`/v1/vendor/orders/${order.id}/delay`, {
        method: "POST",
        body: JSON.stringify({ delay_minutes: delayMinutes, reason: delayReason.trim() }),
      });
      showNotice(`Reported ${delayMinutes}m delay for ${order.order_code}.`);
      setDelayReason("");
      setSelectedOrder(null);
      if (onRefresh) await onRefresh();
    } catch (err) {
      showNotice(err instanceof Error ? err.message : "Failed to report delay.");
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
                    {next
                      ? next.status === "accepted"
                        ? t.accept
                        : next.status === "preparing"
                          ? t.startPreparing
                          : t.markReady
                      : t.inspect}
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
            {(selectedOrder.vendor_delay_minutes ?? 0) > 0 && (
              <p className="mt-1 text-[10px] text-[#8b5808]">
                Reported delay: +{selectedOrder.vendor_delay_minutes}m (
                {selectedOrder.vendor_delay_reason})
              </p>
            )}
            {(selectedOrder.status === "accepted" || selectedOrder.status === "preparing") && (
              <div className="mt-4 rounded-[8px] border border-line bg-warm p-3">
                <span className={eyebrowClass()}>Report prep delay (re-evaluates delivery SLA)</span>
                <div className="mt-1.5 grid grid-cols-[110px_1fr_auto] items-end gap-2 max-mobile:grid-cols-1">
                  <label className={fieldLabelClass}>
                    Extra mins
                    <input
                      className={fieldInputClass}
                      type="number"
                      min={5}
                      max={180}
                      value={delayMinutes}
                      onChange={(e) => setDelayMinutes(Number(e.target.value))}
                    />
                  </label>
                  <label className={fieldLabelClass}>
                    Delay reason
                    <input
                      className={fieldInputClass}
                      value={delayReason}
                      onChange={(e) => setDelayReason(e.target.value)}
                      placeholder="e.g. Batch baking behind schedule"
                    />
                  </label>
                  <button
                    className={buttonClass({ variant: "secondary", size: "compact" })}
                    type="button"
                    disabled={busy}
                    onClick={() => void handleReportDelay(selectedOrder)}
                  >
                    Report delay
                  </button>
                </div>
              </div>
            )}
            {(selectedOrder.status === "awaiting_vendor" ||
              selectedOrder.status === "accepted" ||
              selectedOrder.status === "preparing") && (
              <div className="mt-3 rounded-[8px] border border-line bg-white p-3">
                <span className={eyebrowClass()}>Reject / cancel order</span>
                <div className="mt-1.5 grid grid-cols-[1fr_auto] items-end gap-2 max-mobile:grid-cols-1">
                  <input
                    className={fieldInputClass}
                    value={rejectReason}
                    onChange={(e) => setRejectReason(e.target.value)}
                    placeholder="Reason for rejecting or cancelling…"
                  />
                  <button
                    className={buttonClass({ variant: "secondary", size: "compact" })}
                    type="button"
                    disabled={busy}
                    onClick={() => void handleReject(selectedOrder)}
                  >
                    Reject order
                  </button>
                </div>
              </div>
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
