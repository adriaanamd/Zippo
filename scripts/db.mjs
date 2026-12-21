#!/usr/bin/env node
/**
 * Manage the ZIPPO PostgreSQL database without requiring Docker.
 *
 * Usage:
 *   node scripts/db.mjs up      (default: start Postgres if down, migrate)
 *   node scripts/db.mjs seed    (seed staging/development data)
 *   node scripts/db.mjs down    (stop Postgres service or Docker container)
 *   node scripts/db.mjs status  (report port/service reachability)
 */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const backendDir = path.join(repoRoot, "zippo-backend");
const composeFile = path.join(backendDir, "docker-compose.yml");
const envFile = path.join(backendDir, ".env");
const isWin = process.platform === "win32";

function loadBackendEnv() {
  const merged = { ...process.env };
  if (fs.existsSync(envFile)) {
    const raw = fs.readFileSync(envFile, "utf8");
    for (const line of raw.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const eq = trimmed.indexOf("=");
      if (eq <= 0) continue;
      const key = trimmed.slice(0, eq).trim();
      const value = trimmed.slice(eq + 1).trim();
      if (!(key in merged)) {
        merged[key] = value;
      }
    }
  }
  merged.ZIPPO_DATABASE_URL =
    merged.ZIPPO_DATABASE_URL ?? "postgresql+psycopg://zippo:zippo@localhost:5432/zippo";
  return merged;
}

function parseHostPort(dbUrl) {
  try {
    const normalized = dbUrl.replace(/^postgresql\+\w+:\/\//, "postgresql://");
    const parsed = new URL(normalized);
    return {
      host: parsed.hostname || "127.0.0.1",
      port: Number(parsed.port || "5432"),
    };
  } catch {
    return { host: "127.0.0.1", port: 5432 };
  }
}

function canConnectTcp(host, port, timeoutMs = 1000) {
  return new Promise((resolve) => {
    const socket = net.createConnection({ host, port });
    const done = (ok) => {
      socket.removeAllListeners();
      socket.destroy();
      resolve(ok);
    };
    socket.setTimeout(timeoutMs);
    socket.once("connect", () => done(true));
    socket.once("timeout", () => done(false));
    socket.once("error", () => done(false));
  });
}

async function waitForTcp(host, port, maxSeconds = 20) {
  for (let i = 0; i < maxSeconds; i++) {
    if (await canConnectTcp(host, port, 1000)) return true;
    await new Promise((r) => setTimeout(r, 1000));
  }
  return false;
}

function runSync(cmd, args, options = {}) {
  return spawnSync(cmd, args, { stdio: "inherit", ...options });
}

function captureSync(cmd, args) {
  return spawnSync(cmd, args, { encoding: "utf8" });
}

function findWindowsPostgresService() {
  const res = captureSync("powershell", [
    "-NoProfile",
    "-Command",
    "Get-Service *postgres* -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Name",
  ]);
  const name = (res.stdout || "").trim();
  return name || null;
}

function startLocalPostgresWindows(serviceName) {
  console.log(`[zippo-db] Starting Windows service '${serviceName}'...`);
  const start = captureSync("powershell", [
    "-NoProfile",
    "-Command",
    `Start-Service -Name '${serviceName}'`,
  ]);
  if (start.status === 0) return true;

  // Retry elevated via UAC prompt if standard user lacks service control ACL
  console.log(`[zippo-db] Requesting elevation to start '${serviceName}'...`);
  const elev = captureSync("powershell", [
    "-NoProfile",
    "-Command",
    `Start-Process -FilePath 'net' -ArgumentList 'start','${serviceName}' -Verb RunAs -Wait`,
  ]);
  return elev.status === 0;
}

function stopLocalPostgresWindows(serviceName) {
  console.log(`[zippo-db] Stopping Windows service '${serviceName}'...`);
  const stop = captureSync("powershell", [
    "-NoProfile",
    "-Command",
    `Stop-Service -Name '${serviceName}'`,
  ]);
  if (stop.status === 0) return true;

  const elev = captureSync("powershell", [
    "-NoProfile",
    "-Command",
    `Start-Process -FilePath 'net' -ArgumentList 'stop','${serviceName}' -Verb RunAs -Wait`,
  ]);
  return elev.status === 0;
}

function isDockerDaemonUp() {
  const res = captureSync("docker", ["info"]);
  return res.status === 0;
}

async function ensurePostgresRunning(host, port) {
  if (await canConnectTcp(host, port)) {
    console.log(`[zippo-db] PostgreSQL is already running on ${host}:${port}.`);
    return;
  }

  if (isWin) {
    const svc = findWindowsPostgresService();
    if (svc) {
      startLocalPostgresWindows(svc);
      if (await waitForTcp(host, port, 20)) {
        console.log(`[zippo-db] Local PostgreSQL '${svc}' is ready on ${host}:${port}.`);
        return;
      }
    }
  } else {
    for (const [cmd, args] of [
      ["systemctl", ["start", "postgresql"]],
      ["service", ["postgresql", "start"]],
      ["brew", ["services", "start", "postgresql@17"]],
      ["brew", ["services", "start", "postgresql"]],
    ]) {
      const r = captureSync(cmd, args);
      if (r.status === 0 && (await waitForTcp(host, port, 15))) {
        console.log(`[zippo-db] Local PostgreSQL is ready on ${host}:${port}.`);
        return;
      }
    }
  }

  if (isDockerDaemonUp()) {
    console.log("[zippo-db] Falling back to Docker Compose postgres service...");
    const res = runSync("docker", ["compose", "-f", composeFile, "up", "-d", "--build", "postgres"]);
    if (res.status === 0 && (await waitForTcp(host, port, 30))) {
      console.log(`[zippo-db] Docker PostgreSQL is ready on ${host}:${port}.`);
      return;
    }
  }

  console.error(
    `[zippo-db] Could not connect to or start PostgreSQL on ${host}:${port}. ` +
      "Ensure your local PostgreSQL service is installed/running or start Docker Desktop.",
  );
  process.exit(1);
}

function runMigrations(env) {
  const venvAlembic = isWin
    ? path.join(backendDir, ".venv", "Scripts", "alembic.exe")
    : path.join(backendDir, ".venv", "bin", "alembic");

  if (!process.argv.includes("--skip-migrate") && fs.existsSync(venvAlembic)) {
    console.log("[zippo-db] Running Alembic migrations...");
    const mig = runSync(venvAlembic, ["upgrade", "head"], {
      cwd: path.join(backendDir, "database"),
      env,
    });
    if (mig.status !== 0) process.exit(mig.status ?? 1);
  }
}

function runSeed(env) {
  const venvPython = isWin
    ? path.join(backendDir, ".venv", "Scripts", "python.exe")
    : path.join(backendDir, ".venv", "bin", "python");

  if (!fs.existsSync(venvPython)) {
    console.error(
      `[zippo-db] Backend virtual environment not found at ${venvPython}. Set up zippo-backend/.venv first.`,
    );
    process.exit(1);
  }

  console.log("[zippo-db] Seeding database...");
  const seed = runSync(venvPython, [path.join(backendDir, "database", "seed.py")], {
    cwd: backendDir,
    env,
  });
  if (seed.status !== 0) process.exit(seed.status ?? 1);
}

async function main() {
  const action = (process.argv[2] || "up").toLowerCase();
  const env = loadBackendEnv();
  const { host, port } = parseHostPort(env.ZIPPO_DATABASE_URL);

  if (action === "status") {
    const up = await canConnectTcp(host, port);
    console.log(`[zippo-db] ${host}:${port} reachable=${up}`);
    process.exit(up ? 0 : 1);
  }

  if (action === "down") {
    if (isDockerDaemonUp()) {
      const ps = captureSync("docker", ["compose", "-f", composeFile, "ps", "-q", "postgres"]);
      if ((ps.stdout || "").trim()) {
        const stop = runSync("docker", ["compose", "-f", composeFile, "stop", "postgres"]);
        process.exit(stop.status ?? 0);
      }
    }
    if (isWin) {
      const svc = findWindowsPostgresService();
      if (svc) {
        const ok = stopLocalPostgresWindows(svc);
        process.exit(ok ? 0 : 1);
      }
    }
    console.log("[zippo-db] No managed PostgreSQL service found to stop.");
    process.exit(0);
  }

  if (action === "seed") {
    if (!(await canConnectTcp(host, port))) {
      console.error(
        `[zippo-db] PostgreSQL is not reachable on ${host}:${port}. Run "npm run db:up" first.`,
      );
      process.exit(1);
    }
    runSeed(env);
    console.log("[zippo-db] Database seeded.");
    process.exit(0);
  }

  // Default: "up"
  await ensurePostgresRunning(host, port);
  runMigrations(env);
  console.log("[zippo-db] Database ready.");
}

main().catch((err) => {
  console.error("[zippo-db] Error:", err);
  process.exit(1);
});
