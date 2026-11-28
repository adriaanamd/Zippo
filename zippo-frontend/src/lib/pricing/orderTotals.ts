import type { OrderTotals } from "@/types/order";

export const DELIVERY_FEE = 60;
export const SERVICE_FEE = 15;

/** Computes COD checkout subtotal, fees, and exact cash due. */
export function calculateOrderTotals(giftPrice: number): OrderTotals {
  return {
    subtotal: giftPrice,
    deliveryFee: DELIVERY_FEE,
    serviceFee: SERVICE_FEE,
    total: giftPrice + DELIVERY_FEE + SERVICE_FEE,
  };
}
