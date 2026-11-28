import type { Gift } from "@/types/gift";

const CART_STORAGE_KEY = "zippo-cart";

/** Reads the persisted single-shop gift selection from localStorage safely. */
export function readStoredCart(): Gift | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(CART_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Gift) : null;
  } catch {
    return null;
  }
}

/** Persists the selected gift to localStorage. */
export function writeStoredCart(gift: Gift): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(gift));
}

/** Clears the persisted gift selection from localStorage. */
export function clearStoredCart(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(CART_STORAGE_KEY);
}
