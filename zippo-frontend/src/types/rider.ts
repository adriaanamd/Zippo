export type NearbyRiderJob = {
  vendor: string;
  area: string;
  distance: string;
  pay: string;
};

export type CashLedgerEntry = {
  orderId: string;
  payer: string;
  amount: string;
  status: string;
};

export type RiderHistoryItem = {
  orderId: string;
  route: string;
  timestamp: string;
  pay: string;
};

export type RiderDocument = {
  title: string;
  status: string;
};
