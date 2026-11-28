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

export const GIFTS: Gift[] = [
  {
    id: "g1",
    name: "Blush Garden Bouquet",
    shop: "Harbor Blooms",
    category: "Flowers",
    price: 480,
    reason: "A warm birthday pick for someone special",
    prep: "Ready in 45 min",
    tone: "blush",
  },
  {
    id: "g2",
    name: "Celebration Mini Cake",
    shop: "Mila’s Bakehouse",
    category: "Cakes",
    price: 520,
    reason: "Festive, shareable, and within your gift budget",
    prep: "Ready in 2 hrs",
    tone: "cream",
  },
  {
    id: "g3",
    name: "Cacao Keepsake Box",
    shop: "Subic Cacao Co.",
    category: "Chocolates",
    price: 395,
    reason: "Thoughtful and easy to enjoy together",
    prep: "Ready in 30 min",
    tone: "cocoa",
  },
  {
    id: "g4",
    name: "Slow Morning Set",
    shop: "Sunday Studio",
    category: "Gift Sets",
    price: 780,
    reason: "A calm, useful gift for a close friend",
    prep: "Ready in 1 hr",
    tone: "sage",
  },
  {
    id: "g5",
    name: "Classic Red Roses",
    shop: "Harbor Blooms",
    category: "Flowers",
    price: 920,
    reason: "A timeless anniversary gesture",
    prep: "Ready in 1 hr",
    tone: "red",
  },
  {
    id: "g6",
    name: "Butter Cookie Tin",
    shop: "Mila’s Bakehouse",
    category: "Pastries",
    price: 260,
    reason: "A cheerful thank-you under ₱300",
    prep: "Ready now",
    tone: "gold",
  },
];
