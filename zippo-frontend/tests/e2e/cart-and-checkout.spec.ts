import { expect, mockZippoApi, seedAuthSession, test } from "../fixtures/zippoTest";

test.describe("One-shop cart and COD checkout", () => {
  test("shows empty cart state when no gift is selected", async ({ page }) => {
    await mockZippoApi(page);
    await page.goto("/cart");
    await expect(page.getByRole("heading", { name: "Your gift cart is empty" })).toBeVisible();
  });

  test("enforces single-shop cart replacement modal when adding a different gift", async ({
    page,
  }) => {
    await mockZippoApi(page);
    await page.goto("/app/gifts/prod-bouquet");
    await page.getByRole("button", { name: "Add to cart" }).click();
    await expect(page.getByRole("button", { name: /Cart 1/ })).toBeVisible();

    await page.goto("/app/gifts/prod-choco");
    await page.getByRole("button", { name: "Add to cart" }).click();

    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await expect(dialog.getByText(/Blush Rose Mini Bouquet/)).toBeVisible();
    await expect(dialog.getByText(/Tablea Truffle Gift Box/)).toBeVisible();

    await dialog.getByRole("button", { name: "Replace & add to cart" }).click();
    await expect(dialog).toBeHidden();
    await page.goto("/cart");
    await expect(page.getByRole("link", { name: "Tablea Truffle Gift Box" }).first()).toBeVisible();
  });

  test("places an idempotent COD order with pre-pay fee and suppresses PIN on surprise gifts", async ({
    page,
  }) => {
    let capturedOrderPayload: Record<string, unknown> | null = null;
    let capturedIdempotencyKey: string | null = null;

    await seedAuthSession(page, "buyer");
    await mockZippoApi(page, {
      customHandler: async (route, pathname, method) => {
        if (pathname === "/v1/orders" && method === "POST") {
          capturedOrderPayload = route.request().postDataJSON() as Record<string, unknown>;
          capturedIdempotencyKey = route.request().headers()["idempotency-key"] ?? null;
        }
        return false;
      },
    });

    await page.goto("/app/gifts/prod-bouquet");
    await page.getByRole("button", { name: "Buy now" }).click();
    await expect(page).toHaveURL(/\/cart$/);

    await page.getByLabel(/Gift note/i).fill("Happy birthday, Alex!");
    await page.getByLabel(/Hide my name on the gift card/i).check();
    await page.getByRole("button", { name: "Continue to COD checkout" }).click();

    await expect(page).toHaveURL(/\/checkout$/);
    await expect(page.getByText(/M3 delivery quote: On-time window feasible/i)).toBeVisible();

    // Pre-pay cash option adds ₱35 stop fee and displays pre-pay address input
    await page.getByText("Buyer pre-pays in cash").click();
    await expect(page.getByText("Pre-pay stop fee")).toBeVisible();
    await page.getByLabel(/Your cash-pickup address/i).fill("SM City Olongapo entrance");

    await page.getByLabel("Recipient name").fill("Alex Rivera");
    await page.getByLabel(/Surprise gift/i).check();
    await page.getByRole("button", { name: "Place COD order" }).click();

    await expect(page.getByRole("heading", { name: "Thoughtfulness, scheduled." })).toBeVisible();
    await expect(page.getByText("ZPP-2026-0001")).toBeVisible();
    await expect(page.getByText("buyer prepay")).toBeVisible();
    // Surprise orders must not expose a 4-digit delivery confirmation PIN
    await expect(page.getByText(/4-digit delivery confirmation PIN/i)).toBeHidden();

    expect(capturedIdempotencyKey).toBeTruthy();
    expect(capturedOrderPayload).toMatchObject({
      product_id: "prod-bouquet",
      payer_mode: "buyer_prepay",
      is_surprise: true,
      hide_sender_name: true,
      recipient_name: "Alex Rivera",
      prepay_address: "SM City Olongapo entrance",
    });
  });

  test("redirects to /login when backend rejects unauthenticated order submission with 401", async ({
    page,
  }) => {
    await mockZippoApi(page, { unauthenticatedOrders: true });

    await page.goto("/app/gifts/prod-bouquet");
    await page.getByRole("button", { name: "Buy now" }).click();
    await page.getByRole("button", { name: "Continue to COD checkout" }).click();

    await page.getByLabel("Recipient name").fill("Alex Rivera");
    await page.getByRole("button", { name: "Place COD order" }).click();

    await expect(page).toHaveURL(/\/login$/);
  });
});
