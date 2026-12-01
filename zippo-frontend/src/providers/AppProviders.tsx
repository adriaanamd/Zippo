"use client";

import { AuthProvider } from "@/providers/AuthProvider";
import { CartProvider } from "@/providers/CartProvider";
import { GiftSessionProvider } from "@/providers/GiftSessionProvider";
import { NoticeProvider } from "@/providers/NoticeProvider";
import { SavedGiftsProvider } from "@/providers/SavedGiftsProvider";

export function AppProviders({ children }: { children: React.ReactNode }) {
  return (
    <NoticeProvider>
      <AuthProvider>
        <GiftSessionProvider>
          <SavedGiftsProvider>
            <CartProvider>{children}</CartProvider>
          </SavedGiftsProvider>
        </GiftSessionProvider>
      </AuthProvider>
    </NoticeProvider>
  );
}
