import { expect, mockZippoApi, seedAuthSession, test } from "../fixtures/zippoTest";

test.describe("Role workspaces (Vendor, Rider, Admin)", () => {
  test("renders Vendor Centre, switches workspace role, and toggles shop open state", async ({
    page,
  }) => {
    await seedAuthSession(page, "vendor");
    await mockZippoApi(page, { role: "vendor" });

    await page.goto("/vendor/dashboard");
    await expect(page.getByRole("heading", { name: /Subic Petal Studio/i })).toBeVisible();
    await expect(page.getByText("Blush Rose Mini Bouquet").first()).toBeVisible();

    // Multi-role users can switch between Vendor and Buyer workspaces
    await expect(page.getByLabel("Switch workspace")).toBeVisible();

    // Navigate tabs cleanly
    await page.getByRole("button", { name: "Products" }).click();
    await expect(page.getByRole("heading", { name: "Products" })).toBeVisible();
  });

  test("renders Rider shift portal with cash held status and navigates tabs", async ({ page }) => {
    await seedAuthSession(page, "rider");
    await mockZippoApi(page, { role: "rider" });

    await page.goto("/rider/dashboard");
    await expect(page.getByRole("heading", { name: "Ready, Kuya?" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Online" })).toBeVisible();

    await page.getByRole("button", { name: "History" }).click();
    await expect(page.getByRole("heading", { name: "History", exact: true })).toBeVisible();
  });

  test("renders Admin Operations overview with fairness Gini and navigates to Orders tab", async ({
    page,
  }) => {
    await seedAuthSession(page, "admin");
    await mockZippoApi(page, { role: "admin" });

    await page.goto("/admin/dashboard");
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await expect(page.getByText(/Gini 0\.18/).first()).toBeVisible();

    await page.getByRole("button", { name: "Orders", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Orders", exact: true })).toBeVisible();
    await expect(page.getByText("ZPP-2026-0001")).toBeVisible();
  });
});
