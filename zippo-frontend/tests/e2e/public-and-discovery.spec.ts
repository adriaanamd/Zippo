import { expect, mockZippoApi, test } from "../fixtures/zippoTest";

test.describe("Public landing & discovery routes", () => {
  test.beforeEach(async ({ page }) => {
    await mockZippoApi(page);
  });

  test("renders hero, Olongapo positioning, and live featured gifts", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByRole("heading", { name: /Find the perfect gift/i })).toBeVisible();
    await expect(page.getByText("Budget-safe picks")).toBeVisible();
    await expect(page.getByText("Cash on delivery", { exact: true })).toBeVisible();

    await expect(page.getByText("Blush Rose Mini Bouquet")).toBeVisible();
    await expect(page.getByText("Vanilla Bean Bento Cake")).toBeVisible();
    await expect(page.getByText("Tablea Truffle Gift Box")).toBeVisible();

    // Ensure no horizontal overflow on desktop or mobile viewports.
    const hasHorizontalOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(hasHorizontalOverflow).toBe(false);
  });

  test("navigates from hero CTAs to wizard and recommendations", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: "Find my gift" }).first().click();
    await expect(page).toHaveURL(/\/app\/gift$/);
    await expect(page.getByRole("heading", { name: /Let’s find the right gift/i })).toBeVisible();
  });

  test("redirects legacy /gifts and /gifts/[id] routes to /app routes", async ({ page }) => {
    await page.goto("/gifts");
    await expect(page).toHaveURL(/\/app\/recommendations$/);

    await page.goto("/gifts/prod-bouquet");
    await expect(page).toHaveURL(/\/app\/gifts\/prod-bouquet$/);
    await expect(page.getByRole("heading", { name: "Blush Rose Mini Bouquet" })).toBeVisible();
  });

  test("serves web app manifest for installable rider experience", async ({ request }) => {
    const res = await request.get("/manifest.webmanifest");
    expect(res.status()).toBe(200);
    const manifest = (await res.json()) as { name: string; start_url: string };
    expect(manifest.name).toContain("ZIPPO");
    expect(manifest.start_url).toBe("/rider/dashboard");
  });
});
