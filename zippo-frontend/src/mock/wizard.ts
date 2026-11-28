import type { DeliverySlot } from "@/types/wizard";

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

export const RELATIONSHIP_OPTIONS: string[] = [
  "Partner",
  "Close friend",
  "Parent",
  "Sibling",
  "Colleague",
  "Teacher",
];

export const BUDGET_PRESETS: number[] = [300, 500, 700, 1000];

export const DELIVERY_AREAS: string[] = [
  "East Bajac-Bajac",
  "West Bajac-Bajac",
  "Barretto",
  "Kalaklan",
];

export const DELIVERY_SLOTS: DeliverySlot[] = [
  { label: "11:00 AM–12:00 PM", note: "Estimated slot" },
  { label: "2:00–3:00 PM", note: "Best availability" },
  { label: "4:30–5:30 PM", note: "Estimated slot" },
];
