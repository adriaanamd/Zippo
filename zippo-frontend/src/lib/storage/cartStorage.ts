import type { CartItem, Gift } from "@/types/gift";

const CART_STORAGE_KEY = "zippo-cart";

/** Reads the persisted single-shop cart item from localStorage safely. */
export function readStoredCartItem(): CartItem | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(CART_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<CartItem> & Partial<Gift>;
    if (parsed && typeof parsed === "object" && parsed.gift && typeof parsed.gift.id === "string") {
      const qty =
        typeof parsed.quantity === "number" && parsed.quantity > 0
          ? Math.floor(parsed.quantity)
          : 1;
      return { gift: parsed.gift, quantity: qty };
    }
    // Backward compatibility with legacy raw Gift entries
    if (parsed && typeof parsed.id === "string") {
      return { gift: parsed as Gift, quantity: 1 };
    }
    return null;
  } catch {
    return null;
  }
}

/** Persists the selected gift and quantity to localStorage. */
export function writeStoredCartItem(item: CartItem): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(item));
}

/** Clears the persisted gift selection from localStorage. */
export function clearStoredCart(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(CART_STORAGE_KEY);
}
