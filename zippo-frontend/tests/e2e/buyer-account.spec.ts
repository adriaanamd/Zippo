import { expect, mockZippoApi, seedAuthSession, test } from "../fixtures/zippoTest";

test.describe("Buyer orders tracking and profile preferences", () => {
  test("displays sign-in prompt when visiting /app/orders unauthenticated", async ({ page }) => {
    await mockZippoApi(page, { unauthenticatedOrders: true });
    await page.goto("/app/orders");
    await expect(page.getByRole("heading", { name: "Sign in to track orders" })).toBeVisible();
  });

  test("shows order timeline, separated COD cash status, and delivery PIN when authenticated", async ({
    page,
  }) => {
    await seedAuthSession(page, "buyer");
    await mockZippoApi(page, { role: "buyer" });

    await page.goto("/app/orders");
    await expect(page.getByRole("heading", { name: "Orders & delivery" })).toBeVisible();
    await expect(page.getByText("Order ZPP-2026-0001")).toBeVisible();
    await expect(page.getByText("Cash not yet collected")).toBeVisible();
    await expect(page.getByText("4821")).toBeVisible();
    await expect(page.getByText(/Rider location is hidden until pickup/i)).toBeVisible();
  });

  test("loads buyer profile, toggles notification consent, and revokes active session", async ({
    page,
  }) => {
    await seedAuthSession(page, "buyer");
    await mockZippoApi(page, { role: "buyer" });

    await page.goto("/app/profile");
    await expect(page.getByRole("heading", { name: "Profile & preferences" })).toBeVisible();
    await expect(page.getByText("Mobile verified for COD orders")).toBeVisible();
    await expect(page.getByText("Playwright Chromium")).toBeVisible();

    await page.getByLabel(/Gift ideas and occasions/i).check();
    await page.getByRole("button", { name: "Revoke" }).click();
    await expect(page.getByText("Active sessions (0)")).toBeVisible();
  });
});
