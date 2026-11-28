import type { OnboardingStep, PayoutStatement } from "@/types/vendor";

export const VENDOR_TABS: string[] = [
  "Overview",
  "Orders",
  "Products",
  "Store",
  "Payouts",
  "Onboarding",
  "Settings",
];

export const VENDOR_PAYOUT_BARS: number[] = [58, 74, 42, 88, 68, 92, 54];

export const VENDOR_STATEMENTS: PayoutStatement[] = [
  {
    id: "ST-1205",
    period: "Dec 1–4",
    orders: "18",
    deductions: "₱2,144",
    netPayout: "₱18,650",
    status: "Scheduled",
  },
  {
    id: "ST-1128",
    period: "Nov 24–27",
    orders: "21",
    deductions: "₱2,460",
    netPayout: "₱20,180",
    status: "Transferred",
  },
  {
    id: "ST-1121",
    period: "Nov 17–20",
    orders: "16",
    deductions: "₱1,838",
    netPayout: "₱15,410",
    status: "Transferred",
  },
];

export const VENDOR_ONBOARDING_STEPS: OnboardingStep[] = [
  { title: "Business details", note: "Complete" },
  { title: "Shop location", note: "Complete" },
  { title: "Documents", note: "Complete" },
  { title: "Catalog review", note: "Complete" },
  { title: "Approved", note: "Approved Nov 21, 2026" },
];

export const VENDOR_ALERT_PREFERENCES: string[] = [
  "New order alert",
  "Acceptance timer warning",
  "Rider pickup update",
  "Payout statement ready",
];

export const VENDOR_VERIFICATIONS: OnboardingStep[] = [
  { title: "Barangay clearance", note: "Approved Nov 21, 2026" },
  { title: "Food safety attestation", note: "Valid until Aug 2027" },
];
