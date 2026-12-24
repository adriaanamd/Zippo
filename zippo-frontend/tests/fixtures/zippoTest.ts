import { test as base, expect, type Page, type Route } from "@playwright/test";
import {
  makeAuthPayload,
  MOCK_ADDRESSES,
  MOCK_ADMIN_OVERVIEW,
  MOCK_CATALOG_SUMMARY,
  MOCK_DELIVERY_QUOTE,
  MOCK_GIFT_REQUEST_RESPONSE,
  MOCK_ORDER,
  MOCK_PRODUCTS,
  MOCK_RIDER_DASHBOARD,
  MOCK_USERS,
  MOCK_VENDOR_PAYOUTS,
  MOCK_VENDOR_PROFILE,
  MOCK_VENDORS,
} from "./mockData";

const TRANSPARENT_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=",
  "base64",
);

export type MockRole = keyof typeof MOCK_USERS;

export type ZippoApiOptions = {
  role?: MockRole;
  unauthenticatedOrders?: boolean;
  customHandler?: (route: Route, pathname: string, method: string) => Promise<boolean>;
};

export async function stubMapTiles(page: Page): Promise<void> {
  await page.route("**/*tile.openstreetmap.org/**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "image/png",
      body: TRANSPARENT_PNG,
    });
  });
}

export async function seedAuthSession(page: Page, role: MockRole): Promise<void> {
  const payload = makeAuthPayload(role);
  await page.addInitScript(
    ({ token, user }) => {
      window.sessionStorage.setItem("zippo_access_token", token);
      window.sessionStorage.setItem("zippo_auth_user", JSON.stringify(user));
    },
    { token: payload.access_token, user: payload.user },
  );
}

export async function mockZippoApi(page: Page, options: ZippoApiOptions = {}): Promise<void> {
  const activeRole = options.role ?? "buyer";

  await page.route("**/api/zippo/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const pathname = url.pathname.replace(/^\/api\/zippo/, "");
    const method = request.method();

    if (options.customHandler && (await options.customHandler(route, pathname, method))) {
      return;
    }

    const json = (body: unknown, status = 200) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    // Auth endpoints
    if (pathname === "/v1/auth/login" && method === "POST") {
      const body = request.postDataJSON() as { email?: string } | null;
      const email = body?.email ?? "";
      if (email.includes("ops@")) return json(makeAuthPayload("admin"));
      if (email.includes("florist@")) return json(makeAuthPayload("vendor"));
      if (email.includes("rider")) return json(makeAuthPayload("rider"));
      return json(makeAuthPayload("buyer"));
    }
    if (
      (pathname === "/v1/auth/register" ||
        pathname === "/v1/auth/register-vendor" ||
        pathname === "/v1/auth/register-rider") &&
      method === "POST"
    ) {
      const mappedRole: MockRole = pathname.endsWith("-vendor")
        ? "vendor"
        : pathname.endsWith("-rider")
          ? "rider"
          : "buyer";
      return json(makeAuthPayload(mappedRole), 201);
    }
    if (pathname === "/v1/auth/refresh" && method === "POST") {
      return json({ error: { code: "unauthorized", message: "No refresh cookie" } }, 401);
    }

    // Public catalog
    if (pathname === "/v1/catalog/summary" && method === "GET") {
      return json(MOCK_CATALOG_SUMMARY);
    }
    if (pathname === "/v1/products" && method === "GET") {
      const budgetMax = url.searchParams.get("budget_max_centavos");
      const vendorId = url.searchParams.get("vendor_id");
      let list = MOCK_PRODUCTS;
      if (budgetMax) {
        const cap = Number(budgetMax);
        list = list.filter((item) => item.price_centavos <= cap);
      }
      if (vendorId) {
        list = list.filter((item) => item.vendor_id === vendorId);
      }
      return json(list);
    }
    if (pathname.startsWith("/v1/products/") && method === "GET") {
      const id = decodeURIComponent(pathname.replace("/v1/products/", ""));
      const found = MOCK_PRODUCTS.find((item) => item.id === id);
      if (!found) {
        return json({ error: { code: "not_found", message: "Product not found" } }, 404);
      }
      return json(found);
    }
    if (pathname.startsWith("/v1/vendors/") && method === "GET") {
      const id = decodeURIComponent(pathname.replace("/v1/vendors/", ""));
      const found = MOCK_VENDORS.find((item) => item.id === id);
      if (!found) {
        return json({ error: { code: "not_found", message: "Vendor not found" } }, 404);
      }
      return json(found);
    }

    // Intelligence & quotes
    if (pathname === "/v1/gift-requests" && method === "POST") {
      return json(MOCK_GIFT_REQUEST_RESPONSE);
    }
    if (pathname === "/v1/recommendations/click" && method === "POST") {
      return route.fulfill({ status: 204 });
    }
    if (pathname === "/v1/delivery/quote" && method === "POST") {
      return json(MOCK_DELIVERY_QUOTE);
    }

    // User profile & account
    if (pathname === "/v1/me" && method === "GET") {
      return json(MOCK_USERS[activeRole]);
    }
    if (pathname === "/v1/me" && method === "PATCH") {
      const patch = (request.postDataJSON() as Record<string, unknown> | null) ?? {};
      return json({ ...MOCK_USERS[activeRole], ...patch });
    }
    if (pathname === "/v1/me/phone/otp" && method === "POST") {
      return json({ sent: true });
    }
    if (pathname === "/v1/me/phone/verify" && method === "POST") {
      return json({ ...MOCK_USERS[activeRole], phone_verified: true });
    }
    if (pathname === "/v1/me/addresses" && method === "GET") {
      return json(MOCK_ADDRESSES);
    }
    if (pathname === "/v1/me/addresses" && method === "POST") {
      const payload = (request.postDataJSON() as Record<string, unknown> | null) ?? {};
      return json({ id: "addr-new", ...payload }, 201);
    }
    if (pathname === "/v1/me/sessions" && method === "GET") {
      return json([
        {
          id: "sess-1",
          device_label: "Playwright Chromium",
          expires_at: new Date(Date.now() + 7 * 86400_000).toISOString(),
          revoked_at: null,
        },
      ]);
    }
    if (pathname.startsWith("/v1/me/sessions/") && method === "DELETE") {
      return route.fulfill({ status: 204 });
    }
    if (pathname === "/v1/me/consents" && method === "GET") {
      return json({
        consents: {
          order_updates: true,
          delivery_reminders: true,
          occasion_reminders: false,
        },
      });
    }
    if (pathname === "/v1/me/consents" && method === "PUT") {
      return json({ ok: true });
    }

    // Orders
    if (pathname === "/v1/orders" && method === "GET") {
      if (options.unauthenticatedOrders) {
        return json({ error: { code: "unauthorized", message: "Sign in required" } }, 401);
      }
      return json([MOCK_ORDER]);
    }
    if (pathname === "/v1/orders" && method === "POST") {
      if (options.unauthenticatedOrders) {
        return json({ error: { code: "unauthorized", message: "Sign in required" } }, 401);
      }
      const body = (request.postDataJSON() as Record<string, unknown> | null) ?? {};
      const isSurprise = Boolean(body.is_surprise);
      const isPrepay = body.payer_mode === "buyer_prepay";
      const totalCentavos = isPrepay ? MOCK_ORDER.total_centavos + 3500 : MOCK_ORDER.total_centavos;
      return json(
        {
          ...MOCK_ORDER,
          payer_mode: String(body.payer_mode ?? "buyer_dropoff"),
          recipient_name: String(body.recipient_name ?? MOCK_ORDER.recipient_name),
          is_surprise: isSurprise,
          recipient_pin: isSurprise ? null : "4821",
          prepay_fee_centavos: isPrepay ? 3500 : 0,
          total_centavos: totalCentavos,
          total_php: totalCentavos / 100,
        },
        201,
      );
    }
    if (pathname.match(/^\/v1\/orders\/[^/]+\/track$/) && method === "GET") {
      return route.fulfill({
        status: 200,
        contentType: "text/event-stream",
        body: `data: ${JSON.stringify({ status: MOCK_ORDER.status, rider_location: null })}\n\n`,
      });
    }

    // Vendor portal
    if (pathname === "/v1/vendor/profile" && method === "GET") {
      return json(MOCK_VENDOR_PROFILE);
    }
    if (pathname === "/v1/vendor/profile" && method === "PATCH") {
      const body = (request.postDataJSON() as Record<string, unknown> | null) ?? {};
      return json({ ...MOCK_VENDOR_PROFILE, ...body });
    }
    if (pathname === "/v1/vendor/orders" && method === "GET") {
      return json([MOCK_ORDER]);
    }
    if (pathname === "/v1/vendor/products" && method === "GET") {
      return json(MOCK_PRODUCTS.filter((p) => p.vendor_id === "vendor-flora"));
    }
    if (pathname === "/v1/vendor/documents" && method === "GET") {
      return json([]);
    }
    if (pathname === "/v1/vendor/payouts/summary" && method === "GET") {
      return json(MOCK_VENDOR_PAYOUTS);
    }

    // Rider portal
    if (pathname === "/v1/rider/dashboard" && method === "GET") {
      return json(MOCK_RIDER_DASHBOARD);
    }
    if (pathname === "/v1/rider/shift" && method === "POST") {
      return json({ ok: true });
    }
    if (pathname === "/v1/rider/profile" && method === "GET") {
      return json({
        id: "rider-1",
        full_name: "Kuya Bong",
        vehicle_type: "motorcycle",
        capacity_units: 4,
        verification_status: "verified",
        documents: [],
      });
    }
    if (pathname === "/v1/rider/remittances" && method === "GET") {
      return json([]);
    }

    // Admin portal
    if (pathname === "/v1/admin/overview" && method === "GET") {
      return json(MOCK_ADMIN_OVERVIEW);
    }
    if (pathname.startsWith("/v1/admin/") && method === "GET") {
      return json([]);
    }

    return json({ error: { code: "unmocked", message: `Unmocked ${method} ${pathname}` } }, 404);
  });
}

type ZippoFixtures = {
  allowConsoleErrors: boolean;
  pageErrors: string[];
};

export const test = base.extend<ZippoFixtures>({
  allowConsoleErrors: [false, { option: true }],
  pageErrors: [
    async ({ page, allowConsoleErrors }, use) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => {
        errors.push(`pageerror: ${error.message}`);
      });
      page.on("console", (msg) => {
        if (msg.type() !== "error") return;
        const text = msg.text();
        // Ignore expected failed network logs when a test intentionally mocks 4xx/5xx responses.
        if (allowConsoleErrors || text.includes("Failed to load resource")) return;
        errors.push(`console.error: ${text}`);
      });
      await stubMapTiles(page);
      await use(errors);
      expect(errors, `Unexpected browser errors:\n${errors.join("\n")}`).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };
