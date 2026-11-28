export type PayerOptionId = "buyer-dropoff" | "prepay" | "recipient";

export type PayerOption = {
  id: PayerOptionId;
  title: string;
  copy: string;
};

export type Order = {
  id: string;
  buyer: string;
  item: string;
  vendor: string;
  total: number;
  status: string;
  cash: string;
  window: string;
};

export type OrderTotals = {
  subtotal: number;
  deliveryFee: number;
  serviceFee: number;
  total: number;
};
