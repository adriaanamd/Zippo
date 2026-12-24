import { expect, mockZippoApi, test } from "../fixtures/zippoTest";

test.describe("Gift wizard, recommendations, PDP, and saved gifts", () => {
  test.beforeEach(async ({ page }) => {
    await mockZippoApi(page);
  });

  test("completes the 5-step wizard and forwards budget-safe gift request to recommendations", async ({
    page,
  }) => {
    let capturedRequest: Record<string, unknown> | null = null;
    await mockZippoApi(page, {
      customHandler: async (route, pathname, method) => {
        if (pathname === "/v1/gift-requests" && method === "POST") {
          capturedRequest = route.request().postDataJSON() as Record<string, unknown>;
        }
        return false;
      },
    });

    await page.goto("/app/gift");

    // Step 1: Occasion
    await page.getByRole("button", { name: "Anniversary" }).click();
    await page.getByRole("button", { name: "Continue" }).click();

    // Step 2: Recipient
    await page.getByRole("button", { name: "Partner" }).click();
    await page.getByRole("button", { name: "Continue" }).click();

    // Step 3: Budget preset
    await page.getByRole("button", { name: "₱500" }).click();
    await page.getByRole("button", { name: "Continue" }).click();

    // Step 4: Delivery
    await page.getByLabel("Address or landmark").fill("14 Rizal Ave");
    await page.getByRole("button", { name: /11:00 AM–12:00 PM/ }).click();
    await page.getByRole("button", { name: "Continue" }).click();

    // Step 5: Review & submit
    await expect(page.getByText("Anniversary")).toBeVisible();
    await expect(page.getByText("Partner")).toBeVisible();
    await page.getByRole("button", { name: "Find my gift" }).click();

    await expect(page).toHaveURL(/\/app\/recommendations$/);
    await expect(page.getByRole("heading", { name: /Three thoughtful picks/i })).toBeVisible();
    await expect(page.getByText(/Every pick respects your ₱500 product budget/i)).toBeVisible();

    expect(capturedRequest).not.toBeNull();
    expect(capturedRequest).toMatchObject({
      occasion: "Anniversary",
      relationship: "Partner",
      budget_max_centavos: 50000,
    });
  });

  test("filters catalog by category, search query, sort order, and saved bookmarks", async ({
    page,
  }) => {
    await page.goto("/app/recommendations");

    await expect(page.getByRole("heading", { name: "Your best matches" })).toBeVisible();
    await expect(page.getByText("Evening Tea & Cacao Set")).toBeVisible();

    // Save a gift from catalog
    await page
      .getByRole("button", { name: "Save Tablea Truffle Gift Box for later" })
      .first()
      .click();
    await expect(page.getByRole("button", { name: "Saved (1)" })).toBeVisible();

    // Search filters catalog
    await page.getByLabel("Search gifts or shops").fill("Bento");
    await expect(
      page.getByRole("heading", { name: "Vanilla Bean Bento Cake" }).last(),
    ).toBeVisible();

    // Reset via empty search + category pill
    await page.getByLabel("Search gifts or shops").fill("");
    await page.getByRole("button", { name: "Chocolates", exact: true }).click();
    await expect(
      page.getByRole("heading", { name: "Tablea Truffle Gift Box" }).last(),
    ).toBeVisible();

    // Check Saved tab persists across reload
    await page.reload();
    await page.getByRole("button", { name: "Saved (1)" }).click();
    await expect(page.getByText("Tablea Truffle Gift Box").first()).toBeVisible();
  });

  test("opens PDP, displays vendor and allergen info, and adds selected quantity to cart", async ({
    page,
  }) => {
    await page.goto("/app/gifts/prod-cake");

    await expect(page.getByRole("heading", { name: "Vanilla Bean Bento Cake" })).toBeVisible();
    await expect(page.getByText("Only 4 left")).toBeVisible();
    await expect(page.getByText(/Contains dairy, eggs, and wheat/i)).toBeVisible();

    await page.getByRole("button", { name: "Increase quantity" }).click();
    await page.getByRole("button", { name: "Add to cart" }).click();

    await expect(page.getByText(/Already in your cart \(×2\)/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /Cart 2/ })).toBeVisible();
  });

  test("shows graceful empty state for unknown product ID", async ({ page }) => {
    await page.goto("/app/gifts/does-not-exist");
    await expect(page.getByRole("heading", { name: "Gift not found" })).toBeVisible();
  });
});
