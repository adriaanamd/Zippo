"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Gift } from "@/types/gift";
import { readStoredCart, writeStoredCart } from "@/lib/storage/cartStorage";
import { useNotice } from "@/providers/NoticeProvider";

type CartContextValue = {
  cart: Gift | null;
  addToCart: (gift: Gift) => void;
};

const CartContext = createContext<CartContextValue | null>(null);

export function CartProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { showNotice } = useNotice();
  const [cart, setCart] = useState<Gift | null>(null);

  useEffect(() => {
    setCart(readStoredCart());
  }, []);

  const addToCart = useCallback(
    (gift: Gift) => {
      setCart(gift);
      writeStoredCart(gift);
      showNotice(`${gift.name} added to your one-shop cart.`);
      router.push("/cart");
    },
    [router, showNotice],
  );

  return <CartContext.Provider value={{ cart, addToCart }}>{children}</CartContext.Provider>;
}

export function useCart(): CartContextValue {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart must be used within CartProvider");
  return ctx;
}
