"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { Gift } from "@/types/gift";
import { readSavedGifts, writeSavedGifts } from "@/lib/storage/savedStorage";
import { useNotice } from "@/providers/NoticeProvider";

type SavedGiftsContextValue = {
  savedGifts: Gift[];
  isSaved: (giftId: string) => boolean;
  toggleSave: (gift: Gift) => void;
  removeSaved: (giftId: string) => void;
};

const SavedGiftsContext = createContext<SavedGiftsContextValue | null>(null);

export function SavedGiftsProvider({ children }: { children: React.ReactNode }) {
  const { showNotice } = useNotice();
  const [savedGifts, setSavedGifts] = useState<Gift[]>([]);

  useEffect(() => {
    setSavedGifts(readSavedGifts());
  }, []);

  const isSaved = useCallback(
    (giftId: string) => savedGifts.some((item) => item.id === giftId),
    [savedGifts],
  );

  const toggleSave = useCallback(
    (gift: Gift) => {
      const exists = savedGifts.some((item) => item.id === gift.id);
      const next = exists
        ? savedGifts.filter((item) => item.id !== gift.id)
        : [gift, ...savedGifts];
      setSavedGifts(next);
      writeSavedGifts(next);
      showNotice(
        exists
          ? `Removed ${gift.name} from saved gifts.`
          : `Saved ${gift.name} for later.`,
      );
    },
    [savedGifts, showNotice],
  );

  const removeSaved = useCallback(
    (giftId: string) => {
      const next = savedGifts.filter((item) => item.id !== giftId);
      setSavedGifts(next);
      writeSavedGifts(next);
    },
    [savedGifts],
  );

  return (
    <SavedGiftsContext.Provider value={{ savedGifts, isSaved, toggleSave, removeSaved }}>
      {children}
    </SavedGiftsContext.Provider>
  );
}

export function useSavedGifts(): SavedGiftsContextValue {
  const ctx = useContext(SavedGiftsContext);
  if (!ctx) throw new Error("useSavedGifts must be used within SavedGiftsProvider");
  return ctx;
}
