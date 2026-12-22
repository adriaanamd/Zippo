"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";

type NotificationRowDTO = {
  id: string;
  channel: string;
  template: string;
  status: string;
  payload: Record<string, unknown>;
  created_at: string;
};

export function AdminNotificationsTab() {
  const { showNotice } = useNotice();
  const [audience, setAudience] = useState("All online riders");
  const [message, setMessage] = useState("");
  const [items, setItems] = useState<NotificationRowDTO[]>([]);
  const [sending, setSending] = useState(false);

  const loadNotifications = useCallback(async () => {
    const res = await apiFetch<NotificationRowDTO[]>("/v1/admin/notifications");
    setItems(res);
  }, []);

  useEffect(() => {
    void loadNotifications().catch(() => {});
  }, [loadNotifications]);

  const handleSend = async () => {
    if (!message.trim()) return;
    setSending(true);
    try {
      const res = await apiFetch<{
        recipient_count: number;
        audience: string;
        status_counts: Record<string, number>;
      }>("/v1/admin/notifications", {
        method: "POST",
        body: JSON.stringify({ audience, message: message.trim() }),
      });
      setMessage("");
      const outcomes = Object.entries(res.status_counts)
        .map(([status, count]) => `${count} ${status}`)
        .join(", ");
      showNotice(
        res.recipient_count === 0
          ? `No eligible recipients in ${res.audience}.`
          : `Notification outcomes for ${res.recipient_count} recipient(s): ${outcomes}.`,
      );
      await loadNotifications();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to send notification.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Message center</span>
        <h2 className="mb-[7px] text-[23px]">Send operational notice</h2>
        <label className={fieldLabelClass}>
          Audience
          <select
            className={fieldInputClass}
            value={audience}
            onChange={(e) => setAudience(e.target.value)}
          >
            <option>All online riders</option>
            <option>Active vendors</option>
            <option>Buyer accounts</option>
          </select>
        </label>
        <label className={fieldLabelClass}>
          Message
          <textarea
            className={`${fieldInputClass} min-h-[100px]`}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Write an operational update…"
          />
        </label>
        <button
          className={buttonClass({ className: "mt-4" })}
          disabled={sending || !message.trim()}
          onClick={() => void handleSend()}
        >
          {sending ? "Sending…" : "Send notification"}
        </button>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Delivery log</span>
        <h2 className="mb-[7px] text-[23px]">Recent messages</h2>
        {items.length === 0 ? (
          <p className="text-[10px] text-muted">No notification records logged yet.</p>
        ) : (
          items.map((item) => (
            <div
              className="flex items-center justify-between border-b border-line py-[13px]"
              key={item.id}
            >
              <div className="flex flex-col text-[9px]">
                <strong>{item.template}</strong>
                <small className="mt-[3px] text-[7px] text-muted">
                  {new Date(item.created_at).toLocaleString()} · {item.channel}
                </small>
              </div>
              <StatusPill urgent={item.status === "retrying"}>{item.status}</StatusPill>
            </div>
          ))
        )}
      </aside>
    </div>
  );
}
