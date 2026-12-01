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
  description?: string;
  prep: string;
  leadTimeMinutes?: number;
  stockQty?: number;
  tier?: string;
  isFood?: boolean;
  allergenInfo?: string;
  occasionTags?: string[];
  recipientTags?: string[];
  styleTags?: string[];
  isActive?: boolean;
  tone: string;
  imageUrl?: string;
};

export type CartItem = {
  gift: Gift;
  quantity: number;
};
