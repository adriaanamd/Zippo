import type {
  AdminCustomer,
  AdminNotification,
  AdminRiderRecord,
  AdminVendorRecord,
  AuditEvent,
  ConfigVersion,
  IntelligenceModule,
  LedgerEntry,
  ServiceZone,
} from "@/types/admin";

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

export const ADMIN_CUSTOMERS: AdminCustomer[] = [
  {
    name: "Mika Santos",
    phone: "+63 917 ••• 2048",
    history: "8 orders",
    codRecord: "0 strikes",
    limit: "₱1,500",
  },
  {
    name: "Jerome Cruz",
    phone: "+63 918 ••• 7781",
    history: "4 orders",
    codRecord: "0 strikes",
    limit: "₱1,500",
  },
  {
    name: "Ana Reyes",
    phone: "+63 905 ••• 4320",
    history: "6 orders",
    codRecord: "1 strike",
    limit: "₱1,000",
  },
  {
    name: "Rowena Lim",
    phone: "+63 917 ••• 1198",
    history: "12 orders",
    codRecord: "0 strikes",
    limit: "₱2,500",
  },
];

export const ADMIN_VENDORS: AdminVendorRecord[] = [
  {
    shop: "Harbor Blooms",
    category: "Flowers",
    area: "East Bajac-Bajac",
    status: "Pending review",
    catalog: "8 products",
  },
  {
    shop: "Mila’s Bakehouse",
    category: "Bakery",
    area: "West Bajac-Bajac",
    status: "Approved",
    catalog: "12 products",
  },
  {
    shop: "Subic Cacao Co.",
    category: "Chocolates",
    area: "Kalaklan",
    status: "Pending review",
    catalog: "6 products",
  },
  {
    shop: "Sunday Studio",
    category: "Gift sets",
    area: "Barretto",
    status: "Approved",
    catalog: "9 products",
  },
];

export const ADMIN_RIDERS: AdminRiderRecord[] = [
  {
    name: "Marco Dela Cruz",
    shift: "Online",
    jobs: "4 active",
    cashHeld: "₱1,080",
    verification: "Verified",
  },
  {
    name: "Paolo Reyes",
    shift: "On delivery",
    jobs: "2 active",
    cashHeld: "₱2,340",
    verification: "Verified",
  },
  {
    name: "Jun Santos",
    shift: "Offline",
    jobs: "0 active",
    cashHeld: "₱0",
    verification: "Pending docs",
  },
  {
    name: "Arnel Bautista",
    shift: "Online",
    jobs: "1 active",
    cashHeld: "₱4,680",
    verification: "Cash limit",
  },
];

export const ADMIN_ZONES: ServiceZone[] = [
  { name: "Central Olongapo", feeNote: "₱60 base fee" },
  { name: "Barretto & Kalaklan", feeNote: "₱80 base fee" },
  { name: "Outer pilot area", feeNote: "Request only" },
];

export const ADMIN_NOTIFICATIONS: AdminNotification[] = [
  { title: "Vendor order alert", status: "Delivered", time: "1:34 PM" },
  { title: "Late-risk customer update", status: "Retrying", time: "1:29 PM" },
  { title: "Rider offer ZP-240116", status: "Delivered", time: "1:24 PM" },
];

export const ADMIN_CONFIG_VERSIONS: ConfigVersion[] = [
  { version: "v1.4", meta: "Dec 2 · Ana Ops", summary: "Offer timeout 60s → 45s" },
  { version: "v1.3", meta: "Nov 28 · Super Admin", summary: "COD cap ₱1,200 → ₱1,500" },
  { version: "v1.2", meta: "Nov 24 · Ana Ops", summary: "Service fee ₱10 → ₱15" },
];

export const ADMIN_AUDIT_EVENTS: AuditEvent[] = [
  {
    time: "1:38 PM",
    actor: "Ana Ops",
    action: "order.reassign",
    reference: "ZP-240116",
    summary: "Rider changed after late-risk alert",
  },
  {
    time: "1:24 PM",
    actor: "System",
    action: "dispatch.quote",
    reference: "ZP-240118",
    summary: "Three feasible riders returned",
  },
  {
    time: "12:52 PM",
    actor: "Miguel Admin",
    action: "vendor.approve",
    reference: "Harbor Blooms",
    summary: "Documents verified",
  },
  {
    time: "11:40 AM",
    actor: "System",
    action: "cash.reconcile",
    reference: "REM-882",
    summary: "Variance ₱0; batch closed",
  },
];

export const ADMIN_LEDGER_ENTRIES: LedgerEntry[] = [
  {
    id: "LE-8801",
    account: "Rider cash · Marco",
    reference: "ZP-240117",
    debit: "₱610",
    credit: "—",
    status: "Posted",
  },
  {
    id: "LE-8802",
    account: "COD clearing",
    reference: "ZP-240117",
    debit: "—",
    credit: "₱610",
    status: "Posted",
  },
  {
    id: "LE-8799",
    account: "Vendor payable · Mila",
    reference: "ZP-240115",
    debit: "₱228",
    credit: "—",
    status: "Eligible",
  },
];

export const ADMIN_INTELLIGENCE_MODULES: IntelligenceModule[] = [
  {
    code: "M1",
    title: "M1 · Filter",
    value: "24 candidates",
    note: "Budget-safe and available",
    latency: "112 ms",
  },
  {
    code: "M2",
    title: "M2 · Recommend",
    value: "3 final picks",
    note: "2 vendors · 3 categories",
    latency: "286 ms",
  },
  {
    code: "M3",
    title: "M3 · Deliver",
    value: "3 feasible slots",
    note: "8 eligible riders",
    latency: "341 ms",
  },
];
