import type { Gift, GiftCategory } from "@/types/gift";

export const GIFT_CATEGORIES: GiftCategory[] = [
  "All",
  "Flowers",
  "Cakes",
  "Chocolates",
  "Gift Sets",
  "Pastries",
];

export const LANDING_OCCASIONS: string[] = [
  "Birthday",
  "Anniversary",
  "Graduation",
  "Congratulations",
  "Thank you",
  "Just because",
];

// Kept as an empty compatibility export for legacy vendor UI imports.
// Catalog records are loaded from the backend database, never from this file.
export const GIFTS: Gift[] = [];
