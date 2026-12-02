import type { GiftCategory } from "@/types/gift";
import type { PayerOption } from "@/types/order";
import type { DeliverySlot } from "@/types/wizard";

export const GIFT_CATEGORIES: GiftCategory[] = [
  "All",
  "Flowers",
  "Cakes",
  "Chocolates",
  "Gift Sets",
  "Pastries",
];

export const WIZARD_STEP_LABELS: string[] = [
  "Occasion",
  "Recipient",
  "Budget",
  "Delivery",
  "Review",
];

export const OCCASION_OPTIONS: string[] = [
  "Birthday",
  "Anniversary",
  "Graduation",
  "Congratulations",
  "Thank you",
  "Just because",
  "Other",
];

export const LANDING_OCCASIONS: string[] = OCCASION_OPTIONS.slice(0, 6);

export const RELATIONSHIP_OPTIONS: string[] = [
  "Partner",
  "Close friend",
  "Parent",
  "Sibling",
  "Colleague",
  "Teacher",
];

export const BUDGET_PRESETS: number[] = [300, 500, 700, 1000];

export const DELIVERY_SLOTS: DeliverySlot[] = [
  { label: "11:00 AM–12:00 PM", note: "Morning delivery window" },
  { label: "2:00–3:00 PM", note: "Afternoon delivery window" },
  { label: "4:30–5:30 PM", note: "Late afternoon window" },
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

export const VENDOR_TABS: string[] = [
  "Overview",
  "Orders",
  "Products",
  "Store",
  "Payouts",
  "Analytics",
  "Onboarding",
  "Settings",
];

export const RIDER_TABS: string[] = ["Home", "Jobs", "Cash", "History", "Profile"];

export const RIDER_JOB_STAGES: string[] = [
  "Go to pickup",
  "Confirm pickup",
  "Deliver gift",
  "Collect cash",
  "Complete",
];

export const ADMIN_TABS: string[] = [
  "Overview",
  "Live dispatch",
  "Orders",
  "Vendors",
  "Riders",
  "Customers",
  "Cash & settlements",
  "Intelligence",
  "Service zones",
  "Configuration",
  "Notifications",
  "Audit logs",
];
