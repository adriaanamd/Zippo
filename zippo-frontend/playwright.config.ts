import { defineConfig, devices } from "@playwright/test";

const APP_PORT = Number(process.env.PLAYWRIGHT_APP_PORT ?? 3100);
const MOCK_BACKEND_PORT = Number(process.env.MOCK_BACKEND_PORT ?? 19999);
const BASE_URL = process.env.PLAYWRIGHT_BASE_URL ?? `http://127.0.0.1:${APP_PORT}`;
const USE_EXTERNAL_SERVER = Boolean(process.env.PLAYWRIGHT_BASE_URL);
const API_KEY = process.env.PLAYWRIGHT_TEST_API_KEY ?? "playwright-test-api-key";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI
    ? [["github"], ["html", { open: "never" }], ["list"]]
    : [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: BASE_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    timezoneId: "Asia/Manila",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "mobile-chrome",
      use: {
        ...devices["Pixel 7"],
        viewport: { width: 390, height: 844 },
      },
      testMatch: /public-and-discovery\.spec\.ts|cart-and-checkout\.spec\.ts|portals\.spec\.ts/,
    },
  ],
  webServer: USE_EXTERNAL_SERVER
    ? undefined
    : [
        {
          command: "node tests/mock-backend.mjs",
          url: `http://127.0.0.1:${MOCK_BACKEND_PORT}/health`,
          reuseExistingServer: !process.env.CI,
          timeout: 15_000,
          env: {
            MOCK_BACKEND_PORT: String(MOCK_BACKEND_PORT),
          },
        },
        {
          command: `npx next start -H 127.0.0.1 -p ${APP_PORT}`,
          url: `${BASE_URL}/login`,
          reuseExistingServer: !process.env.CI,
          timeout: 60_000,
          env: {
            ...process.env,
            PORT: String(APP_PORT),
            ZIPPO_BACKEND_URL: `http://127.0.0.1:${MOCK_BACKEND_PORT}`,
            ZIPPO_API_KEY: API_KEY,
          },
        },
      ],
});
