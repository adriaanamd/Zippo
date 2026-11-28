export type StatMetric = {
  label: string;
  value: string;
  note?: string;
};

export type PayoutStatement = {
  id: string;
  period: string;
  orders: string;
  deductions: string;
  netPayout: string;
  status: string;
};

export type OnboardingStep = {
  title: string;
  note: string;
};
