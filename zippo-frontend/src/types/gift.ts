export type GiftCategory = "All" | "Flowers" | "Cakes" | "Chocolates" | "Gift Sets" | "Pastries";

export type Gift = {
  id: string;
  name: string;
  shop: string;
  category: Exclude<GiftCategory, "All">;
  price: number;
  reason: string;
  prep: string;
  tone: string;
};
