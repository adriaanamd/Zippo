import type { Gift, GiftCategory } from "@/types/gift";

export type ApiUser = {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  phone_verified: boolean;
  roles: string[];
};

export type AuthPayload = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: ApiUser;
};

export type BackendProduct = {
  id: string;
  vendor_id: string;
  shop_name: string;
  vendor_lat: number | null;
  vendor_lng: number | null;
  category_name: string;
  name: string;
  description: string;
  price_centavos: number;
  price_php: number;
  lead_time_minutes: number;
  stock_qty: number;
  tier: string;
  is_food: boolean;
  allergen_info: string;
  occasion_tags?: string[];
  recipient_tags?: string[];
  style_tags?: string[];
  image_url?: string | null;
  is_active?: boolean;
};

export type BackendVendor = {
  id: string;
  shop_name: string;
  description: string;
  area: string;
  address_line: string;
  lat: number;
  lng: number;
  hourly_capacity: number;
  is_local: boolean;
  approval_status: string;
  reliability_score: number;
};

export type RecommendedGiftDTO = {
  rank: number;
  product_id: string;
  vendor_id: string;
  shop_name: string;
  name: string;
  category_name: string;
  price_centavos: number;
  price_php: number;
  lead_time_minutes: number;
  explanation: string;
  m1_score: number;
  m2_score: number;
  is_exploration: boolean;
  image_url?: string | null;
};

export type GiftRequestResponse = {
  run_id: string;
  gift_request_id: string;
  top_picks: RecommendedGiftDTO[];
  all_matches_count: number;
  relaxed_criteria: string[];
  degraded_fallback: boolean;
  m1_latency_ms: number;
  m2_latency_ms: number;
};

export type DeliveryQuoteResponse = {
  feasible: boolean;
  recommended_rider_id: string | null;
  estimated_dropoff: string | null;
  feasible_rider_count: number;
  reason: string;
  delivery_fee_centavos: number;
  service_fee_centavos: number;
};

export type BackendOrder = {
  id: string;
  order_code: string;
  status: string;
  payer_mode: string;
  subtotal_centavos: number;
  delivery_fee_centavos: number;
  service_fee_centavos: number;
  prepay_fee_centavos: number;
  total_centavos: number;
  total_php: number;
  window_start: string;
  window_end: string;
  recipient_name: string;
  is_surprise: boolean;
  product_name?: string;
  vendor_name?: string;
  vendor_area?: string;
  vendor_lat?: number | null;
  vendor_lng?: number | null;
  recipient_address?: string;
  recipient_lat?: number | null;
  recipient_lng?: number | null;
  gift_message?: string;
  hide_sender_name?: boolean;
  delivery_notes?: string;
  buyer_name?: string;
  assigned_rider_name?: string | null;
  rider_lat?: number | null;
  rider_lng?: number | null;
  recipient_pin?: string | null;
  proof_photo_url?: string | null;
  vendor_accept_deadline?: string | null;
  vendor_delay_minutes?: number;
  vendor_delay_reason?: string;
  events: Array<{
    from_status: string | null;
    to_status: string;
    reason: string;
    created_at: string;
  }>;
};

export type CatalogSummary = {
  vendor_count: number;
  product_count: number;
  areas: string[];
  categories: string[];
};

export type UserAddress = {
  id: string;
  label: string;
  barangay: string;
  street_line: string;
  landmark: string;
  lat: number;
  lng: number;
};

export type ServiceZoneDTO = {
  id: string;
  name: string;
  base_fee_centavos: number;
  polygon?: Array<[number, number]>;
  is_active: boolean;
};

const ACCESS_TOKEN_KEY = "zippo_access_token";
const USER_STORAGE_KEY = "zippo_auth_user";

export function readStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

export function writeStoredAuth(token: string | null, user: ApiUser | null): void {
  if (typeof window === "undefined") return;
  if (token) window.sessionStorage.setItem(ACCESS_TOKEN_KEY, token);
  else window.sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  if (user) window.sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  else window.sessionStorage.removeItem(USER_STORAGE_KEY);
}

export function readStoredUser(): ApiUser | null {
  if (typeof window === "undefined") return null;
  const raw = window.sessionStorage.getItem(USER_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as ApiUser;
  } catch {
    return null;
  }
}

export class ApiClientError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function resolveMediaUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  if (url.startsWith("/v1/")) return `/api/zippo${url}`;
  return url;
}

/** Call FastAPI via the Next.js API-key proxy (/api/zippo/*). */
export async function apiFetch<T>(
  path: string,
  options: RequestInit & { token?: string | null; skipRefresh?: boolean } = {},
): Promise<T> {
  const { token, skipRefresh, headers, ...init } = options;
  const merged = new Headers(headers);
  if (
    !merged.has("Content-Type") &&
    init.body &&
    typeof FormData !== "undefined" &&
    !(init.body instanceof FormData)
  ) {
    merged.set("Content-Type", "application/json");
  }
  const activeToken = token ?? readStoredToken();
  if (activeToken) {
    merged.set("Authorization", `Bearer ${activeToken}`);
  }

  const res = await fetch(`/api/zippo${path}`, {
    ...init,
    headers: merged,
    credentials: "include",
  });

  if (res.status === 401 && !skipRefresh && !path.startsWith("/v1/auth/")) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return apiFetch<T>(path, { ...options, token: refreshed, skipRefresh: true });
    }
  }

  if (!res.ok) {
    let code = "http_error";
    let message = `Request failed (${res.status})`;
    try {
      const errBody = (await res.json()) as { error?: { code?: string; message?: string } };
      if (errBody.error?.code) code = errBody.error.code;
      if (errBody.error?.message) message = errBody.error.message;
    } catch {
      // ignore non-JSON error bodies
    }
    throw new ApiClientError(res.status, code, message);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

async function tryRefreshToken(): Promise<string | null> {
  try {
    const res = await fetch("/api/zippo/v1/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
      credentials: "include",
    });
    if (!res.ok) return null;
    const data = (await res.json()) as AuthPayload;
    writeStoredAuth(data.access_token, data.user);
    return data.access_token;
  } catch {
    return null;
  }
}

const CATEGORY_SET = new Set<Exclude<GiftCategory, "All">>([
  "Flowers",
  "Cakes",
  "Chocolates",
  "Gift Sets",
  "Pastries",
]);

function normalizeCategory(raw: string): Exclude<GiftCategory, "All"> {
  return CATEGORY_SET.has(raw as Exclude<GiftCategory, "All">)
    ? (raw as Exclude<GiftCategory, "All">)
    : "Gift Sets";
}

function toneForCategory(cat: Exclude<GiftCategory, "All">): string {
  switch (cat) {
    case "Flowers":
      return "blush";
    case "Cakes":
      return "cream";
    case "Chocolates":
      return "cocoa";
    case "Gift Sets":
      return "sage";
    case "Pastries":
      return "gold";
  }
}

export function mapRecommendedGift(dto: RecommendedGiftDTO): Gift {
  const category = normalizeCategory(dto.category_name);
  return {
    id: dto.product_id,
    vendorId: dto.vendor_id,
    name: dto.name,
    shop: dto.shop_name || "Local Olongapo Shop",
    category,
    price: Math.round(dto.price_php),
    priceCentavos: dto.price_centavos,
    reason: dto.explanation,
    prep: `Ready in ${dto.lead_time_minutes} min`,
    leadTimeMinutes: dto.lead_time_minutes,
    tone: toneForCategory(category),
    imageUrl: dto.image_url ?? undefined,
  };
}

export function mapBackendProduct(prod: BackendProduct): Gift {
  const category = normalizeCategory(prod.category_name);
  return {
    id: prod.id,
    vendorId: prod.vendor_id,
    vendorLat: prod.vendor_lat ?? undefined,
    vendorLng: prod.vendor_lng ?? undefined,
    name: prod.name,
    shop: prod.shop_name || "Local Olongapo Shop",
    category,
    price: Math.round(prod.price_php),
    priceCentavos: prod.price_centavos,
    reason: prod.description || `Crafted locally by ${prod.shop_name || "ZIPPO vendor"}`,
    description: prod.description || "",
    prep: `Ready in ${prod.lead_time_minutes} min`,
    leadTimeMinutes: prod.lead_time_minutes,
    stockQty: prod.stock_qty,
    tier: prod.tier,
    isFood: prod.is_food,
    allergenInfo: prod.allergen_info || "",
    occasionTags: prod.occasion_tags ?? [],
    recipientTags: prod.recipient_tags ?? [],
    styleTags: prod.style_tags ?? [],
    isActive: prod.is_active ?? true,
    tone: toneForCategory(category),
    imageUrl: prod.image_url ?? undefined,
  };
}
