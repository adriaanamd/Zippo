import http from "node:http";

const PORT = Number(process.env.MOCK_BACKEND_PORT ?? 19999);
const HOST = "127.0.0.1";

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url ?? "/", `http://${HOST}:${PORT}`);
  const chunks = [];
  for await (const chunk of req) {
    chunks.push(chunk);
  }
  const rawBody = Buffer.concat(chunks).toString("utf8");

  if (url.pathname === "/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ status: "ok", api_key_received: Boolean(req.headers["x-api-key"]) }));
    return;
  }

  if (url.pathname === "/v1/test/echo") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        method: req.method,
        path: url.pathname,
        query: Object.fromEntries(url.searchParams.entries()),
        x_api_key: req.headers["x-api-key"] ?? null,
        authorization: req.headers["authorization"] ?? null,
        idempotency_key: req.headers["idempotency-key"] ?? null,
        body: rawBody ? safeParseJson(rawBody) : null,
      }),
    );
    return;
  }

  if (url.pathname === "/v1/test/error") {
    const status = Number(url.searchParams.get("status") ?? 422);
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        error: {
          code: "upstream_test_error",
          message: `Simulated upstream ${status}`,
        },
      }),
    );
    return;
  }

  res.writeHead(404, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ error: { code: "not_found", message: "Route not found" } }));
});

function safeParseJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

server.listen(PORT, HOST, () => {
  console.log(`ZIPPO mock backend listening on http://${HOST}:${PORT}`);
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    server.close(() => process.exit(0));
  });
}
