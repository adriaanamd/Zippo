"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminOrderDTO } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  dataCardClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  fieldInputClass,
  searchInputClass,
  segmentedButtonClass,
  segmentedGroupClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { AdminOrderTable } from "@/components/admin/AdminOrderTable";

const ORDER_FILTERS = ["All", "Active", "Needs dispatch", "Delivered", "Cancelled"] as const;

function matchesFilter(status: string, filter: string): boolean {
  if (filter === "All") return true;
  if (filter === "Needs dispatch") return status === "needs_dispatch" || status === "ready";
  if (filter === "Delivered") {
    return status === "delivered" || status === "cash_collected" || status === "cash_remitted";
  }
  if (filter === "Cancelled") {
    return status === "cancelled" || status === "refused_at_door" || status === "failed_delivery";
  }
  return !["delivered", "cash_collected", "cash_remitted", "cancelled"].includes(status);
}

export function AdminOrdersTab({
  orders,
  onRefresh,
}: {
  orders: AdminOrderDTO[];
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("All");
  const [query, setQuery] = useState("");
  const [note, setNote] = useState("");
  const [savingNote, setSavingNote] = useState(false);
  const [actionReason, setActionReason] = useState("");
  const [busyAction, setBusyAction] = useState<"cancel" | "strike" | null>(null);

  const filtered = orders.filter((item) => {
    if (!matchesFilter(item.status, filter)) return false;
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return (
      item.order_code.toLowerCase().includes(q) ||
      item.buyer_name.toLowerCase().includes(q) ||
      item.vendor_name.toLowerCase().includes(q) ||
      item.recipient_name.toLowerCase().includes(q)
    );
  });

  const order = orders.find((item) => item.id === selected) ?? null;

  const handleAddNote = async () => {
    if (!order || !note.trim()) return;
    setSavingNote(true);
    try {
      await apiFetch(`/v1/admin/orders/${order.id}/note`, {
        method: "POST",
        body: JSON.stringify({ note: note.trim() }),
      });
      setNote("");
      showNotice("Support note appended to order history.");
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to save note.");
    } finally {
      setSavingNote(false);
    }
  };

  const handleOrderAction = async (action: "cancel" | "strike") => {
    if (!order || !actionReason.trim()) return;
    setBusyAction(action);
    try {
      await apiFetch(`/v1/admin/orders/${order.id}/${action}`, {
        method: "POST",
        body: JSON.stringify({ reason: actionReason.trim() }),
      });
      setActionReason("");
      showNotice(action === "cancel" ? "Order cancelled." : "COD strike recorded.");
      await onRefresh();
    } catch (err) {
      showNotice(
        err instanceof ApiClientError
          ? err.message
          : action === "cancel"
            ? "Unable to cancel order."
            : "Unable to record COD strike.",
      );
    } finally {
      setBusyAction(null);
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
          placeholder="Search order, buyer, vendor…"
        />
      </div>
      <section className={dataCardClass}>
        <AdminOrderTable orders={filtered} onSelect={setSelected} />
      </section>
      {order && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>Order detail</span>
            <h2 className="font-serif text-[30px] font-normal">{order.order_code}</h2>
            <div className="mb-7 mt-5 grid grid-cols-2 gap-[9px]">
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Buyer</small>
                <strong className="text-[10px]">{order.buyer_name || "—"}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Vendor</small>
                <strong className="text-[10px]">{order.vendor_name || "—"}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Fulfillment</small>
                <strong className="text-[10px]">{order.status.replaceAll("_", " ")}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Payer mode</small>
                <strong className="text-[10px]">{order.payer_mode.replaceAll("_", " ")}</strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Window</small>
                <strong className="text-[10px]">
                  {new Date(order.window_start).toLocaleTimeString([], {
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                  –
                  {new Date(order.window_end).toLocaleTimeString([], {
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                </strong>
              </span>
              <span className="flex flex-col rounded-[8px] bg-warm p-3">
                <small className="mb-1 text-[7px] text-muted">Exact total</small>
                <strong className="text-[10px]">
                  {peso(Math.round(order.total_centavos / 100))}
                </strong>
              </span>
            </div>
            <h3>Immutable event history</h3>
            <div>
              {order.events.map((ev, idx) => (
                <p
                  className="m-0 flex items-center gap-2 border-b border-line py-2.5 text-[9px]"
                  key={`${ev.created_at}-${idx}`}
                >
                  <i className="h-[7px] w-[7px] rounded-full bg-burgundy" />
                  <span>
                    {new Date(ev.created_at).toLocaleTimeString([], {
                      hour: "numeric",
                      minute: "2-digit",
                    })}{" "}
                    · {ev.to_status.replaceAll("_", " ")}
                    {ev.reason ? ` (${ev.reason})` : ""}
                  </span>
                </p>
              ))}
            </div>
            <input
              className={`${fieldInputClass} mt-4`}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Write support note to append…"
            />
            <input
              className={`${fieldInputClass} mt-2`}
              value={actionReason}
              onChange={(e) => setActionReason(e.target.value)}
              placeholder="Reason for cancellation or COD strike…"
            />
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => setSelected(null)}
            >
              Close
            </button>
            <button
              className={buttonClass()}
              disabled={savingNote || !note.trim()}
              onClick={() => void handleAddNote()}
            >
              {savingNote ? "Saving…" : "Add support note"}
            </button>
            {["draft", "pending_confirmation", "awaiting_vendor", "accepted", "preparing", "ready", "rider_assigned", "needs_dispatch", "failed_delivery"].includes(order.status) && (
              <button
                className={buttonClass({ variant: "secondary" })}
                disabled={busyAction !== null || !actionReason.trim()}
                onClick={() => void handleOrderAction("cancel")}
              >
                {busyAction === "cancel" ? "Cancelling…" : "Cancel order"}
              </button>
            )}
            {order.payer_mode !== "buyer_prepay" && (
              <button
                className={buttonClass({ variant: "secondary" })}
                disabled={busyAction !== null || !actionReason.trim()}
                onClick={() => void handleOrderAction("strike")}
              >
                {busyAction === "strike" ? "Recording…" : "Record COD strike"}
              </button>
            )}
          </div>
        </div>
      )}
    </>
  );
}
