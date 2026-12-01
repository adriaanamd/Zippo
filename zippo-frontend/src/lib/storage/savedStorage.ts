import type { Gift } from "@/types/gift";

const SAVED_STORAGE_KEY = "zippo-saved-gifts";

/** Reads the buyer's saved/bookmarked gifts from localStorage safely. */
export function readSavedGifts(): Gift[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(SAVED_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as Gift[]) : [];
  } catch {
    return [];
  }
}

/** Persists the saved/bookmarked gifts list to localStorage. */
export function writeSavedGifts(gifts: Gift[]): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(SAVED_STORAGE_KEY, JSON.stringify(gifts));
}
