export type GiftCategory = "All" | "Flowers" | "Cakes" | "Chocolates" | "Gift Sets" | "Pastries";

export type Gift = {
  id: string;
  vendorId?: string;
  vendorLat?: number;
  vendorLng?: number;
  name: string;
  shop: string;
  category: Exclude<GiftCategory, "All">;
  price: number;
  priceCentavos?: number;
  reason: string;
  prep: string;
  leadTimeMinutes?: number;
  tone: string;
  imageUrl?: string;
};
