"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { CartItem, Gift } from "@/types/gift";
import {
  clearStoredCart,
  readStoredCartItem,
  writeStoredCartItem,
} from "@/lib/storage/cartStorage";
import { useNotice } from "@/providers/NoticeProvider";

export type AddToCartResult =
  | { status: "added" }
  | { status: "conflict"; existing: Gift };

type AddToCartOptions = {
  replace?: boolean;
  navigateToCart?: boolean;
};

type CartContextValue = {
  cart: Gift | null;
  cartItem: CartItem | null;
  quantity: number;
  addToCart: (gift: Gift, quantity?: number, options?: AddToCartOptions) => AddToCartResult;
  buyNow: (gift: Gift, quantity?: number, options?: { replace?: boolean }) => AddToCartResult;
  updateQuantity: (quantity: number) => void;
  clearCart: () => void;
};

const CartContext = createContext<CartContextValue | null>(null);

function clampQuantity(gift: Gift, requested: number): number {
  const safe = Math.max(1, Math.floor(requested));
  if (typeof gift.stockQty === "number" && gift.stockQty > 0) {
    return Math.min(safe, gift.stockQty);
  }
  return safe;
}

export function CartProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { showNotice } = useNotice();
  const [cartItem, setCartItem] = useState<CartItem | null>(null);

  useEffect(() => {
    setCartItem(readStoredCartItem());
  }, []);

  const addToCart = useCallback(
    (gift: Gift, requestedQty = 1, options?: AddToCartOptions): AddToCartResult => {
      if (cartItem && cartItem.gift.id !== gift.id && !options?.replace) {
        return { status: "conflict", existing: cartItem.gift };
      }

      const nextQuantity =
        cartItem && cartItem.gift.id === gift.id
          ? clampQuantity(gift, cartItem.quantity + requestedQty)
          : clampQuantity(gift, requestedQty);

      const nextItem: CartItem = { gift, quantity: nextQuantity };
      setCartItem(nextItem);
      writeStoredCartItem(nextItem);

      if (cartItem && cartItem.gift.id === gift.id) {
        showNotice(`Updated ${gift.name} (×${nextQuantity}) in your cart.`);
      } else {
        showNotice(`${gift.name} added to your one-shop cart.`);
      }

      if (options?.navigateToCart) {
        router.push("/cart");
      }
      return { status: "added" };
    },
    [cartItem, router, showNotice],
  );

  const buyNow = useCallback(
    (gift: Gift, requestedQty = 1, options?: { replace?: boolean }): AddToCartResult => {
      if (cartItem && cartItem.gift.id !== gift.id && !options?.replace) {
        return { status: "conflict", existing: cartItem.gift };
      }

      const nextItem: CartItem = {
        gift,
        quantity: clampQuantity(gift, requestedQty),
      };
      setCartItem(nextItem);
      writeStoredCartItem(nextItem);
      router.push("/cart");
      return { status: "added" };
    },
    [cartItem, router],
  );

  const updateQuantity = useCallback(
    (nextQty: number) => {
      if (!cartItem) return;
      const clamped = clampQuantity(cartItem.gift, nextQty);
      const nextItem: CartItem = { ...cartItem, quantity: clamped };
      setCartItem(nextItem);
      writeStoredCartItem(nextItem);
    },
    [cartItem],
  );

  const clearCart = useCallback(() => {
    setCartItem(null);
    clearStoredCart();
  }, []);

  return (
    <CartContext.Provider
      value={{
        cart: cartItem?.gift ?? null,
        cartItem,
        quantity: cartItem?.quantity ?? 0,
        addToCart,
        buyNow,
        updateQuantity,
        clearCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart(): CartContextValue {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart must be used within CartProvider");
  return ctx;
}
