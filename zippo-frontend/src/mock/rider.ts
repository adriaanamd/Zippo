import type {
  CashLedgerEntry,
  NearbyRiderJob,
  RiderDocument,
  RiderHistoryItem,
} from "@/types/rider";

export const RIDER_TABS: string[] = ["Home", "Jobs", "Cash", "History", "Profile"];

export const RIDER_JOB_STAGES: string[] = [
  "Go to pickup",
  "Confirm pickup",
  "Deliver gift",
  "Collect cash",
  "Complete",
];

export const RIDER_NEARBY_JOBS: NearbyRiderJob[] = [
  { vendor: "Harbor Blooms", area: "Kalaklan", distance: "3.2 km", pay: "₱95" },
  { vendor: "Subic Cacao Co.", area: "Barretto", distance: "5.8 km", pay: "₱140" },
];

export const RIDER_CASH_LEDGER: CashLedgerEntry[] = [
  { orderId: "ZP-240117", payer: "Buyer at drop-off", amount: "₱610", status: "Collected" },
  { orderId: "ZP-240116", payer: "Recipient", amount: "₱470", status: "Collected" },
];

export const RIDER_HISTORY_JOBS: RiderHistoryItem[] = [
  {
    orderId: "ZP-240115",
    route: "Mila’s Bakehouse → Gordon Heights",
    timestamp: "Nov 28 · 3:14 PM",
    pay: "₱110",
  },
  {
    orderId: "ZP-240109",
    route: "Harbor Blooms → Barretto",
    timestamp: "Nov 27 · 5:42 PM",
    pay: "₱135",
  },
  {
    orderId: "ZP-240103",
    route: "Subic Cacao → East Bajac-Bajac",
    timestamp: "Nov 26 · 11:18 AM",
    pay: "₱95",
  },
];

export const RIDER_DOCUMENTS: RiderDocument[] = [
  { title: "Driver’s license", status: "Verified · expires Jun 2028" },
  { title: "Motorcycle registration", status: "Verified · expires Feb 2027" },
  { title: "Government ID", status: "Verified Nov 2026" },
];
