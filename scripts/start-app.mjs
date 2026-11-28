#!/usr/bin/env node
/**
 * Starts the FastAPI backend and Next.js frontend together with matching API-key env vars.
 * Database is intentionally managed separately (see scripts/start-db.ps1 / start-db.sh).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const backendDir = path.join(repoRoot, "zippo-backend");
const frontendDir = path.join(repoRoot, "zippo-frontend");

const isWin = process.platform === "win32";
const venvPython = isWin
  ? path.join(backendDir, ".venv", "Scripts", "python.exe")
  : path.join(backendDir, ".venv", "bin", "python");
const pythonBin = fs.existsSync(venvPython) ? venvPython : "python";

const apiKey = process.env.ZIPPO_API_KEY ?? "zippo-dev-api-key";
const backendPort = process.env.ZIPPO_BACKEND_PORT ?? "8000";
const frontendPort = process.env.PORT ?? "3000";
const backendUrl = process.env.ZIPPO_BACKEND_URL ?? `http://127.0.0.1:${backendPort}`;
const databaseUrl =
  process.env.ZIPPO_DATABASE_URL ?? "postgresql+psycopg://zippo:zippo@localhost:5432/zippo";

const sharedBackendEnv = {
  ...process.env,
  ZIPPO_APP_ENV: process.env.ZIPPO_APP_ENV ?? "development",
  ZIPPO_API_KEY: apiKey,
  ZIPPO_REQUIRE_API_KEY: process.env.ZIPPO_REQUIRE_API_KEY ?? "true",
  ZIPPO_DATABASE_URL: databaseUrl,
};

const sharedFrontendEnv = {
  ...process.env,
  PORT: frontendPort,
  ZIPPO_BACKEND_URL: backendUrl,
  ZIPPO_API_KEY: apiKey,
};

console.log(`[zippo] Starting FastAPI backend on ${backendUrl} ...`);
const backend = spawn(
  pythonBin,
  ["-m", "uvicorn", "zippo.main:app", "--reload", "--host", "127.0.0.1", "--port", backendPort],
  {
    cwd: backendDir,
    env: sharedBackendEnv,
    stdio: "inherit",
  },
);

console.log(`[zippo] Starting Next.js frontend on http://127.0.0.1:${frontendPort} ...`);
const npmCmd = isWin ? "npm.cmd" : "npm";
const frontend = spawn(npmCmd, ["run", "dev", "--", "--port", frontendPort], {
  cwd: frontendDir,
  env: sharedFrontendEnv,
  stdio: "inherit",
  shell: isWin,
});

let shuttingDown = false;
function shutdown(code = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const child of [backend, frontend]) {
    if (!child.killed) {
      child.kill("SIGTERM");
    }
  }
  setTimeout(() => process.exit(code), 300);
}

process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

backend.on("exit", (code) => {
  if (!shuttingDown) {
    console.error(`[zippo] Backend exited with code ${code ?? 1}`);
    shutdown(code ?? 1);
  }
});

frontend.on("exit", (code) => {
  if (!shuttingDown) {
    console.error(`[zippo] Frontend exited with code ${code ?? 1}`);
    shutdown(code ?? 1);
  }
});
