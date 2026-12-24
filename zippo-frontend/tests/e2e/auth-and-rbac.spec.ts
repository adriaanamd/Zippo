import { expect, mockZippoApi, seedAuthSession, test } from "../fixtures/zippoTest";

test.describe("Authentication, registration OTP, and RBAC workspace guards", () => {
  test.beforeEach(async ({ page }) => {
    await mockZippoApi(page);
  });

  test("redirects unauthenticated visitors from protected portals to /login with next param", async ({
    page,
  }) => {
    for (const portalPath of ["/vendor/dashboard", "/rider/dashboard", "/admin/dashboard"]) {
      await page.goto(portalPath);
      await expect(page).toHaveURL(new RegExp(`/login\\?next=${encodeURIComponent(portalPath)}`));
    }
  });

  test("signs in an ops admin and honors safe ?next= destination", async ({ page }) => {
    await page.goto("/login?next=%2Fadmin%2Fdashboard");
    await page.getByLabel("Email address").fill("ops@zippo.local");
    await page.getByLabel("Password").fill("demo-password");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page).toHaveURL(/\/admin\/dashboard$/);
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  });

  test("blocks unsafe open-redirect ?next= targets and routes to role default workspace", async ({
    page,
  }) => {
    await page.goto("/login?next=//evil.example.com/phish");
    await page.getByLabel("Email address").fill("florist@zippo.local");
    await page.getByLabel("Password").fill("demo-password");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page).toHaveURL(/\/vendor\/dashboard$/);
  });

  test("prevents buyer accounts from accessing admin dashboard", async ({ page }) => {
    await seedAuthSession(page, "buyer");
    await page.goto("/admin/dashboard");
    await expect(page).toHaveURL(/\/app\/recommendations$/);
  });

  test("supports buyer registration and 6-digit phone OTP verification flow", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Create an account" }).click();

    await page.getByLabel("Full name").fill("Jamie Cruz");
    await page.getByLabel("Email address").fill("jamie@example.com");
    await page.getByLabel("Password").fill("StrongPass123!");
    await page.getByLabel("Mobile number").fill("+639179876543");
    await page.getByLabel(/I agree to the Terms/i).check();
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page.getByRole("heading", { name: "Check your mobile" })).toBeVisible();
    for (let i = 1; i <= 6; i += 1) {
      await page.getByLabel(`Digit ${i}`).fill(String(i));
    }
    await page.getByRole("button", { name: "Verify and continue" }).click();
    await expect(page).toHaveURL(/\/app\/recommendations$/);
  });

  test("supports forgot password recovery notice", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Forgot password?" }).click();
    await page.getByLabel("Email address").fill("mika@zippo.local");
    await page.getByRole("button", { name: "Prepare reset link" }).click();

    await expect(page.getByText(/Password reset instructions prepared/i)).toBeVisible();
  });
});
