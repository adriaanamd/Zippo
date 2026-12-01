import { apiFetch } from "@/lib/api/client";

const QUEUE_KEY = "zippo_rider_offline_queue";

export type QueuedRiderRequest = {
  id: string;
  path: string;
  method: "POST" | "PATCH";
  body?: string;
  queuedAt: string;
};

export function readOfflineQueue(): QueuedRiderRequest[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(QUEUE_KEY);
    return raw ? (JSON.parse(raw) as QueuedRiderRequest[]) : [];
  } catch {
    return [];
  }
}

function writeOfflineQueue(items: QueuedRiderRequest[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(QUEUE_KEY, JSON.stringify(items.slice(-25)));
  } catch {
    // Ignore storage quota errors
  }
}

export function enqueueRiderRequest(req: Omit<QueuedRiderRequest, "id" | "queuedAt">): void {
  const items = readOfflineQueue();
  items.push({
    ...req,
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    queuedAt: new Date().toISOString(),
  });
  writeOfflineQueue(items);
}

export async function flushRiderOfflineQueue(): Promise<number> {
  const items = readOfflineQueue();
  if (items.length === 0) return 0;
  const remaining: QueuedRiderRequest[] = [];
  let flushed = 0;

  for (let i = 0; i < items.length; i += 1) {
    const item = items[i];
    try {
      await apiFetch(item.path, {
        method: item.method,
        body: item.body,
      });
      flushed += 1;
    } catch (err) {
      // Stop on network failure and keep remaining items in order
      if (err instanceof TypeError) {
        remaining.push(...items.slice(i));
        break;
      }
      // Drop 4xx/5xx stale mutations so they don't block the queue
    }
  }
  writeOfflineQueue(remaining);
  return flushed;
}
