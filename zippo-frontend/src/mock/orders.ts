import type { Order, PayerOption } from "@/types/order";

export const ORDERS: Order[] = [
  {
    id: "ZP-240118",
    buyer: "Mika Santos",
    item: "Blush Garden Bouquet",
    vendor: "Harbor Blooms",
    total: 555,
    status: "Preparing",
    cash: "Uncollected",
    window: "2:00–3:00 PM",
  },
  {
    id: "ZP-240117",
    buyer: "Jerome Cruz",
    item: "Celebration Mini Cake",
    vendor: "Mila’s Bakehouse",
    total: 610,
    status: "Ready for pickup",
    cash: "Collected",
    window: "1:30–2:30 PM",
  },
  {
    id: "ZP-240116",
    buyer: "Ana Reyes",
    item: "Cacao Keepsake Box",
    vendor: "Subic Cacao Co.",
    total: 470,
    status: "Out for delivery",
    cash: "Uncollected",
    window: "2:30–3:30 PM",
  },
  {
    id: "ZP-240115",
    buyer: "Rowena Lim",
    item: "Butter Cookie Tin",
    vendor: "Mila’s Bakehouse",
    total: 335,
    status: "Delivered",
    cash: "Remitted",
    window: "11:00 AM–12:00 PM",
  },
];

export const ORDER_TIMELINE_STEPS: string[] = [
  "Order placed",
  "Vendor accepted",
  "Preparing",
  "Rider pickup",
  "Delivered",
];

export const PAYER_OPTIONS: PayerOption[] = [
  {
    id: "buyer-dropoff",
    title: "Buyer at drop-off",
    copy: "You’ll be at the recipient’s location and pay upon delivery.",
  },
  {
    id: "prepay",
    title: "Buyer pre-pays in cash",
    copy: "The rider collects from you before vendor pickup. Adds a stop and ₱35 fee.",
  },
  {
    id: "recipient",
    title: "Recipient pays at drop-off",
    copy: "Requires prior recipient acceptance and may spoil a surprise.",
  },
];
