export type AdminCustomer = {
  name: string;
  phone: string;
  history: string;
  codRecord: string;
  limit: string;
};

export type AdminVendorRecord = {
  shop: string;
  category: string;
  area: string;
  status: string;
  catalog: string;
};

export type AdminRiderRecord = {
  name: string;
  shift: string;
  jobs: string;
  cashHeld: string;
  verification: string;
};

export type ServiceZone = {
  name: string;
  feeNote: string;
};

export type AdminNotification = {
  title: string;
  status: "Delivered" | "Retrying";
  time: string;
};

export type ConfigVersion = {
  version: string;
  meta: string;
  summary: string;
};

export type AuditEvent = {
  time: string;
  actor: string;
  action: string;
  reference: string;
  summary: string;
};

export type LedgerEntry = {
  id: string;
  account: string;
  reference: string;
  debit: string;
  credit: string;
  status: string;
};

export type IntelligenceModule = {
  code: string;
  title: string;
  value: string;
  note: string;
  latency: string;
};
