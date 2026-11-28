"use client";

import { AuthProvider } from "@/providers/AuthProvider";
import { CartProvider } from "@/providers/CartProvider";
import { GiftSessionProvider } from "@/providers/GiftSessionProvider";
import { NoticeProvider } from "@/providers/NoticeProvider";

export function AppProviders({ children }: { children: React.ReactNode }) {
  return (
    <NoticeProvider>
      <AuthProvider>
        <GiftSessionProvider>
          <CartProvider>{children}</CartProvider>
        </GiftSessionProvider>
      </AuthProvider>
    </NoticeProvider>
  );
}
