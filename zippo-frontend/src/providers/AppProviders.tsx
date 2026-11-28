"use client";

import { CartProvider } from "@/providers/CartProvider";
import { NoticeProvider } from "@/providers/NoticeProvider";

export function AppProviders({ children }: { children: React.ReactNode }) {
  return (
    <NoticeProvider>
      <CartProvider>{children}</CartProvider>
    </NoticeProvider>
  );
}
