export type DeliverySlot = {
  label: string;
  note: string;
};

export type GiftRequest = {
  occasion: string;
  relationship: string;
  interests: string;
  budget: number;
  area: string;
  date: string;
  address: string;
  slot: string;
};
