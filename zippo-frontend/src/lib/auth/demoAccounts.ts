import type { DemoAccount } from "@/types/auth";

export const DEMO_ACCOUNTS: DemoAccount[] = [
  {
    role: "buyer",
    title: "Buyer",
    copy: "Shop, checkout, and track gifts",
    href: "/app/recommendations",
    initials: "B",
  },
  {
    role: "vendor",
    title: "Vendor",
    copy: "Manage orders, products, and payouts",
    href: "/vendor/dashboard",
    initials: "V",
  },
  {
    role: "rider",
    title: "Rider",
    copy: "Accept jobs and manage cash",
    href: "/rider/dashboard",
    initials: "R",
  },
  {
    role: "admin",
    title: "Operations",
    copy: "Dispatch, reconcile, and inspect",
    href: "/admin/dashboard",
    initials: "O",
  },
];
