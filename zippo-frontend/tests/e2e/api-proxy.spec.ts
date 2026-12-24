import { expect, test } from "../fixtures/zippoTest";

const EXPECTED_API_KEY = process.env.PLAYWRIGHT_TEST_API_KEY ?? "playwright-test-api-key";

test.describe("Next.js /api/zippo BFF proxy", () => {
  test("injects server-side X-API-Key and forwards query strings and auth headers", async ({
    request,
  }) => {
    const res = await request.get(
      "/api/zippo/v1/test/echo?budget_max_centavos=50000&tier=standard",
      {
        headers: {
          Authorization: "Bearer sample-jwt-token",
          "X-API-Key": "attacker-spoofed-key",
        },
      },
    );

    expect(res.status()).toBe(200);
    const body = (await res.json()) as {
      method: string;
      path: string;
      query: Record<string, string>;
      x_api_key: string | null;
      authorization: string | null;
    };

    expect(body.method).toBe("GET");
    expect(body.path).toBe("/v1/test/echo");
    expect(body.query).toEqual({
      budget_max_centavos: "50000",
      tier: "standard",
    });
    expect(body.x_api_key).toBe(EXPECTED_API_KEY);
    expect(body.authorization).toBe("Bearer sample-jwt-token");
  });

  test("forwards POST JSON body and Idempotency-Key header", async ({ request }) => {
    const res = await request.post("/api/zippo/v1/test/echo", {
      headers: {
        "Idempotency-Key": "pw-idem-123",
      },
      data: {
        product_id: "prod-bouquet",
        payer_mode: "buyer_dropoff",
      },
    });

    expect(res.status()).toBe(200);
    const body = (await res.json()) as {
      method: string;
      idempotency_key: string | null;
      body: Record<string, unknown>;
    };

    expect(body.method).toBe("POST");
    expect(body.idempotency_key).toBe("pw-idem-123");
    expect(body.body).toEqual({
      product_id: "prod-bouquet",
      payer_mode: "buyer_dropoff",
    });
  });

  test("preserves upstream error status codes and JSON error envelopes", async ({ request }) => {
    const res = await request.get("/api/zippo/v1/test/error?status=422");
    expect(res.status()).toBe(422);
    const body = (await res.json()) as { error: { code: string; message: string } };
    expect(body.error).toEqual({
      code: "upstream_test_error",
      message: "Simulated upstream 422",
    });
  });
});
