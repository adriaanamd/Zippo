"use client";

import { useEffect, useState } from "react";
import type { BackendOrder } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  cardHeadingClass,
  countBadgeClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  tableRowClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type VendorOrderInboxProps = {
  orders: BackendOrder[];
  onTransition: (orderId: string, status: string, reason?: string) => Promise<void>;
};

const REJECT_REASONS = ["Out of ingredients", "Kitchen at full capacity", "Closing soon"];

function formatCountdown(deadlineIso: string | null | undefined, nowMs: number): string | null {
  if (!deadlineIso) return null;
  const diffSec = Math.max(0, Math.floor((new Date(deadlineIso).getTime() - nowMs) / 1000));
  const mins = Math.floor(diffSec / 60);
  const secs = diffSec % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export function VendorOrderInbox({ orders, onTransition }: VendorOrderInboxProps) {
  const { showNotice } = useNotice();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [nowMs, setNowMs] = useState(() => Date.now());
  const awaiting = orders.filter((o) => o.status === "awaiting_vendor");
  const featured = awaiting[0] ?? null;

  useEffect(() => {
    if (awaiting.length === 0) return;
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [awaiting.length]);

  const runAction = async (orderId: string, status: string, reason: string) => {
    setBusyId(orderId);
    try {
      await onTransition(orderId, status, reason);
      setRejectingId(null);
      setRejectReason("");
      showNotice(`Order updated to ${status.replaceAll("_", " ")}.`);
    } catch (err) {
      showNotice(err instanceof Error ? err.message : "Failed to update order.");
    } finally {
      setBusyId(null);
    }
  };

  const countdown = featured ? formatCountdown(featured.vendor_accept_deadline, nowMs) : null;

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
              <div className="flex items-center gap-2">
                <StatusPill urgent>Awaiting acceptance</StatusPill>
                {countdown && (
                  <span className="rounded-full bg-[#fff2dc] px-2 py-0.5 text-[9px] font-bold text-[#8b5808]">
                    Accept within {countdown}
                  </span>
                )}
              </div>
              <h3 className="mb-1 mt-[9px] text-[13px]">
                {featured.order_code} · {featured.product_name || featured.recipient_name}
              </h3>
              <p className="m-0 text-[9px] text-muted">
                Window{" "}
                {new Date(featured.window_start).toLocaleTimeString([], {
                  hour: "numeric",
                  minute: "2-digit",
                })}
                {" · "}Cash due {peso(Math.round(featured.total_php))}
              </p>
            </div>
            <strong>{peso(Math.round(featured.subtotal_centavos / 100))}</strong>
          </div>
          {rejectingId === featured.id ? (
            <div className="mt-3 rounded-[8px] border border-line bg-white p-3">
              <div className="mb-2 flex flex-wrap gap-1.5">
                {REJECT_REASONS.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setRejectReason(preset)}
                    className="rounded-full border border-line bg-warm px-2 py-0.5 text-[8px] font-bold text-ink"
                  >
                    {preset}
                  </button>
                ))}
              </div>
              <input
                className={fieldInputClass}
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                placeholder="Enter rejection reason for buyer…"
              />
              <div className="mt-2.5 flex justify-end gap-2">
                <button
                  className={buttonClass({ variant: "secondary", size: "compact" })}
                  type="button"
                  onClick={() => setRejectingId(null)}
                >
                  Back
                </button>
                <button
                  className={buttonClass({ size: "compact" })}
                  disabled={busyId === featured.id || !rejectReason.trim()}
                  onClick={() =>
                    void runAction(featured.id, "cancelled", rejectReason.trim())
                  }
                >
                  Confirm reject
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-[15px] flex justify-end gap-2">
              <button
                className={buttonClass({ variant: "secondary", size: "compact" })}
                disabled={busyId === featured.id}
                onClick={() => {
                  setRejectingId(featured.id);
                  setRejectReason("");
                }}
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
          )}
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
